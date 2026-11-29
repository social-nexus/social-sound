"""Motor llama.cpp compartilhado entre Social Sound e Social Music Beat.

ARQUIVO COMPARTILHADO: deve ser IDÊNTICO em social-sound (server/) e social-music-beat (helper/).
Especificação: docs/ARMAZENAMENTO.md.

Com a biblioteca Social Nexus configurada, o motor fica em <biblioteca>/Runtimes/llama.cpp/<variante>
e é baixado uma vez para as duas ferramentas. Cada ferramenta marca quando está usando uma variante
(arquivo .em-uso-<app>-<variante>.json com o PID), para que a outra não a desinstale nem a substitua
enquanto o motor está aberto.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

SUBPASTA = Path("Runtimes") / "llama.cpp"


def runtime_dir(local_default: Path) -> Path:
    """Pasta do motor: na biblioteca compartilhada quando configurada; senão, a pasta local de sempre."""
    raiz = os.environ.get("SOCIAL_NEXUS_MODELS_DIR")
    if raiz:
        return Path(raiz).expanduser() / SUBPASTA
    return Path(local_default)


def is_shared(path: Path) -> bool:
    raiz = os.environ.get("SOCIAL_NEXUS_MODELS_DIR")
    if not raiz:
        return False
    try:
        return Path(path).resolve() == (Path(raiz).expanduser() / SUBPASTA).resolve()
    except OSError:
        return False


def bring_old_runtime(local_dir: Path, shared_dir: Path) -> list[str]:
    """Traz para a biblioteca as variantes do motor que ainda estão na pasta local antiga (C:).

    Só copia variantes que a biblioteca ainda não tem. Copia para um nome temporário, publica com
    uma troca e só então apaga a origem; se a outra ferramenta publicar a mesma variante ao mesmo
    tempo, esta cópia é descartada e a origem fica intacta. Devolve as variantes trazidas.
    """
    import shutil
    import uuid

    local_dir, shared_dir = Path(local_dir), Path(shared_dir)
    trazidas: list[str] = []
    try:
        if not local_dir.is_dir() or local_dir.is_symlink() or local_dir.resolve() == shared_dir.resolve():
            return trazidas
        variantes = [item for item in local_dir.iterdir()
                     if item.is_dir() and not item.is_symlink() and not item.name.startswith(".")
                     and ".staging-" not in item.name and ".backup-" not in item.name]
    except OSError:
        return trazidas
    for origem in variantes:
        destino = shared_dir / origem.name
        if destino.exists():
            # A outra ferramenta já trouxe esta variante: a cópia antiga, se for igual, é só duplicata.
            if _same_tree(origem, destino):
                shutil.rmtree(origem, ignore_errors=True)
            continue
        temp = shared_dir / f".{origem.name}.chegando-{uuid.uuid4().hex[:8]}"
        try:
            shared_dir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(origem, temp, symlinks=False)
            os.replace(temp, destino)
        except OSError:
            shutil.rmtree(temp, ignore_errors=True)
            continue
        shutil.rmtree(origem, ignore_errors=True)
        trazidas.append(origem.name)
    return trazidas


def _same_tree(a: Path, b: Path) -> bool:
    """Mesmos arquivos (caminho relativo) com os mesmos tamanhos; links fazem a comparação falhar."""
    def listing(root: Path):
        items = {}
        for item in root.rglob("*"):
            if item.is_symlink():
                return None
            if item.is_file():
                items[item.relative_to(root).as_posix().lower()] = item.stat().st_size
        return items
    try:
        left, right = listing(a), listing(b)
    except OSError:
        return False
    return left is not None and bool(left) and left == right


def _marker(root: Path, app: str, variant: str) -> Path:
    return Path(root) / f".em-uso-{app}-{variant}.json"


def mark_in_use(root: Path, app: str, variant: str, pid: int) -> None:
    try:
        marker = _marker(root, app, variant)
        temp = marker.with_name(marker.name + ".tmp")
        temp.write_text(json.dumps({"app": app, "variant": variant, "pid": int(pid)}), encoding="utf-8")
        os.replace(temp, marker)
    except OSError:
        pass  # a marca é uma proteção extra; o motor funciona sem ela


def clear_in_use(root: Path, app: str, variant: str | None = None) -> None:
    pattern = f".em-uso-{app}-{variant}.json" if variant else f".em-uso-{app}-*.json"
    try:
        for marker in Path(root).glob(pattern):
            if not marker.is_symlink():
                marker.unlink(missing_ok=True)
    except OSError:
        pass


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def used_by_other_app(root: Path, app: str, variant: str) -> str | None:
    """Nome da outra ferramenta que está com a variante aberta agora, ou None.

    Marcas de processos que já terminaram (programa fechado à força) são apagadas.
    """
    try:
        markers = list(Path(root).glob(f".em-uso-*-{variant}.json"))
    except OSError:
        return None
    for marker in markers:
        if marker.is_symlink():
            continue
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        other = str(data.get("app", ""))
        if not other or other == app or data.get("variant") != variant:
            continue
        if _pid_alive(int(data.get("pid", 0) or 0)):
            return other
        try:
            marker.unlink(missing_ok=True)
        except OSError:
            pass
    return None
