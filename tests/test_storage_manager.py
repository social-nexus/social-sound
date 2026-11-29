"""Testes do gerenciador comum da biblioteca de modelos (helper/storage_manager.ps1).

Este arquivo deve ser copiado para o Social Music Beat junto com o gerenciador.
Roda o PowerShell de verdade em pastas temporárias, com LOCALAPPDATA/USERPROFILE falsos.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANAGER = ROOT / "helper" / "storage_manager.ps1"

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="gerenciador de armazenamento é do Windows")


class Env:
    def __init__(self, tmp_path: Path):
        self.tmp = tmp_path
        self.local = tmp_path / "LocalAppData"
        self.profile = tmp_path / "Profile"
        self.local.mkdir()
        self.profile.mkdir()

    @property
    def config(self) -> Path:
        return self.local / "SocialNexus" / "model-storage.bat"

    def write(self, path: Path, data: bytes = b"data") -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def run(self, *args: str, check: bool = True, **extra_env: str):
        # Nunca deixa o gerenciador ver os caches reais do computador (HF_HOME etc. do Windows).
        env = {k: v for k, v in os.environ.items() if k not in ("ACESTEP_DIR", "SOCIAL_NEXUS_MODELS_DIR", "HF_HOME", "HF_HUB_CACHE", "HUGGINGFACE_HUB_CACHE", "TRANSFORMERS_CACHE", "TORCH_HOME")}
        env.update(LOCALAPPDATA=str(self.local), USERPROFILE=str(self.profile), SOCIAL_NEXUS_STORAGE_ENV_SCOPE="Process")
        env.update(extra_env)
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(MANAGER), "-NonInteractive", *args],
            env=env, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL,
        )
        if check:
            assert result.returncode == 0, result.stdout + result.stderr
        return result


def test_manager_is_ascii_and_versioned():
    text = MANAGER.read_bytes()
    assert all(b < 128 for b in text), "use só ASCII: o PowerShell 5.1 lê .ps1 sem BOM como ANSI"
    assert b'$StorageManagerVersion = "' in text
    # Get-FileHash some quando o PowerShell 5.1 é aberto a partir do 7 (PSModulePath herdado).
    assert b"Get-FileHash" not in text.replace(b"em vez de Get-FileHash", b"")


def test_first_setup_writes_config_and_moves_caches_from_both_apps(tmp_path):
    e = Env(tmp_path)
    hf = e.write(e.profile / ".cache" / "huggingface" / "hub" / "models--openbmb--VoxCPM2" / "blobs" / "a", b"voxcpm")
    e.write(e.local / "SocialSound" / "models" / "qwen3-4b-q4km" / "Qwen3-4B-Q4_K_M.gguf", b"qwen")
    e.write(e.local / "SocialMusicBeat" / "models" / "gemma3-4b-it-q4km" / "gemma.gguf", b"gemma")
    e.write(e.local / "SocialNexus" / "Models" / "Narradores" / "Supertonic3" / "onnx" / "tts.json", b"{}")
    lib = tmp_path / "IA_MODELS"

    e.run("-Root", str(lib), "-RemoveOriginals")

    assert e.config.read_bytes() == f'@echo off\r\nset "SOCIAL_NEXUS_MODELS_DIR={lib}"\r\n'.encode("ascii")
    assert (lib / "HuggingFace" / "hub" / "models--openbmb--VoxCPM2" / "blobs" / "a").read_bytes() == b"voxcpm"
    assert (lib / "LLM" / "qwen3-4b-q4km" / "Qwen3-4B-Q4_K_M.gguf").read_bytes() == b"qwen"
    assert (lib / "LLM" / "gemma3-4b-it-q4km" / "gemma.gguf").read_bytes() == b"gemma"
    assert (lib / "Narradores" / "Supertonic3" / "onnx" / "tts.json").exists()
    assert not hf.exists()
    assert not (e.local / "SocialSound" / "models").exists()


def test_non_interactive_keeps_originals_unless_asked(tmp_path):
    e = Env(tmp_path)
    src = e.write(e.profile / ".cache" / "torch" / "hub" / "demucs.th", b"demucs")
    e.run("-Root", str(tmp_path / "lib"))
    assert src.exists()
    assert (tmp_path / "lib" / "Torch" / "hub" / "demucs.th").read_bytes() == b"demucs"


def test_same_model_in_both_apps_is_stored_once(tmp_path):
    e = Env(tmp_path)
    for app in ("SocialSound", "SocialMusicBeat"):
        e.write(e.local / app / "models" / "qwen3-4b-q4km" / "Qwen3-4B-Q4_K_M.gguf", b"same-bytes")
    e.run("-Root", str(tmp_path / "lib"), "-RemoveOriginals")
    files = list((tmp_path / "lib" / "LLM").rglob("*.gguf"))
    assert [f.read_bytes() for f in files] == [b"same-bytes"]
    assert not (e.local / "SocialMusicBeat" / "models").exists()


def test_cache_moved_by_windows_variables_is_found(tmp_path):
    e = Env(tmp_path)
    hf = e.write(tmp_path / "IA-Cache" / "huggingface" / "hub" / "models--x" / "blobs" / "a", b"hf")
    torch = e.write(tmp_path / "IA-Cache" / "torch" / "hub" / "demucs.th", b"t")
    lib = tmp_path / "lib"
    e.run("-Root", str(lib), HF_HOME=str(tmp_path / "IA-Cache" / "huggingface"),
          HF_HUB_CACHE=str(tmp_path / "IA-Cache" / "huggingface" / "hub"), TORCH_HOME=str(tmp_path / "IA-Cache" / "torch"))
    assert (lib / "HuggingFace" / "hub" / "models--x" / "blobs" / "a").read_bytes() == b"hf"
    assert (lib / "Torch" / "hub" / "demucs.th").read_bytes() == b"t"
    assert hf.exists() and torch.exists()  # sem -RemoveOriginals, a origem fica


def test_conflicting_file_is_never_overwritten_and_source_is_kept(tmp_path):
    e = Env(tmp_path)
    lib = tmp_path / "lib"
    e.write(lib / "LLM" / "qwen3-4b-q4km" / "model.json", b"library-version")
    src = e.write(e.local / "SocialSound" / "models" / "qwen3-4b-q4km" / "model.json", b"other-version")
    result = e.run("-Root", str(lib), "-RemoveOriginals")
    assert (lib / "LLM" / "qwen3-4b-q4km" / "model.json").read_bytes() == b"library-version"
    assert src.read_bytes() == b"other-version"
    assert "conteudo diferente" in result.stdout + result.stderr


def test_changing_library_moves_everything_including_other_app_models(tmp_path):
    e = Env(tmp_path)
    old = tmp_path / "old-lib"
    e.write(old / "HuggingFace" / "hub" / "x" / "blob", b"hf")
    e.write(old / "Social-Sound" / "MARK" / "tags.json", b"[]")
    e.write(old / "LLM" / "gemma3-4b-it-q4km" / "gemma.gguf", b"g")
    e.run("-Root", str(old))
    new = tmp_path / "new-lib"

    e.run("-Root", str(new), "-RemoveOriginals")

    assert (new / "HuggingFace" / "hub" / "x" / "blob").read_bytes() == b"hf"
    assert (new / "Social-Sound" / "MARK" / "tags.json").exists()
    assert (new / "LLM" / "gemma3-4b-it-q4km" / "gemma.gguf").exists()
    assert not (old / "HuggingFace").exists()
    assert f"SOCIAL_NEXUS_MODELS_DIR={new}" in e.config.read_text(encoding="ascii")


def test_change_is_refused_when_ace_step_models_cannot_be_redirected(tmp_path):
    e = Env(tmp_path)
    old = tmp_path / "old-lib"
    e.write(old / "ACE-Step" / "acestep-v15" / "model.safetensors", b"ace")
    e.run("-Root", str(old))
    result = e.run("-Root", str(tmp_path / "new-lib"), check=False)
    assert result.returncode == 1
    assert "ACE-Step" in result.stdout
    assert f"SOCIAL_NEXUS_MODELS_DIR={old}" in e.config.read_text(encoding="ascii")
    assert (old / "ACE-Step" / "acestep-v15" / "model.safetensors").exists()


@pytest.mark.parametrize("bad", ["C:\\", "relativo\\pasta", "D:\\IA (modelos)", "D:\\IA&modelos"])
def test_unsafe_roots_are_rejected_without_writing_config(tmp_path, bad):
    e = Env(tmp_path)
    result = e.run("-Root", bad, check=False)
    assert result.returncode == 1
    assert not e.config.exists()


def test_not_enough_space_is_detected_before_copying(tmp_path):
    # Não cria arquivo grande: chama Assert-FreeSpace com um plano fictício de 1 PB.
    script = (
        f". '{MANAGER}'; "
        "$plan = @([pscustomobject]@{ BytesToCopy = [double]1PB }); "
        f"try {{ Assert-FreeSpace $plan '{tmp_path}'; exit 0 }} catch {{ Write-Host $_.Exception.Message; exit 1 }}"
    )
    result = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                            capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert result.returncode == 1
    assert "Espaco insuficiente" in result.stdout


def test_junction_redirect_moves_ace_step_to_new_library(tmp_path):
    """Exercita Install-AceStepJunction diretamente (sem ACE-Step instalado)."""
    old_target = tmp_path / "old-lib" / "ACE-Step"
    (old_target / "m").mkdir(parents=True)
    (old_target / "m" / "w.bin").write_bytes(b"weights")
    checkpoints = tmp_path / "ACE" / "checkpoints"
    checkpoints.parent.mkdir()
    subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(checkpoints), str(old_target)], check=True, capture_output=True)
    new_target = tmp_path / "new-lib" / "ACE-Step"
    script = (
        f". '{MANAGER}'; $moved = New-Object System.Collections.ArrayList; "
        f"Install-AceStepJunction '{checkpoints}' '{new_target}' $moved; "
        "if ((Get-JunctionTarget '" + str(checkpoints) + "') -ne (Get-NormalPath '" + str(new_target) + "')) { exit 3 }"
    )
    result = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                            capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (checkpoints / "m" / "w.bin").read_bytes() == b"weights"
    assert (new_target / "m" / "w.bin").exists()
    assert (old_target / "m" / "w.bin").exists()  # a origem só é apagada com confirmação
