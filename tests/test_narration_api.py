import re
import sys
import time
import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
import narration_api
from narration_api import create_narration_router


def test_voxcpm_queue_generates_parts_and_requires_candidate_approval(tmp_path, monkeypatch):
    model = SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))

    def fake_run(fn):
        return fn(model)

    def fake_synth(model, text, style="", ref=None, transcript=None):
        # Distinct deterministic samples make the generated WAV non-empty.
        return np.full(2400, min(len(text) / 100, 0.8), dtype=np.float32)

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=fake_run,
        synth=fake_synth,
        ensure_preset=lambda model, preset: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
    ))
    client = TestClient(app)
    catalogue = client.get("/api/narration/engines")
    assert catalogue.status_code == 200
    assert len(catalogue.json()["engines"]) == 5
    engines = {item["id"]: item for item in catalogue.json()["engines"]}
    assert engines["voxcpm2"]["installed"] is True
    assert engines["supertonic3"]["installed"] is False
    assert engines["omnivoice"]["installed"] is False
    assert engines["f5tts"]["installed"] is False

    # The readiness check must reject incomplete ONNX caches, then accept the
    # complete required model/config files plus a valid voice-style JSON.
    super_python = tmp_path / "fake-supertonic-python"
    super_python.write_bytes(b"python")
    super_cache = tmp_path / "supertonic-cache"
    onnx = super_cache / "onnx"
    styles = super_cache / "voice_styles"
    onnx.mkdir(parents=True)
    styles.mkdir()
    monkeypatch.setenv("SOCIAL_SOUND_SUPERTONIC_PYTHON", str(super_python))
    monkeypatch.setenv("SUPERTONIC_CACHE_DIR", str(super_cache))
    (onnx / "duration_predictor.onnx").write_bytes(b"fake")
    incomplete = client.get("/api/narration/engines").json()["engines"]
    assert next(e for e in incomplete if e["id"] == "supertonic3")["installed"] is False
    for name in ("text_encoder.onnx", "vector_estimator.onnx", "vocoder.onnx", "tts.json", "unicode_indexer.json"):
        (onnx / name).write_bytes(b"fake")
    (styles / "voice.json").write_text('{"style": "fake"}', encoding="utf-8")
    complete = client.get("/api/narration/engines").json()["engines"]
    assert next(e for e in complete if e["id"] == "supertonic3")["installed"] is True
    (onnx / "vocoder.onnx").unlink()
    incomplete_again = client.get("/api/narration/engines").json()["engines"]
    assert next(e for e in incomplete_again if e["id"] == "supertonic3")["installed"] is False
    unavailable = client.post("/api/narration/jobs", json={
        "text": "Teste Supertonic.",
        "engine": "supertonic3",
        "voice": "supertonic:M1",
    })
    assert unavailable.status_code == 409
    omni_unavailable = client.post("/api/narration/jobs", json={"text": "Teste OmniVoice.", "engine": "omnivoice", "voice": "omnivoice:auto"})
    assert omni_unavailable.status_code == 409
    f5_unavailable = client.post("/api/narration/jobs", json={"text": "Teste F5.", "engine": "f5tts", "voice": "f5tts:clone"})
    assert f5_unavailable.status_code == 409
    text = "Esta é uma frase de teste para a narração. " * 12

    paused = client.post("/api/narration/queue/pause")
    assert paused.status_code == 200
    assert client.get("/api/narration/queue/status").json()["paused"] is True

    created = client.post("/api/narration/jobs", json={
        "text": text,
        "voice": "preset:narrador-grave",
        "target_seconds": 15,
        "chars_per_minute": 300,
    })
    assert created.status_code == 200
    job_id = created.json()["id"]

    second = client.post("/api/narration/jobs", json={
        "text": text,
        "voice": "preset:narrador-grave",
        "target_seconds": 15,
        "chars_per_minute": 300,
    })
    assert second.status_code == 200
    second_id = second.json()["id"]
    assert client.post(f"/api/narration/jobs/{second_id}/move-up").status_code == 200
    ordered = client.get("/api/narration/jobs").json()["jobs"]
    queued_ids = [item["id"] for item in ordered if item["status"] == "queued"]
    assert queued_ids[:2] == [second_id, job_id]
    assert client.delete(f"/api/narration/jobs/{second_id}").status_code == 200
    resumed = client.post("/api/narration/queue/resume")
    assert resumed.status_code == 200
    assert client.get("/api/narration/queue/status").json()["paused"] is False

    finished = None
    for _ in range(100):
        response = client.get(f"/api/narration/jobs/{job_id}")
        assert response.status_code == 200
        finished = response.json()
        if finished["status"] in {"completed", "failed"}:
            break
        time.sleep(0.05)

    assert finished["status"] == "completed", finished.get("error")
    assert len(finished["parts"]) > 1
    original_path = finished["parts"][0]["audio_path"]
    assert Path(original_path).is_file()
    # Pasta com data, hora e voz; o áudio completo tem o mesmo nome da pasta.
    folder = finished["folder"]
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{2}h\d{2}_.+", folder), folder
    job_dir = tmp_path / "audio" / folder
    assert (job_dir / f"{folder}.wav").is_file()
    assert finished["audio_url"].endswith(f"/{folder}.wav")

    regenerated = client.post(f"/api/narration/jobs/{job_id}/parts/0/regenerate")
    assert regenerated.status_code == 200
    candidate = regenerated.json()
    restored = client.get(f"/api/narration/jobs/{job_id}/candidates")
    assert restored.status_code == 200
    assert restored.json()["candidates"][0]["id"] == candidate["candidate_id"]
    duplicate = client.post(f"/api/narration/jobs/{job_id}/parts/0/regenerate")
    assert duplicate.status_code == 409
    still_original = client.get(f"/api/narration/jobs/{job_id}").json()
    assert still_original["parts"][0]["audio_path"] == original_path

    # A failed final file replacement must not publish the candidate in SQLite
    # or damage the previously completed narration.
    import narration_api
    full_audio = job_dir / f"{folder}.wav"
    original_full_audio = full_audio.read_bytes()
    original_replace = narration_api.os.replace

    def fail_published_audio_replace(source, destination):
        if Path(source).name == "completo_aprovacao.tmp.wav" and Path(destination) == full_audio:
            raise OSError("falha simulada ao substituir áudio completo")
        return original_replace(source, destination)

    monkeypatch.setattr(narration_api.os, "replace", fail_published_audio_replace)
    failed_approval = client.post(f"/api/narration/candidates/{candidate['candidate_id']}/approve")
    assert failed_approval.status_code == 500
    after_failure = client.get(f"/api/narration/jobs/{job_id}").json()
    assert after_failure["parts"][0]["audio_path"] == original_path
    assert full_audio.read_bytes() == original_full_audio
    assert client.get(f"/api/narration/jobs/{job_id}/candidates").json()["candidates"][0]["status"] == "awaiting_approval"

    monkeypatch.setattr(narration_api.os, "replace", original_replace)
    # Simulate an older pending sibling from a concurrent/previous regen request.
    from narration_queue import NarrationQueue
    queue_db = NarrationQueue(tmp_path / "data" / "narration_queue.sqlite3")
    sibling_path = Path(job_dir / "stale_sibling.wav")
    sibling_path.write_bytes(Path(job_dir / candidate["audio_url"].split("/")[-1]).read_bytes())
    sibling_id = queue_db.stage_candidate(job_id, 0, str(sibling_path))
    approved = client.post(f"/api/narration/candidates/{candidate['candidate_id']}/approve")
    assert approved.status_code == 200
    assert queue_db.candidate(sibling_id)["status"] == "discarded"
    assert not sibling_path.exists()
    assert approved.status_code == 200
    assert approved.json()["parts"][0]["audio_path"] != original_path
    assert Path(job_dir / f"{folder}.wav").is_file()

    # A filesystem cleanup error after discard should not undo/report failure.
    second_candidate = client.post(f"/api/narration/jobs/{job_id}/parts/1/regenerate")
    assert second_candidate.status_code == 200
    second_id = second_candidate.json()["candidate_id"]
    import pathlib
    original_unlink = pathlib.Path.unlink
    def fail_candidate_cleanup(self, *args, **kwargs):
        if self.name.startswith("candidata_002_"):
            raise OSError("cleanup test failure")
        return original_unlink(self, *args, **kwargs)
    monkeypatch.setattr(pathlib.Path, "unlink", fail_candidate_cleanup)
    discarded = client.post(f"/api/narration/candidates/{second_id}/discard")
    assert discarded.status_code == 200
    assert client.get(f"/api/narration/jobs/{job_id}/candidates").json()["candidates"] == []
    monkeypatch.setattr(pathlib.Path, "unlink", original_unlink)


def test_f5tts_readiness_rejects_empty_and_partial_cache_artifacts(tmp_path, monkeypatch):
    runtime = tmp_path / "f5-runtime"
    if sys.platform == "win32":
        python = runtime / "Scripts" / "python.exe"
        package_dir = runtime / "Lib" / "site-packages" / "f5_tts"
    else:
        python = runtime / "bin" / "python"
        package_dir = runtime / "lib" / "python3.11" / "site-packages" / "f5_tts"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"fake python")
    package_dir.mkdir(parents=True)
    cache = tmp_path / "hf-cache"
    model = cache / "models--Cataldir--F5-TTS-pt-br" / "snapshots" / "model"
    vocoder = cache / "models--charactr--vocos-mel-24khz" / "snapshots" / "vocoder"
    model.mkdir(parents=True)
    vocoder.mkdir(parents=True)
    monkeypatch.setenv("SOCIAL_SOUND_F5TTS_PYTHON", str(python))
    monkeypatch.setenv("HF_HUB_CACHE", str(cache))

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
    ))
    client = TestClient(app)
    def installed():
        return next(engine for engine in client.get("/api/narration/engines").json()["engines"] if engine["id"] == "f5tts")["installed"]

    (model / "model_last.safetensors").write_bytes(b"weights")
    assert installed() is False  # missing vocab and vocoder artifacts
    (model / "vocab.txt").write_text("vocab", encoding="utf-8")
    (vocoder / "config.yaml").write_text("config", encoding="utf-8")
    (vocoder / "pytorch_model.bin").write_bytes(b"vocoder")
    assert installed() is True
    (vocoder / "pytorch_model.bin").write_bytes(b"")
    assert installed() is False  # empty artifact should not count as installed


def test_f5tts_job_reuses_one_worker_and_preserves_completed_parts_on_retry(tmp_path, monkeypatch):
    import json
    import soundfile as sf
    import narration_api

    runtime = tmp_path / "f5-runtime"
    python = runtime / "Scripts" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"fake python")
    (runtime / "Lib" / "site-packages" / "f5_tts").mkdir(parents=True)
    (runtime / "lib" / "python3.11" / "site-packages" / "f5_tts").mkdir(parents=True)
    cache = tmp_path / "hf-cache"
    model_snapshot = cache / "models--Cataldir--F5-TTS-pt-br" / "snapshots" / "model"
    vocoder_snapshot = cache / "models--charactr--vocos-mel-24khz" / "snapshots" / "vocoder"
    model_snapshot.mkdir(parents=True)
    vocoder_snapshot.mkdir(parents=True)
    (model_snapshot / "model_last.safetensors").write_bytes(b"checkpoint")
    (model_snapshot / "vocab.txt").write_text("vocab", encoding="utf-8")
    (vocoder_snapshot / "config.yaml").write_text("config", encoding="utf-8")
    (vocoder_snapshot / "pytorch_model.bin").write_bytes(b"vocoder")
    monkeypatch.setenv("SOCIAL_SOUND_F5TTS_PYTHON", str(python))
    monkeypatch.setenv("HF_HUB_CACHE", str(cache))

    calls = []
    def fake_worker_process(command, *, timeout, env):
        request = json.loads(Path(command[-1]).read_text(encoding="utf-8"))
        calls.append(request)
        completed = request["parts"] if len(calls) > 1 else request["parts"][:1]
        for item in completed:
            target = Path(item["output"])
            target.parent.mkdir(parents=True, exist_ok=True)
            sf.write(str(target), np.zeros(2400, dtype=np.float32), 24000)
        return SimpleNamespace(returncode=0 if len(calls) > 1 else 1,
                               stderr="" if len(calls) > 1 else "falha simulada",
                               stdout="")

    monkeypatch.setattr(narration_api, "_run_worker_process", fake_worker_process)
    data_dir = tmp_path / "data"
    references = data_dir / "narration_references"
    references.mkdir(parents=True)
    reference = references / "reference.wav"
    sf.write(str(reference), np.zeros(2400, dtype=np.float32), 24000)

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: reference,
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=data_dir,
        output_dir=tmp_path / "audio",
    ))
    client = TestClient(app)
    # A partial Hugging Face snapshot must not be reported as installed.
    (model_snapshot / "vocab.txt").unlink()
    engines = {item["id"]: item for item in client.get("/api/narration/engines").json()["engines"]}
    assert engines["f5tts"]["installed"] is False
    (model_snapshot / "vocab.txt").write_text("vocab", encoding="utf-8")
    engines = {item["id"]: item for item in client.get("/api/narration/engines").json()["engines"]}
    assert engines["f5tts"]["installed"] is True
    response = client.post("/api/narration/jobs", json={
        "text": ("Primeira frase para teste. Segunda frase para teste. "
                 "Terceira frase para teste. Quarta frase para teste."),
        "engine": "f5tts", "voice": "f5tts:clone",
        "reference_audio": str(reference), "reference_text": "Texto de referência.",
        "target_seconds": 15, "chars_per_minute": 300,
    })
    assert response.status_code == 200, response.text
    job_id = response.json()["id"]
    failed = None
    for _ in range(100):
        failed = client.get(f"/api/narration/jobs/{job_id}").json()
        if failed["status"] == "failed":
            break
        time.sleep(0.05)
    assert failed["status"] == "failed"
    assert len(calls) == 1
    assert len(calls[0]["parts"]) == len(failed["parts"])
    completed = [part for part in failed["parts"] if part["status"] == "completed"]
    assert len(completed) == 1
    first_audio = Path(completed[0]["audio_path"])
    # Corrupt a previously completed WAV; retry must validate and regenerate it.
    first_audio.write_bytes(b"broken wav")
    assert client.post(f"/api/narration/jobs/{job_id}/requeue").status_code == 200
    finished = None
    for _ in range(100):
        finished = client.get(f"/api/narration/jobs/{job_id}").json()
        if finished["status"] in {"completed", "failed"}:
            break
        time.sleep(0.05)
    assert finished["status"] == "completed", finished.get("error")
    assert len(calls) == 2
    assert len(calls[1]["parts"]) == len(failed["parts"])
    assert first_audio.read_bytes() != b"broken wav"
    assert sf.info(str(first_audio)).frames > 0
    assert all(part["status"] == "completed" for part in finished["parts"])


def test_omnivoice_catalog_uses_explicit_huggingface_hub_cache(tmp_path, monkeypatch):
    runtime = tmp_path / "omni-runtime"
    python = runtime / "Scripts" / "python.exe"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"fake python")
    (runtime / "Lib" / "site-packages" / "omnivoice").mkdir(parents=True)
    (runtime / "lib" / "python3.11" / "site-packages" / "omnivoice").mkdir(parents=True)
    cache = tmp_path / "custom-hf-cache"
    model_snapshot = cache / "models--k2-fsa--OmniVoice" / "snapshots" / "model"
    tokenizer_snapshot = cache / "models--bosonai--higgs-audio-v2-tokenizer" / "snapshots" / "tokenizer"
    model_snapshot.mkdir(parents=True)
    tokenizer_snapshot.mkdir(parents=True)
    for filename in ("config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json"):
        (model_snapshot / filename).write_bytes(b"fake")
    for filename in ("config.json", "model.safetensors"):
        (tokenizer_snapshot / filename).write_bytes(b"fake")
    monkeypatch.setenv("SOCIAL_SOUND_OMNIVOICE_PYTHON", str(python))
    monkeypatch.setenv("HF_HOME", str(tmp_path / "different-hf-home"))
    monkeypatch.setenv("HF_HUB_CACHE", str(cache))

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
    ))
    engines = {item["id"]: item for item in TestClient(app).get("/api/narration/engines").json()["engines"]}
    assert engines["omnivoice"]["installed"] is True


def test_concurrent_regeneration_requests_only_create_one_pending_candidate(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import threading

    regeneration_started = threading.Event()
    release_regeneration = threading.Event()
    regeneration_count = {"value": 0}
    regenerating = {"value": False}

    def fake_synth(model, text, style="", ref=None, transcript=None):
        if regenerating["value"]:
            regeneration_count["value"] += 1
            if regeneration_count["value"] == 1:
                regeneration_started.set()
                assert release_regeneration.wait(timeout=5)
        return np.zeros(2400, dtype=np.float32)

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=fake_synth,
        ensure_preset=lambda model, preset: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
    ))
    client = TestClient(app)
    text = "Primeira frase. Segunda frase. Terceira frase. Quarta frase."
    created = client.post("/api/narration/jobs", json={
        "text": text, "voice": "preset:narrador-grave",
        "target_seconds": 15, "chars_per_minute": 300,
    })
    assert created.status_code == 200
    job_id = created.json()["id"]
    completed = None
    for _ in range(100):
        completed = client.get(f"/api/narration/jobs/{job_id}").json()
        if completed["status"] in {"completed", "failed"}:
            break
        time.sleep(0.05)
    assert completed["status"] == "completed", completed.get("error")

    regenerating["value"] = True
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(client.post, f"/api/narration/jobs/{job_id}/parts/0/regenerate")
        assert regeneration_started.wait(timeout=5)
        second = pool.submit(client.post, f"/api/narration/jobs/{job_id}/parts/0/regenerate")
        # Let the second request reach the old pre-lock check while the first
        # synthesis is deliberately held inside the inference lock.
        time.sleep(0.15)
        release_regeneration.set()
        first_response = first.result(timeout=10)
        second_response = second.result(timeout=10)

    assert first_response.status_code == 200, first_response.text
    assert second_response.status_code == 409, second_response.text
    pending = client.get(f"/api/narration/jobs/{job_id}/candidates").json()["candidates"]
    assert len(pending) == 1
    assert pending[0]["id"] == first_response.json()["candidate_id"]



def test_installer_termination_kills_windows_process_tree(monkeypatch):
    import narration_api

    class FakeProcess:
        pid = 4321

        def __init__(self):
            self.alive = True
            self.killed = False
            self.waited = False

        def poll(self):
            return None if self.alive else 0

        def kill(self):
            self.killed = True
            self.alive = False

        def wait(self, timeout=None):
            self.waited = True
            return 0

    process = FakeProcess()
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        process.alive = False
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(narration_api, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(narration_api.subprocess, "run", fake_run)
    narration_api._terminate_process_tree(process)

    assert calls
    assert calls[0][0] == ["taskkill", "/PID", "4321", "/T", "/F"]
    assert calls[0][1]["timeout"] == 15
    assert process.waited
    assert not process.killed


def test_installer_termination_falls_back_to_killing_parent(monkeypatch):
    import narration_api

    class FakeProcess:
        pid = 9876

        def __init__(self):
            self.alive = True
            self.killed = False
            self.waited = False

        def poll(self):
            return None if self.alive else 0

        def kill(self):
            self.killed = True
            self.alive = False

        def wait(self, timeout=None):
            self.waited = True
            return 0

    process = FakeProcess()
    monkeypatch.setattr(narration_api, "os", SimpleNamespace(name="nt"))

    def failed_taskkill(*args, **kwargs):
        raise OSError("taskkill indisponível")

    monkeypatch.setattr(narration_api.subprocess, "run", failed_taskkill)
    narration_api._terminate_process_tree(process)

    assert process.killed
    assert process.waited



def test_worker_process_returns_captured_output(monkeypatch):
    class FakeProcess:
        pid = 1234
        returncode = 0
        _social_sound_new_session = False

        def __init__(self, *args, **kwargs):
            self.kwargs = kwargs

        def communicate(self, timeout=None):
            assert timeout == 5
            return "worker output", ""

    monkeypatch.setattr(narration_api.subprocess, "Popen", FakeProcess)
    result = narration_api._run_worker_process(["python", "worker.py"], timeout=5, env={})
    assert result.returncode == 0
    assert result.stdout == "worker output"
    assert result.stderr == ""


def test_worker_process_timeout_terminates_process_tree(monkeypatch):
    class FakeProcess:
        pid = 4321
        returncode = None
        _social_sound_new_session = False

        def __init__(self, *args, **kwargs):
            self.calls = 0

        def communicate(self, timeout=None):
            self.calls += 1
            if self.calls == 1:
                raise narration_api.subprocess.TimeoutExpired(["worker"], timeout, output="partial")
            self.returncode = -9
            return "partial", "terminated"

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            return self.returncode

        def kill(self):
            self.returncode = -9

    process = FakeProcess()
    monkeypatch.setattr(narration_api.subprocess, "Popen", lambda *args, **kwargs: process)
    terminated = []
    monkeypatch.setattr(narration_api, "_terminate_process_tree", lambda proc: terminated.append(proc))
    try:
        narration_api._run_worker_process(["worker"], timeout=1, env={})
        assert False, "Expected worker timeout"
    except narration_api.subprocess.TimeoutExpired as exc:
        assert exc.timeout == 1
        assert "partial" in str(exc.output)
    assert terminated == [process]
    assert process.calls == 2

def test_process_tree_termination_does_not_signal_exited_parent(monkeypatch):
    import narration_api

    class ExitedProcess:
        pid = 2468

        def poll(self):
            return 0

    calls = []
    monkeypatch.setattr(narration_api.subprocess, "run",
                        lambda *args, **kwargs: calls.append((args, kwargs)))
    narration_api._terminate_process_tree(ExitedProcess())
    assert calls == []

def test_optional_engine_uninstall_removes_only_its_owned_files(tmp_path, monkeypatch):
    import narration_api

    server_dir = tmp_path / "server"
    (server_dir / ".venvs" / "omnivoice").mkdir(parents=True)
    (server_dir / ".venvs" / "omnivoice" / "marker.txt").write_text("venv")
    monkeypatch.setattr(narration_api, "__file__", str(server_dir / "narration_api.py"))
    hf_cache = tmp_path / "shared-hf" / "hub"
    model_cache = hf_cache / "models--k2-fsa--OmniVoice"
    tokenizer_cache = hf_cache / "models--bosonai--higgs-audio-v2-tokenizer"
    unrelated_cache = hf_cache / "models--another-app--model"
    for folder in (model_cache, tokenizer_cache, unrelated_cache):
        folder.mkdir(parents=True)
        (folder / "marker.bin").write_bytes(b"model")
    monkeypatch.setenv("HF_HUB_CACHE", str(hf_cache))

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(), run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav", preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None, parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text], tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data", output_dir=tmp_path / "audio",
    ))
    client = TestClient(app)
    response = client.request("DELETE", "/api/narration/engines/omnivoice", json={})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["removed_bytes"] > 0
    assert result["preserved"]
    assert not (server_dir / ".venvs" / "omnivoice").exists()
    assert model_cache.exists() and tokenizer_cache.exists()
    assert unrelated_cache.exists()


def test_optional_engine_uninstall_can_remove_only_selected_shared_hf_repositories(tmp_path, monkeypatch):
    import narration_api

    server_dir = tmp_path / "server"
    (server_dir / ".venvs" / "f5tts").mkdir(parents=True)
    monkeypatch.setattr(narration_api, "__file__", str(server_dir / "narration_api.py"))
    hf_cache = tmp_path / "shared-hf" / "hub"
    model_cache = hf_cache / "models--Cataldir--F5-TTS-pt-br"
    vocoder_cache = hf_cache / "models--charactr--vocos-mel-24khz"
    unrelated_cache = hf_cache / "models--other--shared"
    for folder in (model_cache, vocoder_cache, unrelated_cache):
        folder.mkdir(parents=True)
        (folder / "marker.bin").write_bytes(b"model")
    monkeypatch.setenv("HF_HUB_CACHE", str(hf_cache))

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(), run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav", preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None, parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text], tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data", output_dir=tmp_path / "audio",
    ))
    client = TestClient(app)
    response = client.request("DELETE", "/api/narration/engines/f5tts", json={"delete_shared_cache": True})
    assert response.status_code == 200, response.text
    assert response.json()["shared_cache_deleted"] is True
    assert not model_cache.exists() and not vocoder_cache.exists()
    assert unrelated_cache.exists()


def test_engine_installer_shutdown_handler_is_registered(tmp_path):
    existing_threads = {thread.ident for thread in threading.enumerate()}
    app = FastAPI()
    router = create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
    )
    # FastAPI invokes router shutdown handlers when the hosting application exits.
    assert any(callable(handler) for handler in router.on_shutdown)
    queue_thread = next(
        thread for thread in threading.enumerate()
        if thread.name == "social-sound-narration-queue" and thread.ident not in existing_threads
    )
    for handler in router.on_shutdown:
        handler()
    assert not queue_thread.is_alive(), "queue worker should stop promptly when idle"


def test_supertonic_uninstall_preserves_custom_model_cache(tmp_path, monkeypatch):
    import narration_api

    server_dir = tmp_path / "server"
    (server_dir / ".venvs" / "supertonic").mkdir(parents=True)
    monkeypatch.setattr(narration_api, "__file__", str(server_dir / "narration_api.py"))
    custom_cache = tmp_path / "user-models" / "Narradores" / "Supertonic3"
    custom_cache.mkdir(parents=True)
    marker = custom_cache / "weights.onnx"
    marker.write_bytes(b"custom model")
    monkeypatch.setenv("SUPERTONIC_CACHE_DIR", str(custom_cache))

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
    ))
    response = TestClient(app).request("DELETE", "/api/narration/engines/supertonic3", json={})

    assert response.status_code == 200, response.text
    assert marker.read_bytes() == b"custom model"
    assert any("personalizado" in item for item in response.json()["preserved"])
    assert not (server_dir / ".venvs" / "supertonic").exists()


def test_voxcpm2_cleanup_unloads_model_and_removes_only_its_hf_cache(tmp_path, monkeypatch):
    import narration_api

    hf_cache = tmp_path / "shared-hf" / "hub"
    model_cache = hf_cache / "models--openbmb--VoxCPM2"
    unrelated_cache = hf_cache / "models--other--model"
    for folder in (model_cache, unrelated_cache):
        folder.mkdir(parents=True)
        (folder / "weights.bin").write_bytes(b"weights")
    monkeypatch.setenv("HF_HUB_CACHE", str(hf_cache))
    unloaded = []

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
        unload_engine=lambda: unloaded.append(True),
    ))
    response = TestClient(app).request("DELETE", "/api/narration/engines/voxcpm2",
                                       json={"delete_shared_cache": True})

    assert response.status_code == 200, response.text
    assert unloaded == [True]
    assert not model_cache.exists()
    assert unrelated_cache.exists()
    assert response.json()["removed_bytes"] > 0


def test_voxcpm2_cleanup_preserves_shared_weights_when_not_confirmed(tmp_path, monkeypatch):
    hf_cache = tmp_path / "shared-hf" / "hub"
    model_cache = hf_cache / "models--openbmb--VoxCPM2"
    model_cache.mkdir(parents=True)
    (model_cache / "weights.bin").write_bytes(b"weights")
    monkeypatch.setenv("HF_HUB_CACHE", str(hf_cache))

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
        unload_engine=lambda: None,
    ))
    response = TestClient(app).request("DELETE", "/api/narration/engines/voxcpm2", json={})

    assert response.status_code == 200, response.text
    assert model_cache.exists()
    assert any("preservados" in item for item in response.json()["preserved"])


def test_omnivoice_readiness_rejects_partial_huggingface_snapshots(tmp_path, monkeypatch):
    import os

    hf_cache = tmp_path / "hf-cache"
    model_snapshots = hf_cache / "models--k2-fsa--OmniVoice" / "snapshots"
    tokenizer_snapshots = hf_cache / "models--bosonai--higgs-audio-v2-tokenizer" / "snapshots"
    model_snapshot = model_snapshots / "model-revision"
    tokenizer_snapshot = tokenizer_snapshots / "tokenizer-revision"
    model_snapshot.mkdir(parents=True)
    tokenizer_snapshot.mkdir(parents=True)
    monkeypatch.setenv("HF_HUB_CACHE", str(hf_cache))

    venv = tmp_path / "omnivoice-venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True)
    python.write_bytes(b"python")
    runtime_root = python.parent.parent
    package = runtime_root / ("Lib/site-packages/omnivoice" if os.name == "nt"
                             else "lib/python3.11/site-packages/omnivoice")
    package.mkdir(parents=True)
    monkeypatch.setenv("SOCIAL_SOUND_OMNIVOICE_PYTHON", str(python))

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(),
        run=lambda fn: fn(SimpleNamespace(tts_model=SimpleNamespace(sample_rate=24000))),
        synth=lambda *args, **kwargs: np.zeros(2400, dtype=np.float32),
        ensure_preset=lambda *args: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid},
        find_mine=lambda name: None,
        parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [text],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data",
        output_dir=tmp_path / "audio",
    ))
    client = TestClient(app)

    def engine_ready():
        engines = client.get("/api/narration/engines").json()["engines"]
        return next(item for item in engines if item["id"] == "omnivoice")["installed"]

    assert engine_ready() is False
    # Some files present is not sufficient; require inference-critical artifacts.
    for filename in ("config.json", "model.safetensors"):
        (model_snapshot / filename).write_bytes(b"fake")
    (tokenizer_snapshot / "config.json").write_bytes(b"fake")
    assert engine_ready() is False
    for filename in ("tokenizer.json", "tokenizer_config.json"):
        (model_snapshot / filename).write_bytes(b"fake")
    (tokenizer_snapshot / "model.safetensors").write_bytes(b"fake")
    assert engine_ready() is True
    (model_snapshot / "model.safetensors").unlink()
    assert engine_ready() is False


def test_shutdown_terminates_tracked_external_worker_process(monkeypatch):
    class FakeProcess:
        pid = 321987
        _social_sound_new_session = False
        def __init__(self):
            self.killed = False
        def poll(self):
            return None if not self.killed else -9
        def kill(self):
            self.killed = True
        def wait(self, timeout=None):
            return -9

    process = FakeProcess()
    with narration_api._ACTIVE_WORKER_PROCESSES_LOCK:
        narration_api._ACTIVE_WORKER_PROCESSES.clear()
        narration_api._WORKER_SHUTDOWN_REQUESTED = False
        narration_api._ACTIVE_WORKER_PROCESSES[process.pid] = process
    narration_api._terminate_active_worker_processes()
    assert process.killed is True
    assert narration_api._WORKER_SHUTDOWN_REQUESTED is True
    with narration_api._ACTIVE_WORKER_PROCESSES_LOCK:
        narration_api._ACTIVE_WORKER_PROCESSES.clear()
        narration_api._WORKER_SHUTDOWN_REQUESTED = False


def test_process_tree_terminates_posix_group_even_when_parent_exited(monkeypatch):
    calls = []
    class ExitedProcess:
        pid = 123456
        _social_sound_new_session = True
        def poll(self):
            return 0
        def wait(self, timeout=None):
            return 0

    import signal
    # Windows Python does not expose SIGKILL; simulate the POSIX constant so
    # the platform-independent group-kill branch can still be unit-tested.
    kill_signal = getattr(signal, "SIGKILL", signal.SIGTERM)
    monkeypatch.setattr(signal, "SIGKILL", kill_signal, raising=False)
    fake_os = SimpleNamespace(
        name="posix",
        killpg=lambda pgid, sig: calls.append((pgid, sig)),
    )
    monkeypatch.setattr(narration_api, "os", fake_os)
    narration_api._terminate_process_tree(ExitedProcess())
    assert calls == [(123456, kill_signal)]


def test_engine_installer_command_runs_bat_in_folder_with_spaces(tmp_path):
    """Numa lista de argumentos, o Python escapava as aspas (\\") e o cmd não achava o .bat."""
    import subprocess
    import sys
    import pytest
    from narration_api import installer_command_line
    if sys.platform != "win32":
        pytest.skip("instalador .bat só roda no Windows")
    folder = tmp_path / "Social Sound (teste) ção"
    folder.mkdir()
    script = folder / "instalar-teste.bat"
    script.write_bytes(b"@echo off\r\necho instalou\r\nexit /b 3\r\n")
    result = subprocess.run(installer_command_line(script), cwd=str(folder), capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    assert result.returncode == 3
    assert "instalou" in result.stdout
    source = (Path(__file__).resolve().parents[1] / "server" / "narration_api.py").read_text(encoding="utf-8")
    assert "subprocess.Popen(installer_command_line(script_path)" in source
