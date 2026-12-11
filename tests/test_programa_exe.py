"""Social Sound em janela própria (desktop/): contratos que não dependem de compilar."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "desktop" / "src" / "main.rs").read_text(encoding="utf-8")


def test_hidden_server_script_is_windows_friendly_and_matches_parar_bat():
    raw = (ROOT / "helper" / "servidor_oculto.bat").read_bytes()
    text = raw.decode("ascii")
    assert b"\n" not in raw.replace(b"\r\n", b"")
    assert 'call "%~dp0..\\config.bat"' in text
    assert "SOCIAL_NEXUS_MODELS_DIR" in text and "exit /b 3" in text  # SSD desconectado: avisa em vez de baixar no C:
    assert '"%CD%\\server.py"' in text  # parar.bat reconhece o servidor por este caminho
    assert not any(line.strip().startswith("(") or line.strip().endswith("(") for line in text.splitlines())


def test_closing_the_program_stops_everything_it_started():
    assert "JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE" in MAIN
    assert MAIN.index("amarrar_processos();") < MAIN.index("tauri::Builder")
    assert '\\"gerando\\":true' in MAIN and "prevent_close" in MAIN
    assert '"gerando": inference_lock.locked()' in (ROOT / "server" / "memoria_gpu.py").read_text(encoding="utf-8")


def test_window_only_shows_the_local_program():
    assert "NewWindowResponse::Deny" in MAIN and "on_navigation" in MAIN
    config = json.loads((ROOT / "desktop" / "tauri.conf.json").read_text(encoding="utf-8"))
    assert config["app"]["withGlobalTauri"] is False
    assert not (ROOT / "desktop" / "capabilities").exists()  # a página não recebe acesso ao computador


def test_binary_is_not_versioned():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "desktop/target/" in ignore and "/Social Sound.exe" in ignore
