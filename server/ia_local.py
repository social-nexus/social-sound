"""IA local: runtime llama.cpp, modelos GGUF e compositor de letras.

Os downloads são limitados a artefatos fixados no catálogo e verificados por SHA-256.
O servidor do llama.cpp escuta somente em 127.0.0.1.
"""
from __future__ import annotations

import atexit
import hashlib
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import tarfile
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath
from urllib.request import Request as URLRequest, urlopen

import httpx
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from ai_providers import generate_with_provider
import runtime_compartilhado
from security_config import LOCAL_HOSTS, LOCAL_ORIGINS

router = APIRouter(prefix="/api/ai", tags=["ia-local"])
LOCK = threading.RLock()
RUNTIME_LIFECYCLE_LOCK = threading.RLock()
ACTIVE_GENERATIONS = 0
JOBS: dict[str, dict] = {}
MODEL_DOWNLOAD_LOCKS: dict[str, threading.Lock] = {}
RUNTIME_INSTALL_LOCKS: dict[str, threading.Lock] = {}
PROCESS: subprocess.Popen | None = None
ACTIVE_MODEL: str | None = None
ACTIVE_VARIANT: str | None = None
PORT = 8010
APP_ID = "social-sound"
APP_NAMES = {"social-sound": "Social Sound", "social-music-beat": "Social Music Beat"}

def data_root() -> Path:
    override = os.environ.get("SOCIAL_SOUND_DATA")
    if override:
        return Path(override).expanduser().resolve()
    system = platform.system()
    if system == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        return base / "SocialSound"
    if system == "Darwin":
        return Path.home() / "Library/Application Support/SocialSound"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "social-sound"

ROOT = data_root()
# Motor llama.cpp: na biblioteca Social Nexus (Runtimes/llama.cpp), compartilhado com o
# Social Music Beat; sem biblioteca, continua na pasta de dados desta instalação.
RUNTIME_DIR = runtime_compartilhado.runtime_dir(ROOT / "runtime")
if runtime_compartilhado.is_shared(RUNTIME_DIR):
    # Atualização sem rodar o instalador: traz o motor que estava no C: para a biblioteca.
    runtime_compartilhado.bring_old_runtime(ROOT / "runtime", RUNTIME_DIR)

def models_dir() -> Path:
    """GGUFs usam a subpasta LLM da biblioteca Social Nexus quando configurada."""
    shared_root = os.environ.get("SOCIAL_NEXUS_MODELS_DIR")
    if shared_root:
        return (Path(shared_root).expanduser() / "LLM")
    return Path(os.environ.get("SOCIAL_SOUND_MODELS_DIR", str(ROOT / "models"))).expanduser()

# Os logs continuam locais a esta instalacao.
MODELS_DIR = models_dir()
LOG_DIR = ROOT / "logs"
for directory in (RUNTIME_DIR, MODELS_DIR, LOG_DIR):
    directory.mkdir(parents=True, exist_ok=True)

RUNTIME_CATALOG = {
    "win-cpu-x64": {
        "label": "Windows x64 — CPU",
        "system": "Windows", "machine": "AMD64", "backend": "cpu",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-win-cpu-x64.zip",
        "sha256": "837c1655e87df3b66989f4be33a792a1399c785bf259038dc75c900096683e69",
        "size": 25097509, "archive": "zip", "binary": "llama-server.exe"
    },
    "win-cuda124-x64": {
        "label": "Windows x64 — NVIDIA CUDA 12.4",
        "system": "Windows", "machine": "AMD64", "backend": "cuda",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-win-cuda-12.4-x64.zip",
        "sha256": "e9c0abf442e8339c06728366c1ad2c711332f9939c0c00603fb75d85fd44c914",
        "size": 318976332, "archive": "zip", "binary": "llama-server.exe",
        "extras": [{"url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/cudart-llama-bin-win-cuda-12.4-x64.zip",
                    "sha256": "8c79a9b226de4b3cacfd1f83d24f962d0773be79e1f7b75c6af4ded7e32ae1d6",
                    "size": 391443627, "archive": "zip"}]
    },
    "win-vulkan-x64": {
        "label": "Windows x64 — Vulkan",
        "system": "Windows", "machine": "AMD64", "backend": "vulkan",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-win-vulkan-x64.zip",
        "sha256": "e8d18c6e4210cca87e7307c2ea78363ac8d158e4e1397358ec96ab70b53a0d5e",
        "size": 38090643, "archive": "zip", "binary": "llama-server.exe"
    },
    "linux-cpu-x64": {
        "label": "Linux x64 — CPU (Ubuntu)",
        "system": "Linux", "machine": "x86_64", "backend": "cpu",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-ubuntu-x64.tar.gz",
        "sha256": "0bc1f091e8916102b6d8f2cf944233a620e90a0f856c72d0ce41150c65c2e72e",
        "size": 23311084, "archive": "tar.gz", "binary": "llama-server"
    },
    "linux-cuda128-x64": {
        "label": "Linux x64 — NVIDIA CUDA 12.8",
        "system": "Linux", "machine": "x86_64", "backend": "cuda",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-ubuntu-cuda-12.8-x64.tar.gz",
        "sha256": "50c937bec5bbd9f74c99138034f7403283ee21f1943f2429d7b1e4c079eafc11",
        "size": 199223370, "archive": "tar.gz", "binary": "llama-server",
        "extras": [{"url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/cudart-llama-b12359-bin-ubuntu-cuda-12.8-x64.tar.gz",
                    "sha256": "75a12d227f44a391608992329241765343bd143ee9445b90dc62e154ee726e5d",
                    "size": 594371571, "archive": "tar.gz"}]
    },
    "linux-vulkan-x64": {
        "label": "Linux x64 — Vulkan",
        "system": "Linux", "machine": "x86_64", "backend": "vulkan",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-ubuntu-vulkan-x64.tar.gz",
        "sha256": "19b60f00395a3f4954e46a5037695bc1d843404fc9d3124f82a612ecd8fbe9f0",
        "size": 36153377, "archive": "tar.gz", "binary": "llama-server"
    },
    "mac-arm64": {
        "label": "macOS Apple Silicon — Metal",
        "system": "Darwin", "machine": "arm64", "backend": "metal",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-macos-arm64.tar.gz",
        "sha256": "82b00abc740160e1b9980e6cc79c117345fa34af058c80e6c0a69aa8ddccde75",
        "size": 16907811, "archive": "tar.gz", "binary": "llama-server"
    },
    "mac-x64": {
        "label": "macOS Intel — CPU",
        "system": "Darwin", "machine": "x86_64", "backend": "cpu",
        "url": "https://github.com/ggml-org/llama.cpp/releases/download/b12359/llama-b12359-bin-macos-x64.tar.gz",
        "sha256": "25320d529077ef5a3d16e7b5da26438f221d88c8c0930a32b0c79457f5eede56",
        "size": 12661621, "archive": "tar.gz", "binary": "llama-server"
    }
}

MODEL_CATALOG = {
    "qwen3-4b-q4km": {
        "download_estimate": "2,50 GB (GGUF Q4_K_M)",
        "disk_estimate": "4 GB livres recomendados",
        "name": "Qwen3 4B Instruct — Q4_K_M",
        "family": "Qwen3", "repo": "Qwen/Qwen3-4B-GGUF",
        "filename": "Qwen3-4B-Q4_K_M.gguf",
        "license": "Apache-2.0",
        "license_url": "https://www.apache.org/licenses/LICENSE-2.0",
        "model_url": "https://huggingface.co/Qwen/Qwen3-4B-GGUF",
        "approx_size_gb": 2.5, "requires_license_acceptance": False,
        "description": "Modelo multilíngue de 4B parâmetros, quantização Q4_K_M. Download direto do repositório oficial Qwen."
    },
    "qwen3-8b-q4km": {
        "download_estimate": "5,03 GB (GGUF Q4_K_M)",
        "disk_estimate": "8 GB livres recomendados",
        "name": "Qwen3 8B Instruct — Q4_K_M",
        "family": "Qwen3", "repo": "Qwen/Qwen3-8B-GGUF",
        "filename": "Qwen3-8B-Q4_K_M.gguf",
        "license": "Apache-2.0",
        "license_url": "https://www.apache.org/licenses/LICENSE-2.0",
        "model_url": "https://huggingface.co/Qwen/Qwen3-8B-GGUF",
        "approx_size_gb": 5.03, "requires_license_acceptance": False,
        "description": "Bem melhor que o 4B para roteiros em português. Roda na CPU com 16 GB de RAM; mais rápido com GPU de 8 GB."
    },
    "qwen3-14b-q4km": {
        "download_estimate": "9,0 GB (GGUF Q4_K_M)",
        "disk_estimate": "13 GB livres recomendados",
        "name": "Qwen3 14B Instruct — Q4_K_M",
        "family": "Qwen3", "repo": "Qwen/Qwen3-14B-GGUF",
        "filename": "Qwen3-14B-Q4_K_M.gguf",
        "license": "Apache-2.0",
        "license_url": "https://www.apache.org/licenses/LICENSE-2.0",
        "model_url": "https://huggingface.co/Qwen/Qwen3-14B-GGUF",
        "approx_size_gb": 9.0, "requires_license_acceptance": False,
        "description": "Textos mais elaborados. Pede 16 GB de RAM (32 GB recomendado) ou GPU de 12 GB; na CPU é lento."
    },
    "qwen3-30b-a3b-q4km": {
        "download_estimate": "18,56 GB (GGUF Q4_K_M)",
        "disk_estimate": "24 GB livres recomendados",
        "name": "Qwen3 30B-A3B (MoE) — Q4_K_M",
        "family": "Qwen3", "repo": "Qwen/Qwen3-30B-A3B-GGUF",
        "filename": "Qwen3-30B-A3B-Q4_K_M.gguf",
        "license": "Apache-2.0",
        "license_url": "https://www.apache.org/licenses/LICENSE-2.0",
        "model_url": "https://huggingface.co/Qwen/Qwen3-30B-A3B-GGUF",
        "approx_size_gb": 18.56, "requires_license_acceptance": False,
        "description": "Qualidade de modelo grande com velocidade de modelo pequeno (só 3B ativos por palavra). Pede 32 GB de RAM."
    },
    "gpt-oss-20b-mxfp4": {
        "download_estimate": "12,11 GB (GGUF MXFP4)",
        "disk_estimate": "16 GB livres recomendados",
        "name": "gpt-oss 20B (OpenAI, pesos abertos) — MXFP4",
        "family": "gpt-oss", "repo": "ggml-org/gpt-oss-20b-GGUF",
        "filename": "gpt-oss-20b-MXFP4.gguf",
        "license": "Apache-2.0",
        "license_url": "https://www.apache.org/licenses/LICENSE-2.0",
        "model_url": "https://huggingface.co/ggml-org/gpt-oss-20b-GGUF",
        "approx_size_gb": 12.11, "requires_license_acceptance": False,
        "description": "Modelo aberto da OpenAI, bom em seguir instruções. Pede 16 GB de RAM livres ou GPU de 16 GB."
    },
    "granite33-8b-q4km": {
        "download_estimate": "4,94 GB (GGUF Q4_K_M)",
        "disk_estimate": "8 GB livres recomendados",
        "name": "IBM Granite 3.3 8B Instruct — Q4_K_M",
        "family": "Granite 3.3", "repo": "ibm-granite/granite-3.3-8b-instruct-GGUF",
        "filename": "granite-3.3-8b-instruct-Q4_K_M.gguf",
        "license": "Apache-2.0",
        "license_url": "https://www.apache.org/licenses/LICENSE-2.0",
        "model_url": "https://huggingface.co/ibm-granite/granite-3.3-8b-instruct-GGUF",
        "approx_size_gb": 4.94, "requires_license_acceptance": False,
        "description": "Alternativa da IBM do mesmo porte do Qwen3 8B. Roda na CPU com 16 GB de RAM."
    },
    "gemma3-4b-it-q4km": {
        "download_estimate": "2,49 GB (GGUF Q4_K_M)",
        "disk_estimate": "4 GB livres recomendados",
        "name": "Gemma 3 4B Instruct — Q4_K_M",
        "family": "Gemma 3", "repo": "ggml-org/gemma-3-4b-it-GGUF",
        "filename": "gemma-3-4b-it-Q4_K_M.gguf",
        "license": "Gemma Terms of Use",
        "license_url": "https://ai.google.dev/gemma/terms",
        "model_url": "https://huggingface.co/ggml-org/gemma-3-4b-it-GGUF",
        "approx_size_gb": 2.49, "requires_license_acceptance": True,
        "description": "Gemma 3 4B Instruct em GGUF Q4_K_M. Requer leitura e aceite dos Gemma Terms of Use antes do download."
    }
}

def _guard_local_request(request):
    host = (request.headers.get("host") or "").lower()
    if host not in LOCAL_HOSTS:
        raise HTTPException(403, "Acesso permitido somente pela interface local.")
    origin = request.headers.get("origin")
    if origin is not None and origin not in LOCAL_ORIGINS:
        raise HTTPException(403, "Origem não permitida para a API local.")
    if request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"} and origin not in LOCAL_ORIGINS:
        raise HTTPException(403, "A origem da requisição local não pôde ser confirmada.")
    fetch_site = (request.headers.get("sec-fetch-site") or "").lower()
    if fetch_site and fetch_site not in {"same-origin", "none"}:
        raise HTTPException(403, "Requisição de outra origem não permitida.")

def _job(kind: str) -> str:
    jid = uuid.uuid4().hex[:12]
    now = time.time()
    with LOCK:
        for old_id, old in list(JOBS.items()):
            if old.get("status") in ("done", "error") and now - old.get("created_at", now) > 3600:
                JOBS.pop(old_id, None)
        finished = sorted(
            ((old.get("created_at", now), old_id) for old_id, old in JOBS.items()
             if old.get("status") in ("done", "error")),
            key=lambda item: item[0],
        )
        for _, old_id in finished[:-100]:
            JOBS.pop(old_id, None)
        JOBS[jid] = {"id": jid, "kind": kind, "status": "queued", "progress": 0,
                     "message": "Na fila", "created_at": now}
    return jid

def _update_job(jid: str, **values):
    with LOCK:
        if jid in JOBS:
            JOBS[jid].update(values)

def _start_background_job(jid: str, target, args: tuple):
    """Start worker and mark the job failed if the thread cannot be created."""
    try:
        thread = threading.Thread(target=target, args=args, daemon=True)
        thread.start()
    except Exception as exc:
        _update_job(jid, status="error", message=f"Não foi possível iniciar a tarefa: {str(exc)[:250]}")
        raise HTTPException(500, "Não foi possível iniciar a tarefa em segundo plano.") from exc


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def _download(url: str, dest: Path, expected_size: int | None, jid: str):
    if not isinstance(expected_size, int) or expected_size <= 0:
        raise ValueError("O download não possui tamanho esperado válido.")
    req = URLRequest(url, headers={"User-Agent": "SocialSound/1.0"})
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.unlink(missing_ok=True)
    total = 0
    try:
        with urlopen(req, timeout=45) as response, tmp.open("wb") as out:
            header_length = response.headers.get("Content-Length")
            if header_length:
                try:
                    advertised = int(header_length)
                except ValueError:
                    raise ValueError("O servidor informou Content-Length inválido.")
                if advertised != expected_size:
                    raise ValueError(f"Tamanho informado pelo servidor divergente: {advertised} bytes (esperado {expected_size}).")
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > expected_size:
                    raise ValueError(f"Download excedeu o tamanho esperado de {expected_size} bytes; interrompido.")
                out.write(chunk)
                pct = int(total * 100 / expected_size)
                _update_job(jid, status="downloading", progress=min(pct, 99),
                            message=f"Baixando: {pct}% ({total / (1024**2):.0f} MB)")
        if total != expected_size:
            raise ValueError(f"Tamanho inesperado: {total} bytes (esperado {expected_size}).")
        tmp.replace(dest)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise

def _safe_member_path(root: Path, member_name: str) -> Path:
    pure = PurePosixPath(member_name.replace("\\", "/"))
    if pure.is_absolute() or any(part in ("..", "") for part in pure.parts):
        raise ValueError("Arquivo inseguro no pacote do runtime.")
    target = (root / Path(*pure.parts)).resolve()
    if root.resolve() not in target.parents and target != root.resolve():
        raise ValueError("Caminho fora da pasta de instalação.")
    return target

def _extract_archive(archive: Path, dest: Path, kind: str):
    dest.mkdir(parents=True, exist_ok=True)
    if kind == "zip":
        with zipfile.ZipFile(archive) as zf:
            members = zf.infolist()
            if len(members) > 20000 or sum(x.file_size for x in members) > 2 * 1024**3:
                raise ValueError("O pacote compactado excede os limites de extração.")
            for item in members:
                target = _safe_member_path(dest, item.filename)
                if item.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(item) as src, target.open("wb") as out:
                    shutil.copyfileobj(src, out)
    else:
        with tarfile.open(archive, "r:gz") as tf:
            members = tf.getmembers()
            if len(members) > 20000 or sum(x.size for x in members if x.isfile()) > 2 * 1024**3:
                raise ValueError("O pacote compactado excede os limites de extração.")
            for item in members:
                target = _safe_member_path(dest, item.name)
                if item.isdev() or item.islnk():
                    continue
                if item.issym():
                    link = PurePosixPath(item.linkname.replace("\\", "/"))
                    if link.is_absolute():
                        raise ValueError("Link simbólico inseguro no pacote.")
                    resolved_link = (target.parent / Path(*link.parts)).resolve()
                    if dest.resolve() not in resolved_link.parents and resolved_link != dest.resolve():
                        raise ValueError("Link simbólico fora da pasta de instalação.")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.symlink_to(item.linkname)
                elif item.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif item.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    src = tf.extractfile(item)
                    if src:
                        with src, target.open("wb") as out:
                            shutil.copyfileobj(src, out)

def _runtime_binary(variant: str) -> Path | None:
    meta = RUNTIME_CATALOG.get(variant)
    if not meta:
        return None
    root = RUNTIME_DIR / variant
    candidates = list(root.rglob(meta["binary"])) if root.exists() else []
    return candidates[0] if candidates else None

def _install_runtime_worker(jid: str, variant: str):
    with LOCK:
        install_lock = RUNTIME_INSTALL_LOCKS.setdefault(variant, threading.Lock())
    with install_lock:
        meta = RUNTIME_CATALOG[variant]
        staging = None
        try:
            if _runtime_binary(variant):
                _update_job(jid, status="done", progress=100, message="Runtime já instalado.")
                return
            if ACTIVE_VARIANT == variant and PROCESS and PROCESS.poll() is None:
                raise RuntimeError("Desligue o runtime ativo antes de reinstalá-lo.")
            _update_job(jid, status="downloading", progress=0, message="Baixando runtime oficial llama.cpp…")
            with tempfile.TemporaryDirectory(prefix="smb-llama-") as td:
                temp = Path(td)
                extracted = temp / "extracted"
                extracted.mkdir()
                packages = [meta, *meta.get("extras", [])]
                for index, package in enumerate(packages, start=1):
                    archive = temp / (f"runtime-{index}.zip" if package["archive"] == "zip" else f"runtime-{index}.tar.gz")
                    _update_job(jid, status="downloading", message=f"Baixando pacote {index} de {len(packages)} do runtime…")
                    _download(package["url"], archive, package["size"], jid)
                    _update_job(jid, status="verifying", progress=99, message=f"Verificando SHA-256 do pacote {index}…")
                    actual = _sha256(archive)
                    if actual.lower() != package["sha256"].lower():
                        raise ValueError(f"A verificação SHA-256 do pacote {index} falhou. O pacote foi descartado.")
                    _extract_archive(archive, extracted, package["archive"])
                binary = next(iter(extracted.rglob(meta["binary"])), None)
                if binary is None:
                    raise ValueError("O pacote não contém llama-server.")
                staging = RUNTIME_DIR / (variant + ".staging-" + uuid.uuid4().hex[:8])
                backup = RUNTIME_DIR / (variant + ".backup-" + uuid.uuid4().hex[:8])
                shutil.copytree(extracted, staging)
                installed = staging / binary.relative_to(extracted)
                if os.name != "nt":
                    installed.chmod(installed.stat().st_mode | 0o111)
                final = RUNTIME_DIR / variant
                moved_old = False
                # Serialize the final publication with runtime activation/stop.
                # A runtime may become active while downloads are in progress.
                with RUNTIME_LIFECYCLE_LOCK:
                    if ACTIVE_VARIANT == variant and PROCESS and PROCESS.poll() is None:
                        raise RuntimeError("O runtime foi ativado durante a instalação. Desligue-o antes de substituir os arquivos.")
                    other = runtime_compartilhado.used_by_other_app(RUNTIME_DIR, APP_ID, variant)
                    if other:
                        raise RuntimeError(f"Este motor está aberto no {APP_NAMES.get(other, other)}. Desligue a IA local lá antes de reinstalar.")
                    try:
                        if final.exists():
                            final.replace(backup)
                            moved_old = True
                        staging.replace(final)
                    except Exception:
                        if moved_old and backup.exists() and not final.exists():
                            backup.replace(final)
                        raise
                    finally:
                        shutil.rmtree(staging, ignore_errors=True)
                    if backup.exists():
                        shutil.rmtree(backup, ignore_errors=True)
            _update_job(jid, status="done", progress=100, message="Runtime instalado e verificado.")
        except Exception as exc:
            if staging is not None:
                shutil.rmtree(staging, ignore_errors=True)
            _update_job(jid, status="error", message=str(exc)[:350])

def _model_file(model_id: str) -> Path:
    if model_id not in MODEL_CATALOG:
        raise ValueError("Modelo não encontrado no catálogo.")
    return MODELS_DIR / model_id / MODEL_CATALOG[model_id]["filename"]

def _normalize_sha256(value: str) -> str:
    digest = str(value or "").lower().removeprefix("sha256:")
    if len(digest) != 64 or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("O Hugging Face não forneceu um SHA-256 válido para este modelo.")
    return digest


def _hf_file_digest(repo: str, filename: str) -> tuple[str, int]:
    url = f"https://huggingface.co/api/models/{repo}/tree/main?recursive=false"
    req = URLRequest(url, headers={"User-Agent": "SocialSound/1.0"})
    with urlopen(req, timeout=30) as response:
        files = json.loads(response.read().decode("utf-8"))
    item = next((x for x in files if x.get("path") == filename), None)
    if not item:
        raise ValueError("O arquivo do modelo não foi encontrado no repositório oficial.")
    lfs = item.get("lfs") or {}
    digest = _normalize_sha256(lfs.get("oid") or item.get("oid"))
    size = item.get("size") or lfs.get("size")
    if not isinstance(size, int) or size <= 0:
        raise ValueError("O repositório não forneceu um tamanho verificável para este modelo.")
    return digest, size

def _download_model_worker(jid: str, model_id: str):
    with LOCK:
        model_lock = MODEL_DOWNLOAD_LOCKS.setdefault(model_id, threading.Lock())
    with model_lock:
        staged = None
        metadata_temp = None
        try:
            meta = MODEL_CATALOG[model_id]
            _update_job(jid, status="verifying", message="Consultando hash e tamanho no Hugging Face…")
            digest, size = _hf_file_digest(meta["repo"], meta["filename"])
            target_dir = MODELS_DIR / model_id
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / meta["filename"]
            metadata_path = target_dir / "model.json"
            if target.is_file() and target.stat().st_size == size and _sha256(target).lower() == digest.lower():
                metadata_temp = target_dir / (".model.json." + uuid.uuid4().hex + ".tmp")
                metadata_temp.write_text(json.dumps({
                    "model_id": model_id, "repo": meta["repo"], "filename": meta["filename"],
                    "sha256": digest, "license": meta["license"], "installed_at": int(time.time())
                }, indent=2), encoding="utf-8")
                metadata_temp.replace(metadata_path)
                metadata_temp = None
                _update_job(jid, status="done", progress=100, message="Modelo já instalado e verificado.")
                return
            # Remove an invalid prior artifact so it cannot be shown as installed after a failed repair.
            if target.exists():
                target.unlink(missing_ok=True)
                metadata_path.unlink(missing_ok=True)
            # Download to a staging file; publish only after validation passes.
            staged = target_dir / (".model-download-" + uuid.uuid4().hex + ".gguf")
            url = f"https://huggingface.co/{meta['repo']}/resolve/main/{meta['filename']}"
            _download(url, staged, size, jid)
            _update_job(jid, status="verifying", progress=99, message="Validando SHA-256 do modelo…")
            if _sha256(staged).lower() != digest.lower():
                raise ValueError("Hash SHA-256 do modelo não confere; arquivo temporário removido.")
            metadata_temp = target_dir / (".model.json." + uuid.uuid4().hex + ".tmp")
            metadata_temp.write_text(json.dumps({
                "model_id": model_id, "repo": meta["repo"], "filename": meta["filename"],
                "sha256": digest, "license": meta["license"], "installed_at": int(time.time())
            }, indent=2), encoding="utf-8")
            # Atomic publish: replace the old model only after the staged download is complete.
            staged.replace(target)
            staged = None
            metadata_temp.replace(metadata_path)
            metadata_temp = None
            _update_job(jid, status="done", progress=100, message="Modelo baixado e verificado.")
        except Exception as exc:
            _update_job(jid, status="error", message=str(exc)[:350])
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)
            if metadata_temp is not None:
                metadata_temp.unlink(missing_ok=True)


def _installed_models():
    found = []
    for model_id, meta in MODEL_CATALOG.items():
        p = _model_file(model_id)
        if p.is_file():
            found.append({"id": model_id, "name": meta["name"], "path": str(p),
                          "size_bytes": p.stat().st_size, "license": meta["license"]})
    for p in MODELS_DIR.glob("imported-*/**/*.gguf"):
        found.append({"id": p.parent.name, "name": p.name, "path": str(p),
                      "size_bytes": p.stat().st_size, "license": "Licença definida pelo usuário"})
    return found

def _stop_runtime():
    with RUNTIME_LIFECYCLE_LOCK:
        global PROCESS, ACTIVE_MODEL, ACTIVE_VARIANT
        with LOCK:
            proc = PROCESS
            PROCESS = None
            ACTIVE_MODEL = None
            ACTIVE_VARIANT = None
        runtime_compartilhado.clear_in_use(RUNTIME_DIR, APP_ID)
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                # The process may have exited between poll() and terminate().
                pass
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=5)
                except (subprocess.TimeoutExpired, OSError):
                    # Shutdown is best-effort; state is already cleared above.
                    pass
        return True
    

# 4096 cortava roteiros longos: o pedido (até 5000 tokens de resposta) não cabia.
LOCAL_CONTEXT_TOKENS = 8192


def _runtime_args(binary: Path, model_path: Path, gpu_layers: int = 0) -> list[str]:
    return [str(binary), "--host", "127.0.0.1", "--port", str(PORT),
            "--model", str(model_path), "--alias", "social-sound-local", "--ctx-size", str(LOCAL_CONTEXT_TOKENS), "--jinja",
            "--n-gpu-layers", str(max(0, min(int(gpu_layers), 200))),
            "--parallel", "1", "--no-webui", "--cors-origins", "localhost"]


def _start_runtime(model_id: str, variant: str, gpu_layers: int = 0):
    with RUNTIME_LIFECYCLE_LOCK:
        global PROCESS, ACTIVE_MODEL, ACTIVE_VARIANT
        if variant not in RUNTIME_CATALOG or _runtime_binary(variant) is None:
            raise ValueError("Instale primeiro o runtime escolhido.")
        if model_id not in {m["id"] for m in _installed_models()}:
            raise ValueError("Baixe ou importe um modelo GGUF antes de ativá-lo.")
        model_path = _model_file(model_id) if model_id in MODEL_CATALOG else next(
            Path(m["path"]) for m in _installed_models() if m["id"] == model_id)
        if not model_path.is_file() or model_path.suffix.lower() != ".gguf":
            raise ValueError("Arquivo GGUF inválido.")
        if ACTIVE_GENERATIONS:
            raise RuntimeError("Aguarde a geração de texto terminar antes de trocar o modelo local.")
        _stop_runtime()
        time.sleep(0.25)
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", PORT)) == 0:
                raise RuntimeError(f"A porta local {PORT} já está sendo usada por outro programa.")
        binary = _runtime_binary(variant)
        log = (LOG_DIR / "llama-server.log").open("ab")
        args = _runtime_args(binary, model_path, gpu_layers)
        try:
            proc = subprocess.Popen(args, cwd=str(binary.parent), stdout=log,
                                    stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        finally:
            log.close()
        with LOCK:
            PROCESS, ACTIVE_MODEL, ACTIVE_VARIANT = proc, model_id, variant
        runtime_compartilhado.mark_in_use(RUNTIME_DIR, APP_ID, variant, proc.pid)
        deadline = time.time() + 180
        while time.time() < deadline:
            if proc.poll() is not None:
                _stop_runtime()
                raise RuntimeError("llama-server encerrou durante a inicialização. Consulte logs/llama-server.log.")
            try:
                r = httpx.get(f"http://127.0.0.1:{PORT}/health", timeout=2)
                if r.status_code == 200:
                    return True
            except httpx.HTTPError:
                pass
            time.sleep(1)
        _stop_runtime()
        raise RuntimeError("O modelo demorou demais para iniciar. Verifique memória RAM/VRAM e o log.")
    

def _models_in_shared_library() -> bool:
    """GGUFs na biblioteca Social Nexus podem estar em uso pelo Social Music Beat."""
    shared_root = os.environ.get("SOCIAL_NEXUS_MODELS_DIR")
    if not shared_root:
        return False
    try:
        root = Path(shared_root).expanduser().resolve()
        models = MODELS_DIR.resolve()
    except OSError:
        return False
    return models == root or root in models.parents


@router.get("/status")
def ai_status(request: Request):
    _guard_local_request(request)
    proc = PROCESS
    running = bool(proc and proc.poll() is None)
    return {"runtime_installed": any(_runtime_binary(k) for k in RUNTIME_CATALOG),
            "runtime_running": running, "active_model": ACTIVE_MODEL,
            "active_variant": ACTIVE_VARIANT, "port": PORT,
            "data_directory": str(ROOT),
            "models_directory": str(MODELS_DIR),
            "shared_library": _models_in_shared_library(),
            "jobs": list(JOBS.values())[-8:]}

@router.get("/catalog")
def ai_catalog(request: Request):
    _guard_local_request(request)
    system, machine = platform.system(), platform.machine().lower()
    runtimes = [{"id": k, "label": v["label"], "backend": v["backend"],
                 "size_bytes": v["size"] + sum(x["size"] for x in v.get("extras", [])), "installed": _runtime_binary(k) is not None,
                 "compatible": v["system"] == system and v["machine"].lower() == machine}
                for k, v in RUNTIME_CATALOG.items()]
    models = [{"id": k, **{x: v[x] for x in ("name", "family", "repo", "filename", "license",
               "license_url", "model_url", "approx_size_gb", "download_estimate", "disk_estimate",
               "description", "requires_license_acceptance")},
               "installed": _model_file(k).is_file()} for k, v in MODEL_CATALOG.items()]
    return {"runtimes": runtimes, "models": models, "installed_models": _installed_models()}

@router.delete("/runtime/{variant}")
def uninstall_runtime(variant: str, request: Request):
    _guard_local_request(request)
    if variant not in RUNTIME_CATALOG:
        raise HTTPException(400, "Runtime inválido.")
    with LOCK:
        install_lock = RUNTIME_INSTALL_LOCKS.setdefault(variant, threading.Lock())
    if not install_lock.acquire(blocking=False):
        raise HTTPException(409, "A instalação ou atualização deste runtime está em andamento. Aguarde antes de desinstalar.")
    try:
        with RUNTIME_LIFECYCLE_LOCK:
            if ACTIVE_VARIANT == variant:
                if ACTIVE_GENERATIONS:
                    raise HTTPException(409, "Este runtime está sendo usado para gerar texto. Aguarde a geração terminar.")
                _stop_runtime()
            other = runtime_compartilhado.used_by_other_app(RUNTIME_DIR, APP_ID, variant)
            if other:
                raise HTTPException(409, f"Este motor é compartilhado e está aberto no {APP_NAMES.get(other, other)}. "
                                         "Desligue a IA local lá antes de desinstalar.")
            root = RUNTIME_DIR.resolve()
            targets = [RUNTIME_DIR / variant]
            targets.extend(RUNTIME_DIR.glob(variant + ".staging-*"))
            targets.extend(RUNTIME_DIR.glob(variant + ".backup-*"))
            # Validate every path before deleting any file to avoid partial removal.
            for target in targets:
                if target.is_symlink():
                    raise HTTPException(400, "Um caminho de runtime é link simbólico e foi preservado por segurança.")
                resolved = target.resolve()
                if resolved == root or root not in resolved.parents:
                    raise HTTPException(400, "O caminho de runtime está fora da pasta permitida.")
            # Renomeia antes de apagar: se algum programa estiver com o motor aberto, o Windows recusa a
            # troca e nada é removido pela metade. O nome segue o padrão .backup-* já limpo acima.
            final_dir = RUNTIME_DIR / variant
            if final_dir.exists():
                removing = RUNTIME_DIR / (variant + ".backup-" + uuid.uuid4().hex[:8])
                try:
                    final_dir.replace(removing)
                except OSError:
                    raise HTTPException(409, "O motor está em uso por outro programa e não pode ser removido agora.")
                targets = [removing if target == final_dir else target for target in targets]
            removed_bytes = 0
            for target in targets:
                if not target.exists():
                    continue
                removed_bytes += sum(
                    item.stat().st_size for item in target.rglob("*")
                    if item.is_file() and not item.is_symlink()
                ) if target.is_dir() else target.stat().st_size
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            return {"ok": True, "removed_bytes": removed_bytes}
    finally:
        install_lock.release()


@router.post("/runtime/install")
def install_runtime(payload: dict, request: Request):
    _guard_local_request(request)
    variant = str(payload.get("variant", ""))
    meta = RUNTIME_CATALOG.get(variant)
    if not meta:
        raise HTTPException(400, "Runtime não permitido.")
    if meta["system"] != platform.system() or meta["machine"].lower() != platform.machine().lower():
        raise HTTPException(400, "Este pacote não corresponde ao sistema e arquitetura detectados.")
    if _runtime_binary(variant):
        return {"installed": True, "message": "Runtime já instalado."}
    jid = _job("runtime")
    _start_background_job(jid, _install_runtime_worker, (jid, variant))
    return {"job_id": jid}

@router.post("/models/download")
def download_model(payload: dict, request: Request):
    _guard_local_request(request)
    model_id = str(payload.get("model_id", ""))
    if model_id not in MODEL_CATALOG:
        raise HTTPException(400, "Modelo não permitido pelo catálogo.")
    if MODEL_CATALOG[model_id].get("requires_license_acceptance") and payload.get("accept_license") is not True:
        raise HTTPException(400, "Leia e aceite os termos de uso do modelo antes de baixar.")
    # Existing files are verified by the worker; corrupted models are repaired.
    jid = _job("model")
    _start_background_job(jid, _download_model_worker, (jid, model_id))
    return {"job_id": jid}

@router.post("/models/import")
async def import_model(request: Request, file: UploadFile = File(...)):
    _guard_local_request(request)
    filename = Path(file.filename or "").name
    if not filename.lower().endswith(".gguf"):
        raise HTTPException(400, "Selecione um arquivo .gguf.")
    model_id = "imported-" + uuid.uuid4().hex[:10]
    folder = MODELS_DIR / model_id
    folder.mkdir(parents=True, exist_ok=False)
    target = folder / filename
    temporary = folder / ("." + filename + "." + uuid.uuid4().hex + ".part")
    total = 0
    try:
        with temporary.open("wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > 30 * 1024**3:
                    raise HTTPException(413, "O modelo excede o limite de 30 GB.")
                out.write(chunk)
        if total < 1024 * 1024:
            raise HTTPException(400, "O arquivo GGUF parece incompleto.")
        with temporary.open("rb") as check:
            if check.read(4) != b"GGUF":
                raise HTTPException(400, "O arquivo selecionado não tem cabeçalho GGUF válido.")
        # Publish the model only after the complete file passed basic validation.
        temporary.replace(target)
        metadata = folder / "model.json"
        metadata_temp = folder / (".model.json." + uuid.uuid4().hex + ".tmp")
        metadata_temp.write_text(json.dumps({"model_id": model_id, "filename": filename,
            "license": "Não verificada — confirme os termos do modelo original"}, indent=2), encoding="utf-8")
        metadata_temp.replace(metadata)
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    finally:
        temporary.unlink(missing_ok=True)
        await file.close()
    return {"id": model_id, "name": filename, "size_bytes": total,
            "warning": "A licença do arquivo importado não foi verificada."}

@router.post("/models/activate")
def activate_model(payload: dict, request: Request):
    _guard_local_request(request)
    model_id = str(payload.get("model_id", ""))
    variant = str(payload.get("variant", ""))
    try:
        gpu_layers = int(payload.get("gpu_layers", 0))
        if gpu_layers < 0 or gpu_layers > 200:
            raise ValueError("Camadas GPU deve ficar entre 0 e 200.")
        _start_runtime(model_id, variant, gpu_layers)
        return {"ok": True, "active_model": model_id, "port": PORT}
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(400, str(exc))

@router.post("/runtime/stop")
def stop_runtime(request: Request):
    _guard_local_request(request)
    with RUNTIME_LIFECYCLE_LOCK:
        if ACTIVE_GENERATIONS:
            raise HTTPException(409, "Aguarde a geração de texto terminar antes de parar o runtime.")
        _stop_runtime()
    return {"ok": True}

@router.get("/jobs/{jid}")
def ai_job(jid: str, request: Request):
    _guard_local_request(request)
    if jid not in JOBS:
        raise HTTPException(404, "Tarefa não encontrada.")
    return JOBS[jid]

@router.delete("/models/{model_id}")
def delete_model(model_id: str, request: Request):
    _guard_local_request(request)
    with RUNTIME_LIFECYCLE_LOCK:
        if model_id in MODEL_CATALOG:
            folder = MODELS_DIR / model_id
        elif re.fullmatch(r"imported-[0-9a-f]{10}", model_id):
            folder = MODELS_DIR / model_id
        else:
            raise HTTPException(400, "Modelo inválido.")
        models_root = MODELS_DIR.resolve()
        if folder.is_symlink():
            raise HTTPException(400, "O caminho do modelo é um link simbólico e não será removido por segurança.")
        resolved_folder = folder.resolve()
        if resolved_folder == models_root or models_root not in resolved_folder.parents:
            raise HTTPException(400, "O caminho do modelo está fora da pasta permitida.")
        if model_id == ACTIVE_MODEL and ACTIVE_GENERATIONS:
            raise HTTPException(409, "Este modelo está gerando um roteiro agora. Aguarde a geração terminar antes de desinstalar.")
        if model_id == ACTIVE_MODEL:
            _stop_runtime()
        removed_bytes = 0
        if model_id in MODEL_CATALOG:
            # Wait for an in-flight download before deleting its directory.
            with LOCK:
                download_lock = MODEL_DOWNLOAD_LOCKS.setdefault(model_id, threading.Lock())
            with download_lock:
                if resolved_folder.exists():
                    removed_bytes = sum(
                        item.stat().st_size for item in resolved_folder.rglob("*")
                        if item.is_file() and not item.is_symlink()
                    )
                    shutil.rmtree(resolved_folder)
        elif resolved_folder.exists():
            removed_bytes = sum(
                item.stat().st_size for item in resolved_folder.rglob("*")
                if item.is_file() and not item.is_symlink()
            )
            shutil.rmtree(resolved_folder)
        return {"ok": True, "removed_bytes": removed_bytes}

def _extract_local_completion_text(data: Any) -> str:
    """Safely extract text from the local OpenAI-compatible completion payload."""
    if not isinstance(data, dict):
        raise ValueError("Resposta do modelo local em formato inesperado.")
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("Resposta do modelo local sem escolhas de texto.")
    message = choices[0].get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str):
        raise ValueError("Resposta do modelo local sem conteúdo textual.")
    # Alguns modelos ainda devolvem o raciocínio entre <think>...</think>: não vai para o roteiro.
    answer = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
    if not answer:
        raise ValueError("O modelo local retornou uma resposta vazia.")
    return answer


@router.post("/generate")
async def generate_text(payload: dict, request: Request):
    _guard_local_request(request)
    provider = str(payload.get("provider", "local")).strip().lower()
    system = str(payload.get("system_prompt", "")).strip()[:12000]
    prompt = str(payload.get("prompt", "")).strip()[:24000]
    if not prompt:
        raise HTTPException(400, "Digite o pedido de geração.")
    if not system:
        system = "Você é um assistente profissional de criação de conteúdo. Siga as instruções do usuário, responda de forma clara e não invente fatos."
    try:
        max_tokens = int(payload.get("max_tokens", 1800))
    except (TypeError, ValueError):
        max_tokens = 1800
    max_tokens = max(256, min(max_tokens, 6000))
    if provider != "local":
        model = str(payload.get("provider_model", "")).strip()
        try:
            answer = await generate_with_provider(provider, model, system, prompt, max_tokens=max_tokens)
            return {"text": answer, "model": f"{provider}/{model}", "provider": provider}
        except (RuntimeError, ValueError) as exc:
            raise HTTPException(502, str(exc)[:350])
    global ACTIVE_GENERATIONS
    with RUNTIME_LIFECYCLE_LOCK:
        if not PROCESS or PROCESS.poll() is not None or not ACTIVE_MODEL:
            raise HTTPException(503, "Ative um modelo local antes de gerar.")
        generation_model = ACTIVE_MODEL
        ACTIVE_GENERATIONS += 1
    body = {"model": "social-sound-local", "messages": [
        {"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "temperature": 0.7, "top_p": 0.8, "max_tokens": max_tokens, "stream": False,
        # Qwen3 "pensa" antes de responder por padrão; isso gasta o contexto e deixa o texto final curto.
        "chat_template_kwargs": {"enable_thinking": False}}
    try:
        async with httpx.AsyncClient(timeout=240) as client:
            response = await client.post(f"http://127.0.0.1:{PORT}/v1/chat/completions", json=body)
            response.raise_for_status()
            data = response.json()
        answer = _extract_local_completion_text(data)
        return {"text": answer, "model": generation_model, "provider": "local"}
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise HTTPException(502, f"Falha ao gerar com o modelo local: {str(exc)[:250]}")
    finally:
        with RUNTIME_LIFECYCLE_LOCK:
            ACTIVE_GENERATIONS = max(0, ACTIVE_GENERATIONS - 1)


atexit.register(_stop_runtime)
