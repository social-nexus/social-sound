"""Social Sound - uso da memória da placa de vídeo e limpeza sob demanda."""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time

from fastapi import APIRouter, HTTPException, Request

_cache = {"quando": 0.0, "dados": None}
_trava = threading.Lock()


def ler_placa(validade: float = 8.0) -> dict | None:
    """Memória da placa NVIDIA em MB, somando todos os programas. None sem placa NVIDIA.

    Usa o nvidia-smi: o PyTorch só enxerga o próprio processo e abriria a placa só para responder.
    """
    with _trava:
        if time.monotonic() - _cache["quando"] < validade:
            return _cache["dados"]
        dados = None
        programa = shutil.which("nvidia-smi")
        if programa:
            try:
                saida = subprocess.run(
                    [programa, "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5,
                    creationflags=0x08000000 if os.name == "nt" else 0).stdout
                usada, total = (int(v) for v in saida.strip().splitlines()[0].split(","))
                dados = {"usada_mb": usada, "total_mb": total}
            except (OSError, ValueError, IndexError, subprocess.SubprocessError):
                dados = None
        _cache.update(quando=time.monotonic(), dados=dados)
        return dados


def criar_router(*, inference_lock, descarregar, carregado, guardar):
    router = APIRouter(prefix="/api/memoria")

    def situacao(validade=8.0):
        return {"placa": ler_placa(validade), "modelo_carregado": bool(carregado()),
                "gerando": inference_lock.locked()}

    @router.get("")
    def ver():
        return situacao()

    @router.post("/limpar")
    def limpar(request: Request):
        guardar(request)
        if not inference_lock.acquire(blocking=False):
            raise HTTPException(409, "Há uma narração sendo gerada. Limpe a memória quando ela terminar.")
        try:
            antes = ler_placa(0)
            descarregar()
        finally:
            inference_lock.release()
        return {**situacao(0), "antes": antes}

    return router
