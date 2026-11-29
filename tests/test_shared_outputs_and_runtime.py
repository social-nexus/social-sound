"""Motor llama.cpp compartilhado (IA_MODELS/Runtimes) e narrações prontas em IA_MODELS/SHARED."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
import runtime_compartilhado as rc  # noqa: E402
import saidas  # noqa: E402
from narration_queue import NarrationQueue  # noqa: E402


def test_runtime_goes_to_library_only_when_configured(tmp_path, monkeypatch):
    monkeypatch.delenv("SOCIAL_NEXUS_MODELS_DIR", raising=False)
    assert rc.runtime_dir(tmp_path / "local") == tmp_path / "local"
    monkeypatch.setenv("SOCIAL_NEXUS_MODELS_DIR", str(tmp_path / "IA_MODELS"))
    shared = rc.runtime_dir(tmp_path / "local")
    assert shared == tmp_path / "IA_MODELS" / "Runtimes" / "llama.cpp" and rc.is_shared(shared)


def test_in_use_marker_blocks_the_other_app_and_expires_with_the_process(tmp_path):
    rc.mark_in_use(tmp_path, "social-music-beat", "win-cpu-x64", os.getpid())
    assert rc.used_by_other_app(tmp_path, "social-sound", "win-cpu-x64") == "social-music-beat"
    assert rc.used_by_other_app(tmp_path, "social-music-beat", "win-cpu-x64") is None  # a própria app não conta
    assert rc.used_by_other_app(tmp_path, "social-sound", "win-cuda124-x64") is None
    rc.clear_in_use(tmp_path, "social-music-beat")
    assert rc.used_by_other_app(tmp_path, "social-sound", "win-cpu-x64") is None
    # Programa fechado à força: a marca com PID morto é ignorada e apagada.
    rc.mark_in_use(tmp_path, "social-music-beat", "win-cpu-x64", 999999999)
    assert rc.used_by_other_app(tmp_path, "social-sound", "win-cpu-x64") is None
    assert not list(tmp_path.glob(".em-uso-*"))


def test_old_runtime_is_brought_to_library_without_overwriting(tmp_path):
    local, shared = tmp_path / "local", tmp_path / "IA_MODELS" / "Runtimes" / "llama.cpp"
    (local / "win-cpu-x64").mkdir(parents=True)
    (local / "win-cpu-x64" / "llama-server.exe").write_bytes(b"exe")
    (local / "win-vulkan-x64.staging-1234").mkdir()  # instalação interrompida: fica onde está
    (shared / "win-cuda124-x64").mkdir(parents=True)
    (local / "win-cuda124-x64").mkdir()
    (local / "win-cuda124-x64" / "old.exe").write_bytes(b"old")
    assert rc.bring_old_runtime(local, shared) == ["win-cpu-x64"]
    assert (shared / "win-cpu-x64" / "llama-server.exe").read_bytes() == b"exe"
    assert not (local / "win-cpu-x64").exists()
    assert (local / "win-cuda124-x64" / "old.exe").exists()  # a biblioteca já tinha: nada é sobrescrito
    assert not (shared / "win-cuda124-x64" / "old.exe").exists()
    assert (local / "win-vulkan-x64.staging-1234").exists()
    assert not list(shared.glob(".*chegando*"))


def test_identical_old_runtime_already_in_library_is_removed(tmp_path):
    local, shared = tmp_path / "local", tmp_path / "shared"
    for root in (local, shared):
        (root / "win-cpu-x64").mkdir(parents=True)
        (root / "win-cpu-x64" / "llama-server.exe").write_bytes(b"same")
    assert rc.bring_old_runtime(local, shared) == []
    assert not (local / "win-cpu-x64").exists() and (shared / "win-cpu-x64" / "llama-server.exe").exists()


def test_narration_folders_follow_the_library(tmp_path, monkeypatch):
    data, base = tmp_path / "data", tmp_path / "install"
    monkeypatch.delenv("SOCIAL_NEXUS_MODELS_DIR", raising=False)
    assert saidas.fila_dir(data) == data / "narracoes" and saidas.dialogo_dir(base) == base / "saidas"
    assert not saidas.pasta_do_usuario(base / "saidas")
    lib = tmp_path / "IA_MODELS"
    monkeypatch.setenv("SOCIAL_NEXUS_MODELS_DIR", str(lib))
    narr = lib / "SHARED" / "SOCIAL SOUND" / "NARRACOES"
    assert saidas.narracao_dir(data) == narr / "Narracao"
    assert saidas.fila_dir(data) == narr / "Fila"
    assert saidas.dialogo_dir(base) == narr / "Dialogo"
    assert saidas.pasta_do_usuario(narr / "Dialogo")  # nada é apagado automaticamente lá


def test_file_names_are_readable_and_never_overwrite(tmp_path):
    base = saidas.nome_arquivo("narracao", "Narrador Grave — Ação")
    assert base.startswith("narracao-") and base.endswith("-narrador-grave-acao")
    first = saidas.caminho_livre(tmp_path, base, ".wav")
    first.write_bytes(b"1")
    assert saidas.caminho_livre(tmp_path, base, ".wav").name == f"{base}-2.wav"


def test_old_narrations_move_once_and_queue_paths_follow(tmp_path):
    old, new = tmp_path / "C" / "narracoes", tmp_path / "D" / "Fila"
    (old / "job1").mkdir(parents=True)
    (old / "job1" / "parte_001.wav").write_bytes(b"a")
    (old / "job1" / "completo.wav").write_bytes(b"b")
    (new / "job2").mkdir(parents=True)
    (old / "job2").mkdir()  # já existe no destino: fica onde está
    db = NarrationQueue(tmp_path / "queue.sqlite3")
    job = db.enqueue("texto", "preset:x", "voxcpm2", ["texto"], {})
    db.update_part(job["id"], 0, status="completed", audio_path=str(old / "job1" / "parte_001.wav"))
    moved = saidas.mover_conteudo(old, new)
    assert [(a.name, b.name) for a, b in moved] == [("job1", "job1")]
    assert (new / "job1" / "completo.wav").read_bytes() == b"b" and not (old / "job1").exists()
    assert (old / "job2").exists()
    assert db.relocate_folders({str(a): str(b) for a, b in moved}) == 1
    assert db.get(job["id"])["parts"][0]["audio_path"] == str(new / "job1" / "parte_001.wav")
    assert saidas.mover_conteudo(old, new) == []  # segunda vez: nada a fazer


def test_queue_paths_are_fixed_by_job_folder_even_with_another_prefix(tmp_path):
    new = tmp_path / "D" / "Fila"
    (new / "job9").mkdir(parents=True)
    (new / "job9" / "parte_001.wav").write_bytes(b"a")
    db = NarrationQueue(tmp_path / "queue.sqlite3")
    job = db.enqueue("texto", "preset:x", "voxcpm2", ["texto"], {})
    db.update_part(job["id"], 0, status="completed", audio_path=r"X:\outro\lugar\narracoes\job9\parte_001.wav")
    assert db.relocate_folders({str(tmp_path / "C" / "narracoes" / "job9"): str(new / "job9")}) == 1
    assert db.get(job["id"])["parts"][0]["audio_path"] == str(new / "job9" / "parte_001.wav")


def test_shared_runtime_uninstall_refuses_while_other_app_uses_it(tmp_path, monkeypatch):
    import ia_local
    from fastapi import HTTPException
    from starlette.requests import Request

    variant = next(iter(ia_local.RUNTIME_CATALOG))
    (tmp_path / variant).mkdir()
    (tmp_path / variant / "llama-server").write_bytes(b"exe")
    monkeypatch.setattr(ia_local, "RUNTIME_DIR", tmp_path)
    rc.mark_in_use(tmp_path, "social-music-beat", variant, os.getpid())
    request = Request({"type": "http", "method": "DELETE", "headers": [
        (b"host", b"localhost:8000"), (b"origin", b"http://localhost:8000")]})
    with pytest.raises(HTTPException) as caught:
        ia_local.uninstall_runtime(variant, request)
    assert caught.value.status_code == 409 and "Social Music Beat" in caught.value.detail
    assert (tmp_path / variant / "llama-server").exists()
    rc.clear_in_use(tmp_path, "social-music-beat")
    assert ia_local.uninstall_runtime(variant, request)["ok"] is True
    assert not (tmp_path / variant).exists() and not list(tmp_path.glob(variant + ".backup-*"))


def test_server_saves_narrations_and_opens_only_fixed_folders():
    server = (ROOT / "server" / "server.py").read_text(encoding="utf-8")
    assert 'salvar: str = Form("0")' in server and 'if salvar == "1"' in server  # amostras de voz não são gravadas
    assert '@app.post("/api/pastas/abrir")' in server and "_guard_local_request(request)" in server
    assert "PASTAS_ABRIVEIS.update(narracao=NARRACAO_DIR, fila=FILA_DIR, dialogo=SAIDAS)" in server
    assert "output_dir=FILA_DIR" in server and "mover_narracoes_antigas()" in server
    dialogo = (ROOT / "server" / "dialogo.py").read_text(encoding="utf-8")
    assert "if not saidas.pasta_do_usuario(ctx[\"saidas\"]):" in dialogo
    ia = (ROOT / "server" / "ia_local.py").read_text(encoding="utf-8")
    assert 'RUNTIME_DIR = runtime_compartilhado.runtime_dir(ROOT / "runtime")' in ia
    assert "runtime_compartilhado.bring_old_runtime(ROOT / \"runtime\", RUNTIME_DIR)" in ia


def test_interfaces_open_the_folder_instead_of_downloading():
    app = (ROOT / "web" / "src" / "App.tsx").read_text(encoding="utf-8")
    assert "apiRequest(text, selectedVoice.id, buildStyle(), true)" in app
    assert 'apiRequest("Olá! Esta é uma demonstração de como a minha voz soa.", voiceId, "")' in app  # amostra não salva
    assert 'openFolder("narracao")' in app and 'filename.slice(0, -4) + ".srt"' not in app  # o lote não baixa mais
    fila = (ROOT / "server" / "narracoes" / "app.js").read_text(encoding="utf-8")
    assert 'data-action="open-folder"' in fila and 'download="social-sound-narracao.wav"' not in fila
    dlg = (ROOT / "server" / "dialogo_web" / "index.html").read_text(encoding="utf-8")
    assert 'id="abrirPasta"' in dlg and "baixarSrt" not in dlg
    built = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "server" / "web" / "assets").glob("*.js"))
    assert "/api/pastas/abrir" in built


def test_storage_manager_and_spec_cover_runtime_and_shared():
    manager = (ROOT / "helper" / "storage_manager.ps1").read_text(encoding="ascii")
    assert '$StorageManagerVersion = "2.2.0"' in manager
    assert 'Sub = "Runtimes\\llama.cpp"' in manager and manager.count('"SocialSound\\runtime"') == 1
    assert '"Runtimes", "SHARED"' in manager
    spec = (ROOT / "docs" / "ARMAZENAMENTO.md").read_text(encoding="utf-8")
    assert "SOCIAL SOUND\\NARRACOES" in spec and "SOCIAL MUSIC BEAT\\MUSICAS" in spec and "Runtimes\\llama.cpp" in spec
