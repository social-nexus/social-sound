"""Seletor de motor no Diálogo e motor opcional Chatterbox Multilingual (licença MIT)."""
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
import dialogo  # noqa: E402
import voice_reference  # noqa: E402
from tts_engine_catalog import ENGINES, public_catalog  # noqa: E402

OPTS = {"pausa_falas": 0.5, "para_pause": 0.8, "max_chars": 42, "nome_na_legenda": True}


def _ctx(tmp_path, calls, ready=True):
    voices = tmp_path / "voices"
    voices.mkdir(exist_ok=True)
    for name in ("Ana", "Bruno"):
        sf.write(str(voices / f"{name}.wav"), np.zeros(2400, dtype=np.float32), 24000)

    def run_parts(engine, base, parts, workdir):
        calls.append({"engine": engine, "base": base, "parts": parts, "workdir": workdir})
        for index, part in enumerate(parts):
            Path(part["output"]).parent.mkdir(parents=True, exist_ok=True)
            # cada trecho com um tamanho diferente para conferir a ordem na junção
            sf.write(part["output"], np.full(2400 * (index + 1), 0.1, dtype=np.float32), 24000)

    outputs = tmp_path / "outputs"
    outputs.mkdir(exist_ok=True)
    return {
        "lock": threading.Lock(),
        "tighten": lambda wav, sr: wav,
        "make_cues": lambda text, start, end, maximum: [{"text": text, "start": start, "end": end}],
        "parse_text": lambda text, pause=0.0: [("text", text)],
        "split_sentences": lambda text: [s.strip() for s in text.split(".") if s.strip()],
        "find_mine": lambda name: (voices / f"{name}.wav") if (voices / f"{name}.wav").is_file() else None,
        "saidas": outputs,
        "unload_engine": lambda: calls.append("unload"),
        "external": {"ready": lambda engine: ready, "run_parts": run_parts,
                     "names": {"chatterbox": "Chatterbox Multilingual", "omnivoice": "OmniVoice",
                               "f5tts": "F5-TTS PT-BR", "supertonic3": "Supertonic 3"}},
    }


def test_dialogue_with_optional_engine_sends_each_character_voice_and_joins_in_order(tmp_path):
    calls = []
    ctx = _ctx(tmp_path, calls)
    jid = "dialogo-chatterbox"
    dialogo.JOBS[jid] = {"status": "rodando", "msg": "", "atual": 0, "total": 1, "t": time.time()}
    falas = [{"nome": None, "texto": "Era uma vez. Fim do começo", "par": False},
             {"nome": "Ana", "texto": "Olá", "par": False},
             {"nome": "Bruno", "texto": "Oi", "par": True}]
    personagens = {"ana": {"voz": "mine:Ana", "estilo": ""}, "bruno": {"voz": "mine:Bruno", "estilo": ""}}
    dialogo._trabalho(ctx, jid, falas, {"voz": "chatterbox:padrao", "estilo": ""}, personagens, OPTS, "chatterbox")

    job = dialogo.JOBS.pop(jid)
    assert job["status"] == "pronto", job["msg"]
    assert calls[0] == "unload"  # libera o VoxCPM2 da placa antes do outro motor
    run = calls[1]
    assert run["engine"] == "chatterbox" and len(run["parts"]) == 4  # um arquivo por frase, numa execução só
    assert [p.get("reference_audio", "")[-7:] for p in run["parts"]] == ["", "", "Ana.wav", "uno.wav"]
    assert run["parts"][0]["mode"] == "auto" and run["parts"][2]["mode"] == "clone"
    assert all("texto" not in p for p in run["parts"])
    audio, sr = sf.read(str(ctx["saidas"] / f"{jid}.wav"))
    # 1+2+3+4 trechos de 0,1 s mais 0,5 s entre Narrador e Ana e 0,8 s antes do bloco do Bruno
    assert sr == 24000 and abs(len(audio) / sr - (1.0 + 0.5 + 0.8)) < 0.01
    assert "Ana: Olá" in job["srt"] and "Bruno: Oi" in job["srt"]
    assert [f["nome"] for f in job["falas"]] == [None, "Ana", "Bruno"]
    assert not run["workdir"].exists()  # trechos temporários apagados


def test_optional_engines_check_voices_before_starting(tmp_path, monkeypatch):
    ctx = _ctx(tmp_path, [])
    monkeypatch.setattr(voice_reference, "usable_transcript", lambda ref: "")
    with pytest.raises(ValueError, match="transcrição"):
        dialogo.voz_externa(ctx, "omnivoice", "mine:Ana")
    assert dialogo.voz_externa(ctx, "chatterbox", "mine:Ana")["mode"] == "clone"  # não precisa de transcrição
    monkeypatch.setattr(voice_reference, "usable_transcript", lambda ref: "texto certo")
    assert dialogo.voz_externa(ctx, "f5tts", "mine:Ana")["reference_text"] == "texto certo"
    assert dialogo.voz_externa(ctx, "supertonic3", "supertonic:F2") == {"voice": "F2"}
    for engine, voice in (("supertonic3", "mine:Ana"), ("omnivoice", "preset:narrador"), ("chatterbox", "mine:Ninguem")):
        with pytest.raises(ValueError):
            dialogo.voz_externa(ctx, engine, voice)


def test_dialogue_route_validates_engine(tmp_path):
    app = FastAPI()
    ctx = _ctx(tmp_path, [], ready=False)
    ctx.update(preset_by_id=lambda name: {"id": name})
    app.include_router(dialogo.criar_router(ctx))
    client = TestClient(app)
    body = {"texto": "Ana: Olá", "motor": "chatterbox", "narrador": {"voz": "chatterbox:padrao"}}
    assert client.post("/api/dialogo/gerar", json=body).status_code == 409  # não instalado
    ctx["external"]["ready"] = lambda engine: True
    assert client.post("/api/dialogo/gerar", json={**body, "motor": "xtts"}).status_code == 400
    bad = {**body, "personagens": [{"nome": "Ana", "voz": "preset:narrador"}]}
    assert client.post("/api/dialogo/gerar", json=bad).status_code == 400


def test_dialogue_page_has_engine_selector_limited_to_installed_engines():
    page = (ROOT / "server" / "dialogo_web" / "index.html").read_text(encoding="utf-8")
    assert '<select id="motor">' in page and "motor: motorAtual()" in page
    assert '.filter(function (e) { return e.installed; })' in page
    assert '"chatterbox:padrao"' in page and "m.has_transcript" in page and '"supertonic:" + v' in page
    assert 'if (motorAtual() === "voxcpm2") l.appendChild(st);' in page  # tom só no VoxCPM2


def test_chatterbox_catalog_entry_is_commercial_and_reports_installation():
    item = next(engine for engine in ENGINES if engine["id"] == "chatterbox")
    assert item["commercial_use"] is True and item["code_license"] == item["weights_license"] == "MIT"
    assert item["voice_cloning"] is True and item["model"] == "ResembleAI/chatterbox"
    assert next(e for e in public_catalog() if e["id"] == "chatterbox")["installed"] is False
    assert next(e for e in public_catalog(chatterbox_installed=True) if e["id"] == "chatterbox")["installed"] is True


def test_chatterbox_installer_and_worker_contracts():
    raw = (ROOT / "instalar-chatterbox.bat").read_bytes()
    raw.decode("ascii")
    assert b"\r\n" in raw and b"\n" not in raw.replace(b"\r\n", b"")
    bat = raw.decode("ascii")
    assert 'call "%~dp0config.bat"' in bat and "SOCIAL_SOUND_INSTALL_FROM_UI" in bat
    assert '"torch==2.6.0" "torchaudio==2.6.0" --index-url https://download.pytorch.org/whl/cu124' in bat
    assert '"chatterbox-tts==0.1.7"' in bat and "chatterbox_worker.py\" --download" in bat
    assert ".venvs\\chatterbox" in bat and "goto venv_ok" in bat
    worker = (ROOT / "server" / "tts_engines" / "chatterbox_worker.py").read_text(encoding="utf-8")
    assert "local_files_only=True" in worker  # a geração não depende da internet
    assert "self.cache[key] = self.model.conds" in worker  # cada voz é preparada uma vez só
    assert 'language_id="pt"' in worker


def test_workers_accept_one_voice_per_part():
    engines = ROOT / "server" / "tts_engines"
    for name in ("omnivoice_worker.py", "f5tts_worker.py", "supertonic_worker.py", "chatterbox_worker.py"):
        assert "{**payload, **part}" in (engines / name).read_text(encoding="utf-8"), name


def test_queue_offers_chatterbox_voices_without_transcript():
    queue = (ROOT / "server" / "narracoes" / "app.js").read_text(encoding="utf-8")
    assert 'engine==="chatterbox"||v.has_transcript' in queue
    assert '{id:"chatterbox:auto"' in queue and 'engine!=="chatterbox"&&!$("omnivoiceReferenceText")' in queue
    api = (ROOT / "server" / "narration_api.py").read_text(encoding="utf-8")
    assert '"chatterbox": ["models--ResembleAI--chatterbox"]' in api
    assert 'router.external_engines = {"ready": engine_ready, "run_parts": run_engine_parts' in api


def test_narration_tab_has_engine_selector_and_tts_accepts_engine():
    app_src = (ROOT / "web" / "src" / "App.tsx").read_text(encoding="utf-8")
    assert 'id="narracao-motor"' in app_src and 'form.append("engine", engine);' in app_src
    assert "filter(e => e.installed)" in app_src and '"chatterbox:padrao"' in app_src
    assert 'engine === "omnivoice" || engine === "f5tts") return mineAll.filter(v => v.has_transcript)' in app_src
    built = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "server" / "web" / "assets").glob("*.js"))
    assert "narracao-motor" in built  # a interface compilada está atualizada
    server = (ROOT / "server" / "server.py").read_text(encoding="utf-8")
    assert 'engine: str = Form("voxcpm2")' in server
    assert "return JSONResponse(tts_outro_motor(text, voice, engine, max_chars, para_pause))" in server
    assert "dialogo._trabalho_externo(ctx" in server and "app.include_router(dialogo.criar_router(DIALOGO_CTX))" in server
