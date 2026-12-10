"""Fila de Narrações: editar o texto de uma parte antes de pedir uma nova versão."""
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
import narration_api  # noqa: E402
from narration_queue import NarrationQueue  # noqa: E402

TEXT = " ".join(f"Esta é a frase número {i} do roteiro de teste da fila." for i in range(8))


@pytest.fixture
def fila(tmp_path):
    spoken = []
    model = SimpleNamespace(tts_model=SimpleNamespace(sample_rate=16000))

    def synth(model, text, style="", ref=None, transcript=None):
        spoken.append(text)
        t = np.arange(int(16000 * 0.6)) / 16000
        return (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)

    app = FastAPI()
    app.include_router(narration_api.create_narration_router(
        lock=threading.Lock(), run=lambda fn: fn(model), synth=synth,
        ensure_preset=lambda model, preset: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid, "label": "Narrador"},
        find_mine=lambda name: None, parse_text=lambda text, pause=0.8: [("text", text)],
        split_sentences=lambda text: [s for s in re.split(r"(?<=[.!?])\s+", text) if s],
        tighten=lambda wav, sr: wav, data_dir=tmp_path / "data", output_dir=tmp_path / "audio"))
    client = TestClient(app)
    job_id = client.post("/api/narration/jobs", json={
        "text": TEXT, "voice": "preset:x", "target_seconds": 15, "make_srt": True}).json()["id"]
    for _ in range(200):
        job = client.get(f"/api/narration/jobs/{job_id}").json()
        if job["status"] in {"completed", "failed"}:
            break
        time.sleep(0.05)
    assert job["status"] == "completed", job.get("error")
    assert len(job["parts"]) >= 2
    spoken.clear()
    return SimpleNamespace(client=client, job=job, id=job_id, spoken=spoken, dir=tmp_path / "audio" / job["folder"])


def _regen(fila, part, **body):
    return fila.client.post(f"/api/narration/jobs/{fila.id}/parts/{part}/regenerate", json=body)


def test_edited_text_is_spoken_but_only_replaces_the_part_after_approval(fila):
    created = _regen(fila, 0, text="  Texto corrigido pela pessoa.  ")
    assert created.status_code == 200, created.text
    assert fila.spoken == ["Texto corrigido pela pessoa."]
    job = fila.client.get(f"/api/narration/jobs/{fila.id}").json()
    assert job["parts"][0]["text"] == fila.job["parts"][0]["text"]  # ainda o original
    candidate = fila.client.get(f"/api/narration/jobs/{fila.id}/candidates").json()["candidates"][0]
    assert candidate["text"] == "Texto corrigido pela pessoa."

    approved = fila.client.post(f"/api/narration/candidates/{candidate['id']}/approve").json()
    assert approved["parts"][0]["text"] == "Texto corrigido pela pessoa."
    assert approved["parts"][1]["text"] == fila.job["parts"][1]["text"]
    # a legenda acompanha o novo áudio e o novo texto
    assert "Texto corrigido" in (fila.dir / f"{fila.job['folder']}.srt").read_text(encoding="utf-8")


def test_discarding_keeps_the_original_text_and_empty_text_is_refused(fila):
    candidate = _regen(fila, 0, text="Não gostei desta.").json()["candidate_id"]
    assert fila.client.post(f"/api/narration/candidates/{candidate}/discard").status_code == 200
    job = fila.client.get(f"/api/narration/jobs/{fila.id}").json()
    assert job["parts"][0]["text"] == fila.job["parts"][0]["text"]
    assert _regen(fila, 0, text="   ").status_code == 400


def test_regenerating_without_editing_still_uses_the_current_text(fila):
    assert fila.client.post(f"/api/narration/jobs/{fila.id}/parts/0/regenerate").status_code == 200
    assert " ".join(fila.spoken) == fila.job["parts"][0]["text"]
    candidate = fila.client.get(f"/api/narration/jobs/{fila.id}/candidates").json()["candidates"][0]
    assert candidate["text"] is None


def test_approving_one_part_keeps_pending_versions_of_the_other_parts(fila):
    first = _regen(fila, 0, text="Nova primeira parte.").json()["candidate_id"]
    second = _regen(fila, 1, text="Nova segunda parte.").json()["candidate_id"]
    assert fila.client.post(f"/api/narration/candidates/{first}/approve").status_code == 200
    pending = fila.client.get(f"/api/narration/jobs/{fila.id}/candidates").json()["candidates"]
    assert [c["id"] for c in pending] == [second]
    assert Path(pending[0]["audio_path"]).is_file()
    approved = fila.client.post(f"/api/narration/candidates/{second}/approve")
    assert approved.status_code == 200, approved.text
    assert [p["text"] for p in approved.json()["parts"][:2]] == ["Nova primeira parte.", "Nova segunda parte."]


def test_existing_database_gains_the_text_column(tmp_path):
    path = tmp_path / "antigo.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE narration_candidates (id TEXT PRIMARY KEY, job_id TEXT NOT NULL, part_index INTEGER NOT NULL, "
                   "audio_path TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'awaiting_approval', created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        db.execute("INSERT INTO narration_candidates(id,job_id,part_index,audio_path) VALUES('c','j',0,'x.wav')")
    NarrationQueue(path)
    assert NarrationQueue(path).candidate("c")["text"] is None  # abre de novo sem erro e mantém os dados


def test_chatterbox_parts_can_be_regenerated_and_page_has_the_editor():
    api = (ROOT / "server" / "narration_api.py").read_text(encoding="utf-8")
    render = api.split("def render_piece(", 1)[1].split("def merge_parts(", 1)[0]
    assert 'job.get("engine") == "chatterbox"' in render and 'run_engine_parts("chatterbox"' in render
    js = (ROOT / "server" / "narracoes" / "app.js").read_text(encoding="utf-8")
    for item in ('data-action="edit"', 'data-action="regen-text"', 'data-action="edit-cancel"', "data-editor=", "const drafts=new Map()"):
        assert item in js, item
