"""Lentidão do VoxCPM2 em placas de 6 GB e downloads parados por IPv6 quebrado."""
import importlib.util
import socket
import sys

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server" / "server.py"


def test_ipv4_addresses_are_tried_first(monkeypatch):
    v6 = (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2600::1", 443, 0, 0))
    v4 = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.2.3.4", 443))
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [v6, v4])
    monkeypatch.delattr(socket, "_social_sound_ipv4_first", raising=False)
    spec = importlib.util.spec_from_file_location("netfix_test", ROOT / "server" / "netfix" / "sitecustomize.py")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    assert [item[0] for item in socket.getaddrinfo("huggingface.co", 443)] == [socket.AF_INET, socket.AF_INET6]


def test_config_bat_loads_network_fix_for_every_python():
    config = (ROOT / "config.bat").read_text(encoding="ascii")
    assert 'set "PYTHONPATH=%~dp0server\\netfix"' in config
    assert config.index("PYTHONPATH") < config.index("model-storage.bat")
    assert 'export PYTHONPATH="$SOCIAL_SOUND_ROOT/server/netfix"' in (ROOT / "config.sh").read_text(encoding="utf-8")


def test_voxcpm2_reuses_encoded_reference_and_frees_gpu_memory():
    source = SERVER.read_text(encoding="utf-8")
    synth = source.split("def synth(", 1)[1].split("def preset_by_id(", 1)[0]
    assert "_voice_prompt_cache(model, ref" in synth and "_generate_with_prompt_cache(" in synth
    assert "model.generate(**kw)" in synth  # caminho antigo continua como reserva
    run = source.split("def run(fn):", 1)[1].split("_prompt_cache = {}", 1)[0]
    assert "finally:\n        free_gpu_memory()" in run
    assert "_model, _device = None, DEVICE" in run  # a CPU vale só para a tarefa que ficou sem memória


def test_small_gpus_keep_audio_vae_on_cpu():
    source = SERVER.read_text(encoding="utf-8")
    assert "class CpuAudioVAE(torch.nn.Module)" in source
    assert "total_memory < 8 * 1024**3" in source
    assert "tts.audio_vae = CpuAudioVAE(tts.audio_vae)" in source


def test_saved_studio_voices_work_with_cloning_engines_in_queue():
    api = (ROOT / "server" / "narration_api.py").read_text(encoding="utf-8")
    assert "def use_saved_voice_as_reference(payload: EnqueueRequest):" in api
    assert "use_saved_voice_as_reference(payload)\n        parts = split_for_duration" in api
    queue = (ROOT / "server" / "narracoes" / "app.js").read_text(encoding="utf-8")
    assert 'savedCloneVoices("omnivoice")' in queue and 'savedCloneVoices("f5tts")' in queue


def _pip_cache_from_config(tmp_path, preset=None):
    """Executa o config.bat de verdade com uma biblioteca falsa e devolve o PIP_CACHE_DIR resultante."""
    import os
    import subprocess
    install = tmp_path / "Social Sound"
    install.mkdir(parents=True)
    (install / "config.bat").write_bytes((ROOT / "config.bat").read_bytes())
    local, lib = tmp_path / "Local", tmp_path / "IA_MODELS"
    (local / "SocialNexus").mkdir(parents=True)
    (local / "SocialNexus" / "model-storage.bat").write_bytes(f'@echo off\r\nset "SOCIAL_NEXUS_MODELS_DIR={lib}"\r\n'.encode())
    script = install / "eco.bat"
    script.write_bytes(b'@echo off\r\ncall "%~dp0config.bat"\r\necho PIP=%PIP_CACHE_DIR%\r\n')
    env = {k: v for k, v in os.environ.items() if k not in ("PIP_CACHE_DIR", "SOCIAL_NEXUS_MODELS_DIR")}
    env.update(LOCALAPPDATA=str(local), USERPROFILE=str(tmp_path))
    if preset:
        env["PIP_CACHE_DIR"] = preset
    out = subprocess.run(["cmd", "/d", "/c", str(script)], env=env, capture_output=True, text=True, check=True,
                         stdin=subprocess.DEVNULL).stdout
    return lib, next(line[4:] for line in out.splitlines() if line.startswith("PIP="))


@pytest.mark.skipif(sys.platform != "win32", reason="config.bat só roda no Windows")
def test_pip_cache_always_goes_to_model_library(tmp_path):
    lib, value = _pip_cache_from_config(tmp_path / "a")
    assert Path(value) == lib / "Cache" / "pip"  # PyTorch e afins não vão mais para o C:
    lib, value = _pip_cache_from_config(tmp_path / "b", preset=r"E:\OutroCache\pip")
    assert Path(value) == lib / "Cache" / "pip"  # mesmo com outra pasta definida no Windows
    assert 'export PIP_CACHE_DIR="${SOCIAL_NEXUS_MODELS_DIR}/Cache/pip"' in (ROOT / "config.sh").read_text(encoding="utf-8")


def test_engine_workers_generate_offline_and_retry_downloads():
    engines = ROOT / "server" / "tts_engines"
    for name in ("chatterbox_worker.py", "omnivoice_worker.py"):
        source = (engines / name).read_text(encoding="utf-8")
        # a variável precisa valer antes de importar huggingface_hub/transformers
        assert source.index('os.environ.setdefault("HF_HUB_OFFLINE", "1")') < source.index("from huggingface_hub import")
        assert 'if sys.argv[1:2] != ["--download"]:' in source
        assert "def baixar(download, tentativas=5):" in source and "baixar(lambda: snapshot_download(" in source
