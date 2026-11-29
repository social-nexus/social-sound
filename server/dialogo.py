"""Social Sound - diálogo com várias vozes.

Cada linha "Nome: fala" é narrada com a voz escolhida para aquele personagem; linhas sem nome (ou com um nome que
não foi configurado como personagem) usam a voz do narrador. Tudo é gerado fala por fala e juntado num áudio só.
"""
import os
import re
import shutil
import threading
import time
import uuid
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi import APIRouter, HTTPException

from legenda import montar_srt, sem_acentos

# "Nome: fala". O nome começa com letra, tem até 30 caracteres e precisa de espaço depois dos dois-pontos
# (assim "10:30" e "http://site" não viram personagem).
RE_FALA = re.compile(r"^\s*([^\W\d_][\w .'\-]{0,29}?)\s*:\s+(\S.*)$", re.UNICODE)
JOBS = {}
JOBS_LOCK = threading.Lock()


def _job_update(jid: str, **values):
    with JOBS_LOCK:
        job = JOBS.get(jid)
        if job is not None:
            job.update(values)


def limpar_jobs(max_finished: int = 100, max_age_seconds: int = 86400):
    """Keep active jobs intact, prune finished jobs older than a day and cap history."""
    agora = time.time()
    with JOBS_LOCK:
        finished = [(jid, job) for jid, job in JOBS.items() if job.get("status") != "rodando"]
        for jid, job in finished:
            if agora - float(job.get("t", agora)) > max_age_seconds:
                JOBS.pop(jid, None)
        finished = [(jid, job) for jid, job in JOBS.items() if job.get("status") != "rodando"]
        if len(finished) > max_finished:
            finished.sort(key=lambda pair: float(pair[1].get("t", 0)))
            for jid, _ in finished[:len(finished) - max_finished]:
                JOBS.pop(jid, None)


def chave(nome: str) -> str:
    return re.sub(r"\s+", " ", sem_acentos(nome).strip().lower())


def detectar_personagens(texto: str):
    """Nomes que aparecem antes dos dois-pontos, na ordem em que aparecem, com a quantidade de falas."""
    achados = {}
    for linha in texto.splitlines():
        m = RE_FALA.match(linha)
        if not m or chave(m.group(1)) in ("http", "https"):
            continue
        k = chave(m.group(1))
        achados.setdefault(k, {"nome": m.group(1).strip(), "falas": 0})["falas"] += 1
    return list(achados.values())


def parse_roteiro(texto: str, conhecidos):
    """Lista de falas {nome|None, texto, par}. 'par' = havia linha em branco antes (bloco novo)."""
    falas, vazia = [], False
    for linha in texto.splitlines():
        if not linha.strip():
            vazia = True
            continue
        m = RE_FALA.match(linha)
        if m and chave(m.group(1)) in conhecidos:
            nome, fala = m.group(1).strip(), m.group(2).strip()
        else:
            nome, fala = None, linha.strip()
        falas.append({"nome": nome, "texto": fala, "par": vazia and bool(falas)})
        vazia = False
    return falas


def _referencia(ctx, model, voz, cache):
    if voz in cache:
        return cache[voz]
    tipo, _, nome = voz.partition(":")
    if tipo == "mine":
        ref = ctx["find_mine"](nome)
        if not ref:
            raise ValueError(f"A voz '{nome}' não foi encontrada.")
        # Transcrição que não corresponde ao áudio embaralha a fala no VoxCPM2: é ignorada.
        import voice_reference
        cache[voz] = (ref, voice_reference.usable_transcript(ref))
    elif tipo == "preset":
        cache[voz] = (ctx["ensure_preset"](model, ctx["preset_by_id"](nome)), None)
    else:
        raise ValueError("Voz inválida.")
    return cache[voz]


SUPERTONIC_VOZES = {"M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"}
# Motores que precisam do texto exato da gravação de referência para clonar a voz.
PRECISAM_TRANSCRICAO = {"omnivoice", "f5tts"}


def voz_externa(ctx, motor, voz):
    """Configuração da voz para um motor opcional (vai em cada parte do pedido ao worker)."""
    tipo, _, nome = voz.partition(":")
    if motor == "supertonic3":
        if tipo != "supertonic" or nome not in SUPERTONIC_VOZES:
            raise ValueError("Escolha uma das vozes predefinidas do Supertonic 3.")
        return {"voice": nome}
    if motor == "chatterbox" and voz == "chatterbox:padrao":
        return {"mode": "auto", "reference_audio": ""}
    if tipo != "mine":
        raise ValueError("Este motor usa as vozes salvas no Estúdio de Voz.")
    ref = ctx["find_mine"](nome)
    if not ref:
        raise ValueError(f"A voz '{nome}' não foi encontrada.")
    cfg = {"mode": "clone", "reference_audio": str(ref)}
    if motor in PRECISAM_TRANSCRICAO:
        import voice_reference
        transcricao = voice_reference.usable_transcript(ref)
        if not transcricao:
            raise ValueError(f"A voz '{nome}' não tem uma transcrição que corresponda ao áudio. Abra o Estúdio de Voz, "
                             "use TRANSCREVER AUTOMATICAMENTE e salve a voz de novo.")
        cfg["reference_text"] = transcricao
    return cfg


def _trabalho_externo(ctx, jid, falas, narrador, personagens, opts, motor):
    """Motores opcionais: um trecho por arquivo, todos numa execução só do worker, depois tudo é juntado na ordem."""
    externos = ctx["external"]
    pasta = ctx["saidas"] / f".{jid}_partes"
    try:
        vozes, roteiro, partes = {}, [], []
        for i, f in enumerate(falas):
            cfg = (personagens.get(chave(f["nome"])) if f["nome"] else None) or narrador
            if cfg["voz"] not in vozes:
                vozes[cfg["voz"]] = voz_externa(ctx, motor, cfg["voz"])
            if i > 0:
                gap = max(opts["pausa_falas"], opts["para_pause"] if f["par"] else 0.0)
                if gap > 0:
                    roteiro.append(("pausa", gap))
            roteiro.append(("inicio", i))
            for tipo, v in ctx["parse_text"](f["texto"], 0.0):
                if tipo == "pause":
                    roteiro.append(("pausa", float(v)))
                    continue
                for trecho in ctx["split_sentences"](v) if v else []:
                    roteiro.append(("trecho", len(partes)))
                    partes.append({"output": str(pasta / f"{len(partes):04d}.wav"), "texto": trecho,
                                   "segments": [{"type": "text", "text": trecho}], **vozes[cfg["voz"]]})
            roteiro.append(("fim", i))
        if not partes:
            raise ValueError("Não há texto para narrar.")
        total = len(partes)
        _job_update(jid, total=total, atual=0, msg=f"Carregando {externos['names'][motor]} (na primeira vez demora alguns minutos)...")

        pronto = threading.Event()

        def acompanhar():  # o worker grava um arquivo por trecho: a barra anda conforme eles aparecem
            while not pronto.wait(1.5):
                feitos = sum(1 for p in partes if Path(p["output"]).is_file())
                if feitos:
                    _job_update(jid, atual=feitos, msg=f"Trecho {min(feitos + 1, total)} de {total}")

        threading.Thread(target=acompanhar, daemon=True).start()
        try:
            with ctx["lock"]:
                if ctx.get("unload_engine"):
                    ctx["unload_engine"]()  # libera a placa de vídeo do VoxCPM2 para o outro motor
                pedido = [{k: v for k, v in p.items() if k != "texto"} for p in partes]
                externos["run_parts"](motor, {"language": "pt"}, pedido, pasta)
        finally:
            pronto.set()

        sr, pecas, cues, info, pos, inicio, primeiro, fala = None, [], [], [], 0.0, 0.0, True, None
        audios = []
        for p in partes:
            wav, taxa = sf.read(p["output"], dtype="float32", always_2d=True)
            if sr is None:
                sr = int(taxa)
            elif int(taxa) != sr:
                raise RuntimeError("O motor gerou trechos com taxas de amostragem diferentes.")
            audios.append(ctx["tighten"](wav.mean(axis=1), sr))
        for tipo, v in roteiro:
            if tipo == "pausa":
                silencio = np.zeros(int(sr * v), dtype=np.float32)
                pecas.append(silencio)
                pos += len(silencio) / sr
            elif tipo == "inicio":
                inicio, primeiro, fala = pos, True, falas[v]
            elif tipo == "fim":
                info.append({"nome": falas[v]["nome"], "inicio": round(inicio, 3), "fim": round(pos, 3)})
            else:
                wav, f = audios[v], fala
                dur = len(wav) / sr
                novas = ctx["make_cues"](partes[v]["texto"], pos, pos + dur, opts["max_chars"])
                if primeiro and novas and opts["nome_na_legenda"] and f["nome"]:
                    novas[0]["text"] = f"{f['nome']}: {novas[0]['text']}"
                primeiro = False
                cues += novas
                pecas.append(wav)
                pos += dur
        return sr, np.concatenate(pecas), cues, info
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def _trabalho(ctx, jid, falas, narrador, personagens, opts, motor="voxcpm2"):
    try:
        n = len(falas)
        _job_update(jid, total=n)
        if motor != "voxcpm2":
            sr, saida, cues, info = _trabalho_externo(ctx, jid, falas, narrador, personagens, opts, motor)
            n = len(info)
        else:
            sr, saida, cues, info = _trabalho_voxcpm(ctx, jid, falas, narrador, personagens, opts)
        _gravar(ctx, jid, n, sr, saida, cues, info)
    except HTTPException as e:
        _job_update(jid, status="erro", msg=str(e.detail)[:400])
    except Exception as e:  # noqa: BLE001
        _job_update(jid, status="erro", msg=f"{type(e).__name__}: {e}"[:400])


def _trabalho_voxcpm(ctx, jid, falas, narrador, personagens, opts):
    n = len(falas)

    def work(model):
        sr = model.tts_model.sample_rate
        cache, pecas, cues, info, pos = {}, [], [], [], 0.0
        for i, f in enumerate(falas):
            _job_update(jid, atual=i, msg=f"Fala {i + 1} de {n}: {f['nome'] or 'Narrador'}")
            cfg = personagens.get(chave(f["nome"])) if f["nome"] else None
            cfg = cfg or narrador
            ref, transcript = _referencia(ctx, model, cfg["voz"], cache)
            if i > 0:
                gap = max(opts["pausa_falas"], opts["para_pause"] if f["par"] else 0.0)
                if gap > 0:
                    silencio = np.zeros(int(sr * gap), dtype=np.float32)
                    pecas.append(silencio)
                    pos += len(silencio) / sr
            inicio, primeiro = pos, True
            for tipo, v in ctx["parse_text"](f["texto"], 0.0):
                if tipo == "pause":
                    silencio = np.zeros(int(sr * v), dtype=np.float32)
                    pecas.append(silencio)
                    pos += len(silencio) / sr
                    continue
                for trecho in ctx["split_sentences"](v) if v else []:
                    wav = ctx["tighten"](ctx["synth"](model, trecho, style=cfg["estilo"], ref=ref, transcript=transcript), sr)
                    dur = len(wav) / sr
                    novas = ctx["make_cues"](trecho, pos, pos + dur, opts["max_chars"])
                    if primeiro and novas and opts["nome_na_legenda"] and f["nome"]:
                        novas[0]["text"] = f"{f['nome']}: {novas[0]['text']}"
                    primeiro = False
                    cues += novas
                    pecas.append(wav)
                    pos += dur
            info.append({"nome": f["nome"], "inicio": round(inicio, 3), "fim": round(pos, 3)})
        if not pecas:
            raise ValueError("Não há texto para narrar.")
        return sr, np.concatenate(pecas), cues, info

    _job_update(jid, msg="Carregando o modelo de voz (na primeira vez demora alguns minutos)...")
    with ctx["lock"]:
        return ctx["run"](work)


def _gravar(ctx, jid, n, sr, saida, cues, info):
    duracao = len(saida) / sr
    srt = montar_srt([{"texto": c["text"]} for c in cues], [c["start"] for c in cues], [c["end"] for c in cues], duracao)
    # Nome legível (dialogo-2026-11-29_17-05-12.wav), sem sobrescrever; a legenda vai junto, com o mesmo nome.
    import saidas
    caminho = saidas.caminho_livre(Path(ctx["saidas"]), saidas.nome_arquivo("dialogo"), ".wav")
    temp_audio = caminho.with_name(f".{jid}.{uuid.uuid4().hex}.tmp.wav")
    try:
        sf.write(str(temp_audio), saida, sr, subtype="PCM_16")
        info_wav = sf.info(str(temp_audio))
        if info_wav.frames <= 0 or info_wav.samplerate < 8000 or info_wav.channels not in (1, 2):
            raise RuntimeError("O WAV temporário do diálogo não passou na validação.")
        os.replace(temp_audio, caminho)
    finally:
        temp_audio.unlink(missing_ok=True)
    caminho.with_suffix(".srt").write_text(srt, encoding="utf-8")
    _job_update(jid, status="pronto", atual=n, total=n, msg="Pronto.", audio=f"/saidas/{caminho.name}", srt=srt,
                falas=info, duracao=round(duracao, 1), arquivo=caminho.name, pasta=str(ctx["saidas"]))


def limpar_antigas(pasta, dias=14):
    limite = time.time() - dias * 86400
    for p in pasta.glob("*.wav"):
        try:
            if p.stat().st_mtime < limite:
                p.unlink()
        except OSError:
            pass


def criar_router(ctx):
    """ctx: funções e objetos do servidor de voz (modelo, vozes, pausas, legendas), para não duplicar o modelo."""
    router = APIRouter()
    import saidas
    # Na pasta da pessoa (SHARED) nada é apagado; a limpeza de 14 dias vale só para a pasta temporária antiga.
    if not saidas.pasta_do_usuario(ctx["saidas"]):
        limpar_antigas(ctx["saidas"])

    @router.post("/api/dialogo/detectar")
    def rota_detectar(dados: dict):
        texto = str(dados.get("texto", ""))
        if len(texto) > 200000:
            raise HTTPException(413, "O roteiro excede o limite de 200.000 caracteres.")
        return {"personagens": detectar_personagens(texto)}

    @router.post("/api/dialogo/gerar")
    def rota_gerar(dados: dict):
        texto = str(dados.get("texto", ""))
        narr = dados.get("narrador") or {}
        if not texto.strip():
            raise HTTPException(400, "Escreva o roteiro.")
        if len(texto) > 200000:
            raise HTTPException(413, "O roteiro excede o limite de 200.000 caracteres.")
        if len(texto.splitlines()) > 2000:
            raise HTTPException(413, "O roteiro excede o limite de 2.000 linhas.")
        if not narr.get("voz"):
            raise HTTPException(400, "Escolha a voz do narrador (linhas sem nome).")
        narrador = {"voz": str(narr["voz"]), "estilo": str(narr.get("estilo", "")).strip()}
        personagens = {}
        for p in dados.get("personagens", []):
            if p.get("nome") and p.get("voz"):
                personagens[chave(str(p["nome"]))] = {"voz": str(p["voz"]), "estilo": str(p.get("estilo", "")).strip()}
        if len(personagens) > 100:
            raise HTTPException(413, "O diálogo excede o limite de 100 personagens configurados.")
        motor = str(dados.get("motor") or "voxcpm2")
        externos = ctx.get("external") or {}
        if motor != "voxcpm2":
            if motor not in externos.get("names", {}):
                raise HTTPException(400, "Motor de voz inválido.")
            if not externos["ready"](motor):
                raise HTTPException(409, f"{externos['names'][motor]} não está instalado. Instale-o na aba Motores de Voz.")
        for cfg in [narrador, *personagens.values()]:  # confere as vozes antes de começar
            if motor != "voxcpm2":
                try:
                    voz_externa(ctx, motor, cfg["voz"])
                except ValueError as e:
                    raise HTTPException(400, str(e))
                continue
            tipo, _, nome = cfg["voz"].partition(":")
            if tipo == "mine" and not ctx["find_mine"](nome):
                raise HTTPException(404, f"A voz '{nome}' não foi encontrada.")
            if tipo == "preset":
                ctx["preset_by_id"](nome)
            if tipo not in ("mine", "preset"):
                raise HTTPException(400, "Voz inválida.")
        falas = parse_roteiro(texto, set(personagens))
        if not falas:
            raise HTTPException(400, "Não encontrei nenhuma fala.")
        try:
            pausa_falas = float(dados.get("pausa_falas", 0.5))
            para_pause = float(dados.get("para_pause", 0.8))
            max_chars = int(dados.get("srt_chars", 42))
        except (TypeError, ValueError):
            raise HTTPException(400, "As opções de pausa e legenda precisam ser números válidos.")
        opts = {
            "pausa_falas": max(0.0, min(pausa_falas, 5.0)),
            "para_pause": max(0.0, min(para_pause, 5.0)),
            "max_chars": max(15, min(max_chars, 120)),
            "nome_na_legenda": bool(dados.get("nome_na_legenda", True)),
        }
        limpar_jobs()
        jid = uuid.uuid4().hex[:16]
        with JOBS_LOCK:
            JOBS[jid] = {"status": "rodando", "msg": "Começando...", "atual": 0, "total": len(falas), "t": time.time()}
        threading.Thread(target=_trabalho, args=(ctx, jid, falas, narrador, personagens, opts, motor), daemon=True).start()
        return {"job": jid}

    @router.get("/api/dialogo/job/{jid}")
    def rota_job(jid: str):
        with JOBS_LOCK:
            job = JOBS.get(jid)
            if job is None:
                raise HTTPException(404, "Tarefa não encontrada.")
            return dict(job)

    return router
