"""Transcrição de referência do VoxCPM2: uma transcrição de outro texto embaralha a narração."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
import voice_reference as vr

SPOKEN = ("Olá, tudo bem? Hoje é um ótimo dia para começar algo novo. Acredite no seu potencial, "
          "siga em frente e nunca deixe de sonhar. Cada conquista começa com uma simples decisão.")
OTHER = ("Olá! Meu nome é Pedro, e esta é uma gravação para testar minha voz. Hoje o dia está tranquilo, "
         "mas tudo pode mudar rapidamente.")


def test_similarity_tolerates_whisper_errors_but_not_another_text():
    heard = SPOKEN.replace("Cada conquista", "Cabe a conquista").replace("ótimo", "otimo")
    assert vr.similarity(SPOKEN, heard) > 0.85
    assert vr.similarity(OTHER, heard) < vr.MIN_SIMILARITY
    assert vr.similarity("", heard) == 0.0


def _voice(tmp_path, transcript):
    audio = tmp_path / "Minha voz.wav"
    audio.write_bytes(b"RIFF-fake-audio")
    audio.with_suffix(".txt").write_text(transcript, encoding="utf-8")
    return audio


def test_mismatched_transcript_is_ignored_and_result_is_cached(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(vr, "whisper_available", lambda: True)
    monkeypatch.setattr(vr, "transcribe", lambda path, language=None: calls.append(path) or SPOKEN)
    audio = _voice(tmp_path, OTHER)

    assert vr.usable_transcript(audio) is None
    assert vr.usable_transcript(audio) is None
    assert len(calls) == 1  # a conferência fica guardada
    assert vr.cache_path(audio).is_file()

    audio.with_suffix(".txt").write_text(SPOKEN, encoding="utf-8")  # transcrição corrigida: confere de novo
    assert vr.usable_transcript(audio) == SPOKEN
    assert len(calls) == 2


def test_without_whisper_the_saved_transcript_is_used(tmp_path, monkeypatch):
    monkeypatch.setattr(vr, "whisper_available", lambda: False)
    audio = _voice(tmp_path, OTHER)
    assert vr.usable_transcript(audio) == OTHER
    assert not vr.cache_path(audio).exists()


def test_whisper_failure_does_not_block_narration(tmp_path, monkeypatch):
    monkeypatch.setattr(vr, "whisper_available", lambda: True)

    def boom(path, language=None):
        raise RuntimeError("modelo corrompido")

    monkeypatch.setattr(vr, "transcribe", boom)
    audio = _voice(tmp_path, SPOKEN)
    assert vr.usable_transcript(audio) == SPOKEN


def test_voice_without_transcript(tmp_path):
    audio = tmp_path / "Sem texto.wav"
    audio.write_bytes(b"x")
    assert vr.usable_transcript(audio) is None


def test_voice_studio_transcribe_button_calls_the_server():
    html = (Path(__file__).resolve().parents[1] / "server" / "estudio_voz" / "index.html").read_text(encoding="utf-8")
    assert 'fetch("/voices/transcribe"' in html
    assert "Use a transcrição manual por enquanto" not in html
