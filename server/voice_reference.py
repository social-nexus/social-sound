"""Confere se a transcrição de uma voz salva corresponde ao áudio de referência.

O VoxCPM2 em "clonagem máxima" trata a transcrição como o texto exato do áudio e continua a
fala a partir dele. Se a transcrição for de outro texto, a narração sai embaralhada, misturando
o roteiro com a transcrição. Por isso:

- o Estúdio de Voz pode transcrever o áudio com o Whisper local;
- ao salvar, uma transcrição que não corresponde ao áudio é recusada;
- na narração, uma transcrição que não corresponde é ignorada e a clonagem usa só o áudio.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import sys
import threading
import unicodedata
from importlib.util import find_spec
from pathlib import Path

# Abaixo disso a transcrição é de outro texto. Erros normais do Whisper ficam bem acima (> 0,75).
MIN_SIMILARITY = 0.6
WHISPER_MODEL = "base"
CACHE_SUFFIX = ".verificacao.json"

_lock = threading.Lock()
_model = None


def whisper_available() -> bool:
    return find_spec("faster_whisper") is not None


def _words(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", text)


def similarity(expected: str, heard: str) -> float:
    a, b = _words(expected), _words(heard)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def transcribe(audio_path: Path | str, language: str | None = None) -> str:
    """Transcreve com o Whisper local (CPU). Levanta RuntimeError se ele não estiver instalado."""
    global _model
    if not whisper_available():
        raise RuntimeError("O Whisper não está instalado. Rode o instalar.bat de novo ou digite a transcrição.")
    from faster_whisper import WhisperModel

    with _lock:
        if _model is None:
            _model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
        segments, _info = _model.transcribe(str(audio_path), language=language or None, beam_size=5,
                                            condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segments).strip()


def check(audio_path: Path | str, transcript: str) -> dict:
    """{'ok': bool, 'similarity': float, 'heard': str}. Sem Whisper, não dá para conferir: ok=True."""
    if not whisper_available():
        return {"ok": True, "similarity": None, "heard": None}
    heard = transcribe(audio_path)
    score = similarity(transcript, heard)
    return {"ok": score >= MIN_SIMILARITY, "similarity": round(score, 3), "heard": heard}


def _fingerprint(audio: Path, transcript: str) -> str:
    h = hashlib.sha256()
    h.update(audio.read_bytes())
    h.update(b"\0")
    h.update(transcript.encode("utf-8"))
    return h.hexdigest()


def cache_path(audio: Path) -> Path:
    return audio.with_name(f".{audio.stem}{CACHE_SUFFIX}")


def usable_transcript(audio: Path) -> str | None:
    """Transcrição salva da voz, ou None se não existir ou não corresponder ao áudio.

    O resultado da conferência fica guardado ao lado da voz e só é refeito se o áudio ou a
    transcrição mudarem.
    """
    txt = audio.with_suffix(".txt")
    if not txt.is_file():
        return None
    transcript = txt.read_text(encoding="utf-8").strip()
    if not transcript:
        return None
    fingerprint = _fingerprint(audio, transcript)
    cache = cache_path(audio)
    result = None
    try:
        saved = json.loads(cache.read_text(encoding="utf-8"))
        if saved.get("fingerprint") == fingerprint:
            result = saved
    except (OSError, ValueError):
        pass
    if result is None:
        try:
            result = check(audio, transcript)
        except Exception as error:  # Whisper com problema não deve impedir a narração.
            print(f"Aviso: não foi possível conferir a transcrição de {audio.name}: {error}", file=sys.stderr)
            return transcript
        if result["similarity"] is None:
            return transcript
        result["fingerprint"] = fingerprint
        try:
            cache.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
    if not result.get("ok"):
        print(f"Aviso: a transcrição de {audio.name} não corresponde ao áudio "
              f"(semelhança {result.get('similarity')}). Clonando só pelo áudio.", file=sys.stderr)
        return None
    return transcript
