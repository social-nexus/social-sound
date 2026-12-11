"""Social Sound - limpeza de uma narração pronta (chiado, zumbido, estalos e volume).

Só numpy: nenhum modelo para baixar e o áudio continua na taxa de amostragem original. Os redutores
de ruído por IA mais comuns (como o ZipEnhancer do VoxCPM) devolvem 16 kHz e abafariam a narração.

O ruído é medido nas pausas do próprio áudio e subtraído de cada frequência (filtro de Wiener com
decisão dirigida, que evita o som "aquático"). Sem pausas com ruído audível, essa etapa é pulada:
melhor não mexer do que estragar a voz. Palavras comidas ou mal pronunciadas não têm conserto aqui.
"""
from __future__ import annotations

import io
import threading
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

# força -> (quanto o ruído pode ser abaixado em dB, peso dado ao ruído medido)
FORCAS = {"leve": (8.0, 1.0), "media": (14.0, 1.4), "forte": (24.0, 2.0)}
MAX_BYTES = 300 * 1024 * 1024
MAX_SEGUNDOS = 30 * 60
_LOTE = 256  # quadros processados por vez: mantém a memória baixa em áudios longos


def _db(x: float) -> float:
    return 10.0 * float(np.log10(max(x, 1e-12)))


def _quadros(x, n, salto):
    total = 1 + (len(x) - n) // salto
    for ini in range(0, total, _LOTE):
        idx = np.arange(ini, min(ini + _LOTE, total))[:, None] * salto + np.arange(n)[None, :]
        yield ini, x[idx]


def remover_estalos(x: np.ndarray, sr: int) -> tuple[np.ndarray, int]:
    """Refaz por interpolação os estalos: picos de até 0,5 ms, muito acima do som antes E depois.

    O estouro natural de "p", "t" e "k" também é brusco, mas continua em som forte: comparar com o
    maior salto dos dois lados (e não com a média) é o que impede a limpeza de comer consoantes.
    """
    if len(x) < sr // 10:
        return x, 0
    d2 = np.abs(np.diff(x, n=2, prepend=x[0], append=x[-1]))
    suspeitos = np.flatnonzero(d2 > 0.06)
    if not len(suspeitos):
        return x, 0
    grupos = np.split(suspeitos, np.flatnonzero(np.diff(suspeitos) > 4) + 1)
    saida, feitos = x.copy(), 0
    limite, lado, folga = max(4, int(sr * 0.0005)), int(sr * 0.006), 4
    for g in grupos:
        if g[-1] - g[0] > limite:
            continue
        vizinhos = np.concatenate([d2[max(0, g[0] - lado):max(0, g[0] - folga)], d2[g[-1] + folga:g[-1] + lado]])
        if not len(vizinhos) or d2[g].max() < 6 * vizinhos.max():
            continue
        i, f = max(0, g[0] - 2), min(len(x) - 1, g[-1] + 2)
        saida[i:f + 1] = np.linspace(x[i], x[f], f - i + 1)
        feitos += 1
    return saida, feitos


def reduzir_ruido(x: np.ndarray, sr: int, forca: str = "media") -> tuple[np.ndarray, dict]:
    reducao_db, peso = FORCAS[forca]
    n = 2 ** int(np.ceil(np.log2(sr * 0.032)))
    salto = n // 4
    if len(x) < sr:
        return x, {"ruido_db": None, "aplicado": False, "motivo": "curto"}
    janela = np.sqrt(np.hanning(n + 1)[:-1]).astype(np.float32)
    y = np.pad(x.astype(np.float32), (n, n + salto))
    total = 1 + (len(y) - n) // salto

    energia = np.empty(total)
    for ini, q in _quadros(y, n, salto):
        energia[ini:ini + len(q)] = np.mean(q.astype(np.float64) ** 2, axis=1)
    com_som = energia > 1e-9  # ignora o silêncio digital das pausas inseridas pelo programa
    if com_som.sum() < 20:
        return x, {"ruido_db": None, "aplicado": False, "motivo": "silencio"}
    fala = float(np.percentile(energia[com_som], 95))
    candidatos = np.flatnonzero(com_som)
    qtd = max(12, int(len(candidatos) * 0.10))
    calmos = np.sort(candidatos[np.argsort(energia[candidatos])[:qtd]])
    ruido_db = _db(float(np.mean(energia[calmos]))) - _db(fala)
    info = {"ruido_db": round(ruido_db, 1), "aplicado": False}
    # Pausas quase tão altas quanto a fala não são ruído; abaixo de -70 dB ninguém ouve.
    if ruido_db > -14:
        return x, {**info, "motivo": "sem_pausas"}
    if _db(float(np.mean(energia[calmos]))) < -80 or ruido_db < -70:
        return x, {**info, "motivo": "ja_limpo"}

    freqs = np.fft.rfftfreq(n, 1 / sr)
    ruido = np.zeros(len(freqs))
    for ini in range(0, len(calmos), _LOTE):
        idx = calmos[ini:ini + _LOTE][:, None] * salto + np.arange(n)[None, :]
        ruido += np.sum(np.abs(np.fft.rfft(y[idx] * janela, axis=1)) ** 2, axis=0)
    ruido = np.convolve(np.pad(ruido / len(calmos), 1, mode="edge"), [0.25, 0.5, 0.25], "valid") * peso + 1e-12

    minimo = 10 ** (-reducao_db / 20)
    anterior = None
    saida, soma = np.zeros(len(y)), np.zeros(len(y))
    for ini, q in _quadros(y, n, salto):
        esp = np.fft.rfft(q * janela, axis=1)
        pot = np.abs(esp) ** 2 / ruido
        ganhos = np.empty_like(pot)
        for k in range(len(pot)):
            inst = np.maximum(pot[k] - 1.0, 0.0)
            # decisão dirigida; na subida da fala o valor do momento manda, para não comer o começo
            xi = inst if anterior is None else np.maximum(0.96 * anterior + 0.04 * inst, np.where(inst > 12, 0.8 * inst, 0.0))
            g = np.maximum(xi / (1.0 + xi), minimo)
            g = np.convolve(np.pad(g, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
            anterior = (g ** 2) * pot[k]
            ganhos[k] = g
        tempo = np.fft.irfft(esp * ganhos, n, axis=1) * janela
        for k in range(len(tempo)):
            p = (ini + k) * salto
            saida[p:p + n] += tempo[k]
            soma[p:p + n] += janela ** 2
    limpo = (saida / np.maximum(soma, 1e-3))[n:n + len(x)]
    return limpo.astype(np.float32), {**info, "aplicado": True}


def cortar_graves(x: np.ndarray, sr: int, corte: float = 70.0) -> np.ndarray:
    """Tira ronco e zumbido abaixo da voz (filtro passa-alta de fase zero, por blocos)."""
    meia = int(sr * 0.04)
    t = np.arange(-meia, meia + 1)
    passa_baixa = np.sinc(2 * corte / sr * t) * np.blackman(len(t))
    nucleo = -passa_baixa / passa_baixa.sum()
    nucleo[meia] += 1.0
    bloco = 2 ** 17
    tam = 2 ** int(np.ceil(np.log2(bloco + len(nucleo))))
    resposta = np.fft.rfft(nucleo, tam)
    saida = np.zeros(len(x) + len(nucleo) - 1)
    for ini in range(0, len(x), bloco):
        parte = x[ini:ini + bloco]
        y = np.fft.irfft(np.fft.rfft(parte, tam) * resposta, tam)[: len(parte) + len(nucleo) - 1]
        saida[ini:ini + len(y)] += y
    return saida[meia:meia + len(x)].astype(np.float32)


def ajustar_volume(x: np.ndarray, sr: int, alvo_db: float = -19.0) -> tuple[np.ndarray, float]:
    """Leva a fala a um volume parelho entre narrações, sem passar de -1 dB de pico."""
    n = max(1, int(sr * 0.1))
    blocos = x[: len(x) // n * n].reshape(-1, n)
    if not len(blocos):
        return x, 0.0
    energia = np.mean(blocos.astype(np.float64) ** 2, axis=1)
    fala = energia[energia > max(1e-7, float(energia.max()) * 0.01)]
    if not len(fala):
        return x, 0.0
    ganho = float(np.clip(alvo_db - _db(float(np.mean(fala))), -12, 12))
    pico = float(np.abs(x).max()) or 1.0
    ganho = min(ganho, -1.0 - 20 * float(np.log10(pico)))
    return (x * 10 ** (ganho / 20)).astype(np.float32), round(ganho, 1)


def limpar(audio: np.ndarray, sr: int, forca: str = "media", volume: bool = True) -> tuple[np.ndarray, dict]:
    if forca not in FORCAS:
        raise ValueError("Força da limpeza inválida.")
    x = np.asarray(audio, dtype=np.float32)
    if x.ndim > 1:
        x = x.mean(axis=1)
    x = np.nan_to_num(x)
    if not len(x) or float(np.abs(x).max()) < 1e-5:
        raise ValueError("O áudio está vazio ou em silêncio.")
    x, estalos = remover_estalos(x, sr)
    x = cortar_graves(x, sr)
    x, info = reduzir_ruido(x, sr, forca)
    ganho = 0.0
    if volume:
        x, ganho = ajustar_volume(x, sr)
    pico = float(np.abs(x).max())
    if pico > 0.99:
        x = x * (0.99 / pico)
    return x.astype(np.float32), {**info, "estalos": estalos, "ganho_db": ganho, "duracao": round(len(x) / sr, 1)}


def criar_router(pasta: Path, nome_arquivo, caminho_livre):
    """POST /api/limpar-audio: recebe uma narração e devolve a versão limpa (a original não muda)."""
    router = APIRouter()
    trava = threading.Lock()
    pasta = Path(pasta)

    @router.post("/api/limpar-audio")
    def rota_limpar(file: UploadFile = File(...), forca: str = Form("media"), volume: bool = Form(True)):
        if forca not in FORCAS:
            raise HTTPException(400, "Escolha a força da limpeza: leve, média ou forte.")
        bruto = file.file.read(MAX_BYTES + 1)
        if len(bruto) > MAX_BYTES:
            raise HTTPException(413, "O áudio deve ter no máximo 300 MB.")
        try:
            cab = sf.info(io.BytesIO(bruto))
        except Exception:
            raise HTTPException(400, "Não consegui ler este áudio. Use WAV, MP3, FLAC ou OGG.")
        if cab.duration > MAX_SEGUNDOS:
            raise HTTPException(413, "O áudio deve ter no máximo 30 minutos.")
        with trava:  # uma limpeza por vez: não disputa o processador com a geração de voz
            audio, sr = sf.read(io.BytesIO(bruto), dtype="float32", always_2d=False)
            try:
                limpo, info = limpar(audio, int(sr), forca, volume)
            except ValueError as exc:
                raise HTTPException(400, str(exc))
            nome = Path((file.filename or "narracao").replace("\\", "/")).stem[:60]
            destino = caminho_livre(pasta, nome_arquivo("limpo", nome), ".wav")
            sf.write(str(destino), limpo, sr, subtype="PCM_16")
        return {**info, "arquivo": destino.name, "audio_url": f"/saidas/limpos/{destino.name}", "pasta": str(pasta)}

    return router
