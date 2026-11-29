"""Lentidão do VoxCPM2 em placas de 6 GB e downloads parados por IPv6 quebrado."""
import importlib.util
import socket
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
