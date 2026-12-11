"""Onde o Social Sound grava as narrações prontas (em vez da pasta Downloads do navegador).

Com a biblioteca Social Nexus configurada (docs/ARMAZENAMENTO.md):
    <biblioteca>/SHARED/SOCIAL SOUND/NARRACOES/
        Narracao/   áudios e legendas da aba Narração
        Fila/       uma pasta por narração da Fila de Narrações
        Dialogo/    áudios e legendas da aba Diálogo
        Limpos/     narrações limpas no Estúdio de Voz
Sem biblioteca, cada aba continua usando a pasta de sempre.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

SUBPASTA = Path("SHARED") / "SOCIAL SOUND" / "NARRACOES"
TIPOS = ("narracao", "fila", "dialogo")


def pasta_compartilhada() -> Path | None:
    raiz = os.environ.get("SOCIAL_NEXUS_MODELS_DIR")
    return (Path(raiz).expanduser() / SUBPASTA) if raiz else None


def narracao_dir(data_root: Path) -> Path:
    shared = pasta_compartilhada()
    return shared / "Narracao" if shared else Path(data_root) / "narracao"


def fila_dir(data_root: Path) -> Path:
    shared = pasta_compartilhada()
    return shared / "Fila" if shared else Path(data_root) / "narracoes"


def dialogo_dir(base: Path) -> Path:
    shared = pasta_compartilhada()
    return shared / "Dialogo" if shared else Path(base) / "saidas"


def limpos_dir(data_root: Path) -> Path:
    """Narrações limpas no Estúdio de Voz."""
    shared = pasta_compartilhada()
    return shared / "Limpos" if shared else Path(data_root) / "limpos"


def pasta_do_usuario(path: Path) -> bool:
    """True quando a pasta é da pessoa (SHARED): nada ali é apagado automaticamente."""
    shared = pasta_compartilhada()
    if not shared:
        return False
    try:
        Path(path).resolve().relative_to(shared.resolve())
        return True
    except (OSError, ValueError):
        return False


def nome_arquivo(prefixo: str, rotulo: str = "") -> str:
    """Ex.: narracao-2026-11-29_17-05-12-narrador-grave (sem extensão)."""
    texto = unicodedata.normalize("NFKD", rotulo or "").encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^A-Za-z0-9]+", "-", texto).strip("-").lower()[:40]
    carimbo = time.strftime("%Y-%m-%d_%H-%M-%S")
    return f"{prefixo}-{carimbo}" + (f"-{texto}" if texto else "")


def caminho_livre(pasta: Path, base: str, extensao: str) -> Path:
    """Não sobrescreve: acrescenta -2, -3... se já existir um arquivo com esse nome."""
    pasta.mkdir(parents=True, exist_ok=True)
    candidato = pasta / f"{base}{extensao}"
    n = 2
    while candidato.exists():
        candidato = pasta / f"{base}-{n}{extensao}"
        n += 1
    return candidato


def abrir_pasta(path: Path) -> None:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.startfile(str(path))  # noqa: S606 - pasta fixa do próprio programa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def mover_conteudo(origem: Path, destino: Path) -> list[tuple[Path, Path]]:
    """Move o que estiver em `origem` para `destino`, item por item, sem sobrescrever nada.

    Usado uma vez, quando a biblioteca é configurada, para levar as narrações antigas para SHARED.
    Itens que já existem no destino ficam na origem. Links simbólicos são ignorados.
    Devolve os pares (antigo, novo) efetivamente movidos.
    """
    origem, destino = Path(origem), Path(destino)
    movidos: list[tuple[Path, Path]] = []
    try:
        if not origem.is_dir() or origem.is_symlink() or origem.resolve() == destino.resolve():
            return movidos
        itens = sorted(origem.iterdir())
    except OSError:
        return movidos
    destino.mkdir(parents=True, exist_ok=True)
    for item in itens:
        alvo = destino / item.name
        if item.is_symlink() or alvo.exists() or item.name.startswith("."):
            continue
        try:
            _mover_item(item, alvo)
            movidos.append((item, alvo))
        except OSError:
            continue  # o que não puder ser movido agora continua onde está, intacto
    return movidos


def _mover_item(item: Path, alvo: Path) -> None:
    try:
        os.replace(item, alvo)  # mesmo disco: troca instantânea
        return
    except OSError:
        pass
    # Outro disco: copia para um nome temporário e só então publica e apaga a origem.
    temp = alvo.with_name(f".movendo-{alvo.name}")
    if temp.exists():
        shutil.rmtree(temp, ignore_errors=True) if temp.is_dir() else temp.unlink(missing_ok=True)
    try:
        if item.is_dir():
            shutil.copytree(item, temp)
        else:
            shutil.copy2(item, temp)
        os.replace(temp, alvo)
    except OSError:
        shutil.rmtree(temp, ignore_errors=True) if temp.is_dir() else temp.unlink(missing_ok=True)
        raise
    if item.is_dir():
        shutil.rmtree(item, ignore_errors=True)
    else:
        item.unlink(missing_ok=True)
