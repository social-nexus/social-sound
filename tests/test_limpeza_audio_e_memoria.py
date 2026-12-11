"""Limpeza de narração pronta (Estúdio de Voz) e limpeza da memória da placa entre narrações."""
import io
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
import limpeza_audio  # noqa: E402
import memoria_gpu  # noqa: E402
import narration_api  # noqa: E402
import saidas  # noqa: E402

SR = 24000


def _fala(segundos=6, seed=0):
    """Sinal parecido com fala: harmônicos com sílabas e pausas."""
    t = np.arange(SR * segundos) / SR
    voz = sum(np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 9))
    envelope = np.clip(np.sin(2 * np.pi * 2.2 * t), 0, 1) ** 2 * np.clip(np.sin(2 * np.pi * 0.35 * t) + 0.6, 0, 1)
    return (0.15 * voz * envelope).astype(np.float32)


def _erro_db(ref, x):
    ganho = np.dot(ref, x) / np.dot(ref, ref)
    return 10 * np.log10(np.sum((x - ganho * ref) ** 2) / np.sum((ganho * ref) ** 2))


@pytest.mark.parametrize("forca", ["leve", "media", "forte"])
def test_noise_goes_down_and_voice_is_kept(forca):
    ref = limpeza_audio.cortar_graves(_fala(), SR)
    ruidoso = ref + np.random.default_rng(1).normal(0, 0.004, len(ref)).astype(np.float32)
    limpo, info = limpeza_audio.limpar(ruidoso, SR, forca, volume=False)
    assert info["aplicado"] and len(limpo) == len(ref)  # mesma duração: a legenda continua valendo
    assert _erro_db(ref, limpo) < _erro_db(ref, ruidoso) - 4
    assert _erro_db(ref, limpo) < -22  # a voz em si quase não muda


def test_already_clean_audio_is_left_almost_untouched():
    ref = limpeza_audio.cortar_graves(_fala(), SR)
    limpo, info = limpeza_audio.limpar(ref, SR, "forte", volume=False)
    assert _erro_db(ref, limpo) < -30 and info["estalos"] == 0


def test_isolated_clicks_are_fixed_but_plosive_bursts_are_not():
    x = _fala()
    estalado = x.copy()
    estalado[[30000, 61000, 90000]] += 0.6
    corrigido, n = limpeza_audio.remover_estalos(estalado, SR)
    assert n == 3 and np.abs(corrigido - x).max() < 0.2
    # explosão de "p/t/k": silêncio e, de repente, ruído forte que continua por 30 ms
    plosiva = np.zeros(SR, dtype=np.float32)
    plosiva[12000:12720] = np.random.default_rng(2).normal(0, 0.2, 720)
    assert limpeza_audio.remover_estalos(plosiva, SR)[1] == 0


def test_volume_is_evened_without_clipping():
    for escala in (0.05, 1.0, 4.0):
        limpo, _ = limpeza_audio.limpar(np.clip(_fala() * escala, -1, 1), SR, "leve", volume=True)
        assert np.abs(limpo).max() <= 1.0
    with pytest.raises(ValueError):
        limpeza_audio.limpar(np.zeros(SR), SR)


def test_cleaning_route_saves_a_new_file_at_the_original_rate(tmp_path):
    app = FastAPI()
    app.include_router(limpeza_audio.criar_router(tmp_path / "Limpos", saidas.nome_arquivo, saidas.caminho_livre))
    client = TestClient(app)
    buf = io.BytesIO()
    sf.write(buf, _fala(), SR, format="WAV")
    ok = client.post("/api/limpar-audio", files={"file": ("../Minha Narração.wav", buf.getvalue())}, data={"forca": "leve"})
    assert ok.status_code == 200, ok.text
    arquivos = list((tmp_path / "Limpos").glob("*.wav"))
    assert len(arquivos) == 1 and arquivos[0].name == ok.json()["arquivo"]
    assert sf.info(str(arquivos[0])).samplerate == SR
    assert client.post("/api/limpar-audio", files={"file": ("x.wav", b"nao e audio")}).status_code == 400
    assert client.post("/api/limpar-audio", files={"file": ("x.wav", buf.getvalue())}, data={"forca": "x"}).status_code == 400


def _memoria(lock, calls):
    app = FastAPI()
    app.include_router(memoria_gpu.criar_router(inference_lock=lock, descarregar=lambda: calls.append(1),
                                                carregado=lambda: True, guardar=lambda request: None))
    return TestClient(app)


def test_memory_is_never_cleaned_while_a_narration_is_running(monkeypatch):
    monkeypatch.setattr(memoria_gpu, "ler_placa", lambda validade=0: {"usada_mb": 900, "total_mb": 6144})
    lock, calls = threading.Lock(), []
    client = _memoria(lock, calls)
    with lock:
        assert client.post("/api/memoria/limpar").status_code == 409
    assert calls == []
    assert client.post("/api/memoria/limpar").status_code == 200
    assert calls == [1] and not lock.locked()
    assert client.get("/api/memoria").json() == {"placa": {"usada_mb": 900, "total_mb": 6144}, "modelo_carregado": True, "gerando": False}


def test_queue_clears_memory_between_narrations_only_when_enabled(tmp_path):
    unloads = []
    model = SimpleNamespace(tts_model=SimpleNamespace(sample_rate=16000))
    app = FastAPI()
    app.include_router(narration_api.create_narration_router(
        lock=threading.Lock(), run=lambda fn: fn(model),
        synth=lambda *a, **k: np.full(1600, 0.1, dtype=np.float32),
        ensure_preset=lambda m, p: tmp_path / "p.wav", preset_by_id=lambda pid: {"id": pid, "label": "N"},
        find_mine=lambda n: None, parse_text=lambda t, pause=0.8: [("text", t)], split_sentences=lambda t: [t],
        tighten=lambda w, sr: w, data_dir=tmp_path / "d", output_dir=tmp_path / "a", unload_engine=lambda: unloads.append(1)))
    client = TestClient(app)

    def narrate():
        job = client.post("/api/narration/jobs", json={"text": "Teste.", "voice": "preset:x"}).json()["id"]
        for _ in range(100):
            if client.get(f"/api/narration/jobs/{job}").json()["status"] in {"completed", "failed"}:
                break
            time.sleep(0.05)
        time.sleep(0.3)

    assert client.get("/api/narration/queue/status").json()["clean_memory"] is True  # ligado por padrão
    narrate()
    assert unloads == [1]
    assert client.post("/api/narration/queue/clean-memory", json={"enabled": False}).json() == {"clean_memory": False}
    narrate()
    assert unloads == [1]
