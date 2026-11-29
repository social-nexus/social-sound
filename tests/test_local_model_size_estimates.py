from pathlib import Path
import sys

SERVER = Path(__file__).resolve().parents[1] / "server"
sys.path.insert(0, str(SERVER))
import ia_local  # noqa: E402

APP_JS = SERVER / "ai_web" / "app.js"


def test_local_model_catalog_shows_qwen_and_gemma_download_sizes():
    catalog = ia_local.MODEL_CATALOG
    qwen = catalog["qwen3-4b-q4km"]
    gemma = catalog["gemma3-4b-it-q4km"]
    assert qwen["download_estimate"] == "2,50 GB (GGUF Q4_K_M)"
    assert gemma["download_estimate"] == "2,49 GB (GGUF Q4_K_M)"
    assert qwen["disk_estimate"] and gemma["disk_estimate"]


def test_local_ai_ui_renders_download_and_disk_estimates():
    source = APP_JS.read_text(encoding="utf-8")
    assert "Peso estimado do arquivo:" in source
    assert "Espaço livre recomendado:" in source
    assert "m.download_estimate" in source
    assert "m.disk_estimate" in source


def test_optional_offline_models_are_apache_and_not_gated():
    catalog = ia_local.MODEL_CATALOG
    for model_id in ("qwen3-8b-q4km", "qwen3-14b-q4km", "qwen3-30b-a3b-q4km", "gpt-oss-20b-mxfp4", "granite33-8b-q4km"):
        meta = catalog[model_id]
        assert meta["license"] == "Apache-2.0"
        assert meta["requires_license_acceptance"] is False
        assert meta["filename"].endswith(".gguf") and meta["download_estimate"] and meta["disk_estimate"]


def test_local_runtime_has_room_for_long_scripts_and_hides_reasoning():
    assert ia_local.LOCAL_CONTEXT_TOKENS >= 8192
    args = ia_local._runtime_args(Path("llama-server"), Path("m.gguf"))
    assert args[args.index("--ctx-size") + 1] == str(ia_local.LOCAL_CONTEXT_TOKENS)
    data = {"choices": [{"message": {"content": "<think>planejando...</think>\nRoteiro final."}}]}
    assert ia_local._extract_local_completion_text(data) == "Roteiro final."
    assert '"enable_thinking": False' in (SERVER / "ia_local.py").read_text(encoding="utf-8")
