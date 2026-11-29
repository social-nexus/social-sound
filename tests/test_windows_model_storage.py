"""config.bat e scripts .bat seguindo docs/ARMAZENAMENTO.md.

Os testes que executam o config.bat de verdade só rodam no Windows; os de contrato rodam em qualquer sistema.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VARS = ("SOCIAL_NEXUS_MODELS_DIR", "SOCIAL_SOUND_MODELS_DIR", "HF_HOME", "HF_HUB_CACHE", "TORCH_HOME", "SUPERTONIC_CACHE_DIR")
windows_only = pytest.mark.skipif(sys.platform != "win32", reason="config.bat só roda no Windows")


def run_config(tmp_path: Path, library: Path | None = None, install_name: str = "Social Sound (teste)"):
    install = tmp_path / install_name
    install.mkdir(exist_ok=True)
    (install / "config.bat").write_bytes((ROOT / "config.bat").read_bytes())
    local = tmp_path / "LocalAppData"
    profile = tmp_path / "Profile"
    local.mkdir(exist_ok=True)
    profile.mkdir(exist_ok=True)
    if library is not None:
        (local / "SocialNexus").mkdir(parents=True, exist_ok=True)
        (local / "SocialNexus" / "model-storage.bat").write_bytes(
            f'@echo off\r\nset "SOCIAL_NEXUS_MODELS_DIR={library}"\r\n'.encode())
    env = {k: v for k, v in os.environ.items() if k not in VARS + ("HUGGINGFACE_HUB_CACHE", "TRANSFORMERS_CACHE")}
    env.update(LOCALAPPDATA=str(local), USERPROFILE=str(profile))
    script = install / "print-env.bat"
    script.write_bytes(('@echo off\r\ncall "%~dp0config.bat"\r\n' + "".join(f"echo {v}=%{v}%\r\n" for v in VARS)).encode())
    out = subprocess.run(["cmd", "/d", "/c", str(script)], env=env, capture_output=True, text=True,
                         check=True, stdin=subprocess.DEVNULL).stdout
    return local, dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def norm(value: str) -> str:
    return os.path.normcase(os.path.normpath(value))


@windows_only
def test_library_paths_follow_the_shared_spec(tmp_path):
    lib = tmp_path / "IA_MODELS"
    _local, values = run_config(tmp_path, lib)
    assert norm(values["SOCIAL_NEXUS_MODELS_DIR"]) == norm(str(lib))
    assert norm(values["SOCIAL_SOUND_MODELS_DIR"]) == norm(str(lib / "LLM"))
    assert norm(values["HF_HOME"]) == norm(str(lib / "HuggingFace"))
    assert norm(values["HF_HUB_CACHE"]) == norm(str(lib / "HuggingFace" / "hub"))
    assert norm(values["TORCH_HOME"]) == norm(str(lib / "Torch"))
    assert norm(values["SUPERTONIC_CACHE_DIR"]) == norm(str(lib / "Narradores" / "Supertonic3"))


@windows_only
def test_library_path_with_parentheses_does_not_break_config(tmp_path):
    lib = tmp_path / "IA (modelos)"
    _local, values = run_config(tmp_path, lib)
    assert norm(values["HF_HOME"]) == norm(str(lib / "HuggingFace"))


@windows_only
def test_without_library_uses_system_caches_shared_by_both_tools(tmp_path):
    local, values = run_config(tmp_path)
    # Vazio = o Python usa %USERPROFILE%\.cache, o mesmo para o Social Music Beat (nada é baixado duas vezes).
    assert values["SOCIAL_NEXUS_MODELS_DIR"] == ""
    assert values["HF_HOME"] == ""
    assert values["TORCH_HOME"] == ""
    assert values["SOCIAL_SOUND_MODELS_DIR"] == ""
    assert norm(values["SUPERTONIC_CACHE_DIR"]) == norm(str(local / "SocialNexus" / "Models" / "Narradores" / "Supertonic3"))


def _blocks(text: str):
    """Conteúdo de cada bloco '( ... )' de um .bat (aninhamento simples)."""
    depth, current, blocks = 0, [], []
    for line in text.splitlines():
        stripped = line.strip()
        if depth:
            if stripped == ")":
                depth -= 1
                if depth == 0:
                    blocks.append(current)
                    current = []
                continue
            current.append(stripped)
        if re.search(r"\(\s*$", stripped) and not stripped.lower().startswith(("echo", "rem")):
            depth += 1
    return blocks


@pytest.mark.parametrize("bat", sorted(p.name for p in ROOT.glob("*.bat")))
def test_bat_files_never_expand_storage_paths_inside_parenthesis_blocks(bat):
    """Uma pasta com ')' quebraria o bloco inteiro (o cmd expande %VAR% antes de interpretar)."""
    text = (ROOT / bat).read_text(encoding="ascii")
    for block in _blocks(text):
        for line in block:
            for var in ("SOCIAL_NEXUS_MODELS_DIR", "HF_HOME", "SUPERTONIC_CACHE_DIR", "SOCIAL_SOUND_MODELS_DIR", "~dp0"):
                assert f"%{var}" not in line or re.fullmatch(r'set "[A-Z_]+=.*"', line), f"{bat}: {line}"


def test_installer_sets_up_the_library_before_downloading_models():
    installer = (ROOT / "instalar.bat").read_text(encoding="ascii")
    setup = installer.index('call "%~dp0configurar_armazenamento.bat"')
    repair = installer.index('helper\\storage_manager.ps1" -App social-sound -Root "%SOCIAL_NEXUS_MODELS_DIR%"')
    first_download = installer.index("snapshot_download('openbmb/VoxCPM2')")
    assert setup < first_download and repair < first_download
    assert "goto armazenamento_indisponivel" in installer
    assert ":cancelado_armazenamento" in installer


def test_storage_configurator_calls_shared_manager_for_this_app():
    bat = (ROOT / "configurar_armazenamento.bat").read_text(encoding="ascii")
    assert 'helper\\storage_manager.ps1" -App social-sound' in bat
    assert (ROOT / "docs" / "ARMAZENAMENTO.md").is_file()
