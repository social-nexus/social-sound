"""Fila de Narrações: pastas com data/hora/voz, pausa entre parágrafos, legenda SRT e atualização leve da tela."""
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from narration_api import create_narration_router  # noqa: E402
from narration_queue import split_for_duration  # noqa: E402


def _client(tmp_path, pauses):
    model = SimpleNamespace(tts_model=SimpleNamespace(sample_rate=16000))

    def fake_synth(model, text, style="", ref=None, transcript=None):
        # fala de 0,6 s (tom) para a legenda achar os blocos de fala
        t = np.arange(int(16000 * 0.6)) / 16000
        return (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)

    def fake_parse(text, pause=0.8):
        pauses.append(pause)
        out = []
        for i, line in enumerate(l for l in text.split("\n") if l.strip()):
            if i:
                out.append(("pause", pause))
            out.append(("text", line))
        return out

    app = FastAPI()
    app.include_router(create_narration_router(
        lock=threading.Lock(), run=lambda fn: fn(model), synth=fake_synth,
        ensure_preset=lambda model, preset: tmp_path / "preset.wav",
        preset_by_id=lambda pid: {"id": pid, "label": "Narrador Grave"},
        find_mine=lambda name: None, parse_text=fake_parse,
        split_sentences=lambda text: [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()],
        tighten=lambda wav, sample_rate: wav,
        data_dir=tmp_path / "data", output_dir=tmp_path / "audio",
    ))
    return TestClient(app)


def _wait(client, job_id):
    for _ in range(200):
        job = client.get(f"/api/narration/jobs/{job_id}").json()
        if job["status"] in {"completed", "failed"}:
            return job
        time.sleep(0.05)
    raise AssertionError("a narração não terminou")


def test_folder_has_date_time_and_voice_and_srt_is_written(tmp_path):
    pauses = []
    client = _client(tmp_path, pauses)
    body = {"text": "Primeira frase do texto.\nSegundo parágrafo aqui.", "voice": "preset:narrador-grave",
            "target_seconds": 15, "para_pause": 1.3, "make_srt": True, "srt_chars": 30}
    first = client.post("/api/narration/jobs", json=body).json()
    second = client.post("/api/narration/jobs", json={**body, "make_srt": False}).json()
    job = _wait(client, first["id"])
    assert job["status"] == "completed", job.get("error")
    folder = job["folder"]
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{2}h\d{2}_Narrador-Grave(_\d+)?", folder), folder
    job_dir = tmp_path / "audio" / folder
    assert (job_dir / f"{folder}.wav").is_file()
    srt = (job_dir / f"{folder}.srt").read_text(encoding="utf-8")
    assert "Primeira frase" in srt and "-->" in srt
    assert job["srt_url"].endswith(f"/{folder}.srt") and job["pending_candidates"] == 0
    assert 1.3 in pauses  # a pausa escolhida chega ao motor

    other = _wait(client, second["id"])
    assert other["folder"] != folder  # mesmo minuto, mesma voz: pasta própria
    assert other["srt_url"] is None  # sem legenda quando desmarcada


def test_split_keeps_line_breaks_inside_parts_for_paragraph_pauses():
    parts = split_for_duration("Um parágrafo curto.\nOutro parágrafo.\n\nTerceiro.", 30, 850)
    assert parts == ["Um parágrafo curto.\nOutro parágrafo.\nTerceiro."]


def test_queue_page_refreshes_lightly_and_keeps_players():
    js = (ROOT / "server" / "narracoes" / "app.js").read_text(encoding="utf-8")
    assert "setInterval(refresh,2000)" not in js
    assert "filaOcupada()?2000:15000" in js and "if(filaVisivel())await refresh()" in js
    assert "jobs.filter(j=>j.pending_candidates>0)" in js  # só pede versões de quem tem alguma
    assert "jobHtmlCache.get(job.id)!==code" in js  # não recria o que não mudou (o áudio não para)
    assert 'fresh.querySelector("details").open=true' in js  # lista de partes continua aberta
    html = (ROOT / "server" / "narracoes" / "index.html").read_text(encoding="utf-8")
    for item in ('data-tag="<short pause>"', 'data-tag="<pause 1s>"', 'data-tag="<long pause>"',
                 'id="paraPause"', 'id="makeSrt"', 'id="srtChars"'):
        assert item in html
    assert "para_pause:" in js and "make_srt:" in js and "srt_chars:" in js


def test_server_window_does_not_log_every_request():
    source = (ROOT / "server" / "server.py").read_text(encoding="utf-8")
    assert 'access_log=os.environ.get("SOCIAL_SOUND_ACCESS_LOG") == "1"' in source


def test_history_lists_newest_first_after_active_jobs(tmp_path):
    from narration_queue import NarrationQueue
    db = NarrationQueue(tmp_path / "q.sqlite3")
    ids = [db.enqueue(f"texto {i}", "preset:x", "voxcpm2", [f"texto {i}"])["id"] for i in range(3)]
    for job_id in ids[:2]:  # as duas primeiras terminam
        db.claim_next()
        db.finish(job_id)
    with db._connect() as conn:  # horários distintos, como na vida real
        conn.execute("UPDATE narration_jobs SET created_at='2026-01-01 10:00:00' WHERE id=?", (ids[0],))
        conn.execute("UPDATE narration_jobs SET created_at='2026-01-02 10:00:00' WHERE id=?", (ids[1],))
    assert [job["id"] for job in db.list_jobs()] == [ids[2], ids[1], ids[0]]


def test_harmless_connection_resets_are_hidden_from_the_server_window():
    source = (ROOT / "server" / "server.py").read_text(encoding="utf-8")
    assert 'logging.getLogger("asyncio").addFilter(_conexao_fechada_pelo_navegador)' in source
    namespace = {}
    start = source.index("def _conexao_fechada_pelo_navegador")
    exec(source[start:source.index("import logging  # noqa: E402")], namespace)
    keep = namespace["_conexao_fechada_pelo_navegador"]
    record = lambda exc: type("R", (), {"exc_info": (type(exc), exc, None) if exc else None})()
    assert keep(record(ConnectionResetError())) is False
    assert keep(record(RuntimeError("erro de verdade"))) is True and keep(record(None)) is True
