"""Social Sound - servidor local de voz (VoxCPM2: clonagem + vozes padrão por Voice Design)."""
import base64, gc, io, os, random, re, shutil, sys, threading, uuid
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from security_config import LOCAL_HOSTS, LOCAL_ORIGINS, LOCAL_ORIGIN_BYTES
import voice_reference

BASE = Path(__file__).parent
VOICES_DIR = BASE / "voices"
PRESETS_DIR = VOICES_DIR / "_padrao"
VOICES_DIR.mkdir(exist_ok=True)
PRESETS_DIR.mkdir(exist_ok=True)
import saidas  # noqa: E402  pastas das narrações prontas (SHARED na biblioteca)
# Áudios da aba Diálogo: <biblioteca>/SHARED/SOCIAL SOUND/NARRACOES/Dialogo (ou server/saidas sem biblioteca).
SAIDAS = saidas.dialogo_dir(BASE)
SAIDAS.mkdir(parents=True, exist_ok=True)
EXTS = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}

CFG = float(os.environ.get("CFG", "2.0"))
STEPS = int(os.environ.get("STEPS", "10"))
MAX_CHUNK = 250
DEVICE = os.environ.get("DEVICE", "cuda" if torch.cuda.is_available() else "cpu")

SAMPLE_TEXT = "Olá! Esta é a minha voz. Eu vou narrar a sua história com clareza, ritmo e emoção, do começo ao fim."

# O VoxCPM2 não traz vozes prontas. As vozes padrão são criadas uma vez por Voice Design
# (descrição em texto), salvas em voices/_padrao e depois reutilizadas como referência.
PRESETS = [
    dict(id="narrador-grave", label="Narrador Grave", gender="Masc", desc="Grave e firme, estilo documentário",
         design="adult man, deep and steady voice, documentary narrator, calm pace"),
    dict(id="narradora-suave", label="Narradora Suave", gender="Fem", desc="Suave e acolhedora, ritmo calmo",
         design="adult woman, soft and warm voice, calm and soothing pace"),
    dict(id="locutor-energico", label="Locutor Energético", gender="Masc", desc="Jovem, animado, estilo YouTube",
         design="young man, energetic and clear voice, upbeat YouTuber presenter"),
    dict(id="locutora-animada", label="Locutora Animada", gender="Fem", desc="Jovem, alegre e expressiva",
         design="young woman, cheerful and expressive voice, lively pace"),
    dict(id="contador-historias", label="Contador de Histórias", gender="Masc", desc="Caloroso e envolvente",
         design="middle-aged man, warm and engaging voice, captivating storyteller"),
    dict(id="voz-epica", label="Voz Épica", gender="Masc", desc="Profunda e dramática, estilo trailer",
         design="man, very deep and dramatic voice, epic movie trailer narrator"),
]

_model = None
_device = DEVICE
_lock = threading.Lock()
ENGINE_INFERENCE_LOCK = threading.Lock()
VOICE_UPLOAD_LOCK = threading.Lock()


class CpuAudioVAE(torch.nn.Module):
    """Deixa o codificador de áudio (VAE, 0,35 GB em float32) na CPU.

    Ele só trabalha ao ler a voz de referência e ao montar o áudio final de cada frase. Na GPU,
    ocupava memória de vídeo o tempo todo; em placas de 6 GB isso empurrava o modelo para a RAM
    compartilhada do Windows e deixava cada passo da geração bem mais lento.
    """

    def __init__(self, vae):
        super().__init__()
        object.__setattr__(self, "_vae", vae.to("cpu").eval())

    def __getattr__(self, name):
        try:
            return super().__getattr__(name)
        except AttributeError:
            return getattr(object.__getattribute__(self, "_vae"), name)

    def encode(self, audio, *args, **kwargs):
        with torch.inference_mode():
            return self._vae.encode(audio.to("cpu"), *args, **kwargs).to(audio.device)

    def decode(self, latent, *args, **kwargs):
        with torch.inference_mode():
            return self._vae.decode(latent.to("cpu"), *args, **kwargs).to(latent.device)


def vae_on_cpu() -> bool:
    """VAE na CPU em placas com menos de 8 GB (ou se VOXCPM_VAE_DEVICE=cpu)."""
    choice = os.environ.get("VOXCPM_VAE_DEVICE", "auto").strip().lower()
    if choice in ("cpu", "cuda"):
        return choice == "cpu"
    if _device != "cuda" or not torch.cuda.is_available():
        return False
    return torch.cuda.get_device_properties(0).total_memory < 8 * 1024**3


def get_model():
    global _model
    if _model is None:
        from voxcpm import VoxCPM
        print(f"Carregando VoxCPM2 em {_device}...")
        # optimize=False evita o torch.compile, que costuma dar problema no Windows
        _model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device=_device)
        tts = getattr(_model, "tts_model", None)
        if vae_on_cpu() and isinstance(getattr(tts, "audio_vae", None), torch.nn.Module):
            tts.audio_vae = CpuAudioVAE(tts.audio_vae)
            free_gpu_memory()
            print("Placa com pouca memória de vídeo: codificador de áudio do VoxCPM2 na CPU.")
    return _model


def unload_voxcpm2():
    """Libera o modelo VoxCPM2 antes de iniciar outro motor TTS."""
    global _model, _device
    with _lock:
        _model = None
        _device = DEVICE
        _prompt_cache.clear()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


def free_gpu_memory():
    """Devolve ao driver a memória que o PyTorch guardou de gerações anteriores.

    Com 6 GB de vídeo o VoxCPM2 fica no limite: memória reservada e não usada empurra parte do
    modelo para a RAM compartilhada do Windows, e cada passo da geração fica várias vezes mais lento.
    """
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def run(fn):
    """Executa fn(model) na GPU. Se faltar memória, libera e tenta de novo; só então usa a CPU,
    e apenas para esta tarefa: a próxima volta para a GPU."""
    global _model, _device
    try:
        try:
            return fn(get_model())
        except torch.cuda.OutOfMemoryError:
            print("Pouca memória na GPU. Liberando memória e tentando de novo...")
            _prompt_cache.clear()
            free_gpu_memory()
            try:
                return fn(get_model())
            except torch.cuda.OutOfMemoryError:
                print("Sem memória na GPU. Usando a CPU nesta tarefa (mais lento)...")
                _model, _device = None, "cpu"
                _prompt_cache.clear()
                free_gpu_memory()
                try:
                    return fn(get_model())
                finally:
                    # A próxima tarefa recarrega o modelo na GPU.
                    _model, _device = None, DEVICE
                    _prompt_cache.clear()
    finally:
        free_gpu_memory()


# Referência de voz já codificada (uma por vez). Antes, o áudio de referência era lido e codificado
# de novo a cada frase, o que gastava tempo e deixava memória de vídeo reservada.
_prompt_cache = {}


def _voice_prompt_cache(model, ref, transcript):
    ref = Path(ref)
    key = (str(ref), ref.stat().st_mtime_ns, transcript or "", id(model))
    cache = _prompt_cache.get(key)
    if cache is None:
        _prompt_cache.clear()
        with torch.inference_mode():
            if transcript:
                cache = model.tts_model.build_prompt_cache(prompt_text=transcript, prompt_wav_path=str(ref),
                                                           reference_wav_path=str(ref))
            else:
                cache = model.tts_model.build_prompt_cache(reference_wav_path=str(ref))
        free_gpu_memory()  # a codificação do áudio usa muita memória temporária
        _prompt_cache[key] = cache
    return cache


def synth(model, text, style="", ref=None, transcript=None, seed=None):
    t = f"({style}){text}" if style else text
    kw = dict(text=t, cfg_value=CFG, inference_timesteps=STEPS)
    if ref:
        if transcript and not style:  # clonagem máxima (referência + transcrição)
            kw.update(prompt_wav_path=str(ref), prompt_text=transcript, reference_wav_path=str(ref))
        else:  # clonagem controlável (aceita estilo)
            kw.update(reference_wav_path=str(ref))
    if seed is not None:
        # O VoxCPM.generate() não aceita o argumento "seed": fixamos a semente direto no random/numpy/torch.
        random.seed(seed)
        np.random.seed(seed % (2**32))
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    tts = getattr(model, "tts_model", None)
    if ref and hasattr(tts, "build_prompt_cache") and hasattr(tts, "_generate_with_prompt_cache"):
        from voxcpm.model.utils import next_and_close
        prompt_cache = _voice_prompt_cache(model, ref, kw.get("prompt_text"))
        text_clean = re.sub(r"\s+", " ", t.replace("\n", " "))
        wav, _, _ = next_and_close(tts._generate_with_prompt_cache(
            target_text=text_clean, prompt_cache=prompt_cache, min_len=2, max_len=4096,
            inference_timesteps=STEPS, cfg_value=CFG, retry_badcase=True, retry_badcase_max_times=3,
            retry_badcase_ratio_threshold=6.0, streaming=False))
        return np.asarray(wav.squeeze(0).cpu().numpy(), dtype=np.float32).reshape(-1)
    return np.asarray(model.generate(**kw), dtype=np.float32).reshape(-1)


def preset_by_id(pid):
    for p in PRESETS:
        if p["id"] == pid:
            return p
    raise HTTPException(404, "Voz padrão não encontrada.")


def ensure_preset(model, preset, force=False):
    path = PRESETS_DIR / f"{preset['id']}.wav"
    if force or not path.exists():
        wav = synth(model, SAMPLE_TEXT, style=preset["design"], seed=random.randint(1, 10**6))
        sf.write(str(path), wav, model.tts_model.sample_rate)
    return path


def find_mine(name):
    for p in VOICES_DIR.iterdir():
        if p.is_file() and p.suffix.lower() in EXTS and p.stem == name:
            return p
    return None


# Protege as rotas da IA local contra chamadas de outras origens e limita upload de modelos.
AI_LOCAL_HOSTS = {host.encode("ascii") for host in LOCAL_HOSTS}
AI_LOCAL_ORIGINS = LOCAL_ORIGIN_BYTES
AI_MAX_UPLOAD = 30 * 1024**3 + 1024 * 1024

class AILocalSecurityMiddleware:
    def __init__(self, app):
        self.app = app
    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        protected_path = scope.get("path", "").startswith(("/api/ai", "/api/narration", "/api/dialogo", "/api/legenda", "/api/roteiro", "/voices", "/presets", "/tts"))
        headers = dict(scope.get("headers", []))
        host = headers.get(b"host", b"").lower()
        origin = headers.get(b"origin")
        method = scope.get("method", "GET").upper()
        fetch_site = headers.get(b"sec-fetch-site", b"").lower()
        if host not in AI_LOCAL_HOSTS or (origin is not None and origin not in AI_LOCAL_ORIGINS):
            await self._reject(send, 403, "Acesso permitido somente pela interface local.")
            return
        if method in {"POST", "PUT", "PATCH", "DELETE"} and origin not in AI_LOCAL_ORIGINS:
            await self._reject(send, 403, "Origem local não confirmada para alteração.")
            return
        if protected_path and fetch_site and fetch_site not in (b"same-origin", b"none"):
            await self._reject(send, 403, "Requisição de outra origem não permitida.")
            return
        if not protected_path or scope.get("path") != "/api/ai/models/import" or method != "POST":
            await self.app(scope, receive, send)
            return
        length = headers.get(b"content-length")
        if length:
            try:
                if int(length) > AI_MAX_UPLOAD:
                    await self._reject(send, 413, "O envio excede o limite de 30 GB para modelos GGUF.")
                    return
            except ValueError:
                await self._reject(send, 400, "Content-Length inválido.")
                return
        received = 0
        oversized = False
        async def limited_receive():
            nonlocal received, oversized
            message = await receive()
            if message.get("type") == "http.request" and not oversized:
                received += len(message.get("body", b""))
                if received > AI_MAX_UPLOAD:
                    oversized = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return message
        captured = []
        async def capture_send(message):
            captured.append(message)
        try:
            await self.app(scope, limited_receive, capture_send)
        except Exception:
            if not oversized:
                raise
        if oversized:
            await self._reject(send, 413, "O envio excede o limite de 30 GB para modelos GGUF.")
            return
        for message in captured:
            await send(message)
    @staticmethod
    async def _reject(send, status, detail):
        import json
        body = json.dumps({"detail": detail}, ensure_ascii=False).encode("utf-8")
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json; charset=utf-8"),
                                (b"content-length", str(len(body)).encode("ascii"))]})
        await send({"type": "http.response.body", "body": body})


def _conexao_fechada_pelo_navegador(record):
    """No Windows, quando o navegador fecha uma conexão no meio (ex.: troca de página com um áudio
    carregando), o asyncio escreve um traceback de ConnectionResetError. É inofensivo: some da janela."""
    erro = record.exc_info[1] if record.exc_info else None
    return not isinstance(erro, (ConnectionResetError, ConnectionAbortedError))


import logging  # noqa: E402

logging.getLogger("asyncio").addFilter(_conexao_fechada_pelo_navegador)

app = FastAPI()
app.add_middleware(AILocalSecurityMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=sorted(LOCAL_ORIGINS), allow_methods=["*"], allow_headers=["*"])


@app.get("/voices")
def voices():
    mine = [
        dict(name=p.stem, has_transcript=p.with_suffix(".txt").exists())
        for p in sorted(VOICES_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in EXTS
    ]
    presets = [dict(id=p["id"], label=p["label"], gender=p["gender"], desc=p["desc"]) for p in PRESETS]
    return dict(presets=presets, mine=mine, device=_device)


VOICE_UPLOAD_LIMIT = 50 * 1024 * 1024

@app.post("/voices")
async def upload_voice(file: UploadFile = File(...), name: str = Form(""), transcript: str = Form("")):
    stem = re.sub(r"[^\w\- ]", "", name or Path(file.filename).stem).strip() or "voz"
    ext = Path(file.filename).suffix.lower()
    if ext not in EXTS:
        raise HTTPException(400, "Formato não suportado. Use WAV, MP3, FLAC, OGG ou M4A.")
    raw = await file.read(VOICE_UPLOAD_LIMIT + 1)
    if len(raw) > VOICE_UPLOAD_LIMIT:
        raise HTTPException(413, "O arquivo de voz deve ter no máximo 50 MB.")
    destination = VOICES_DIR / f"{stem}{ext}"
    transcript_path = VOICES_DIR / f"{stem}.txt"
    token = uuid.uuid4().hex
    temp = VOICES_DIR / f".{stem}.{token}.upload"
    transcript_temp = VOICES_DIR / f".{stem}.{token}.transcript"
    audio_backup = VOICES_DIR / f".{stem}.{token}.audio-backup"
    transcript_backup = VOICES_DIR / f".{stem}.{token}.transcript-backup"
    try:
        temp.write_bytes(raw)
        if transcript.strip():
            # O VoxCPM2 trata a transcrição como o texto exato do áudio; outro texto embaralha a narração.
            try:
                result = voice_reference.check(temp, transcript.strip())
            except Exception as error:
                print(f"Aviso: não foi possível conferir a transcrição: {error}", file=sys.stderr)
                result = {"ok": True}
            if not result["ok"]:
                raise HTTPException(400, "A transcrição não corresponde ao que é falado no áudio. "
                                         f"O Whisper ouviu: \"{result['heard']}\". Use TRANSCREVER AUTOMATICAMENTE "
                                         "ou corrija o texto. Se preferir, deixe a transcrição vazia.")
            transcript_temp.write_text(transcript.strip(), encoding="utf-8")
        with ENGINE_INFERENCE_LOCK, _lock, VOICE_UPLOAD_LOCK:
            audio_existed = destination.is_file()
            transcript_existed = transcript_path.is_file()
            if audio_existed:
                shutil.copy2(destination, audio_backup)
            if transcript_existed:
                shutil.copy2(transcript_path, transcript_backup)
            rollback_failed = False
            try:
                os.replace(temp, destination)
                if transcript.strip():
                    os.replace(transcript_temp, transcript_path)
                else:
                    transcript_path.unlink(missing_ok=True)
            except Exception:
                # Restore both files together if either publication fails.
                try:
                    if audio_existed and audio_backup.exists():
                        os.replace(audio_backup, destination)
                    else:
                        destination.unlink(missing_ok=True)
                    if transcript_existed and transcript_backup.exists():
                        os.replace(transcript_backup, transcript_path)
                    else:
                        transcript_path.unlink(missing_ok=True)
                except Exception:
                    rollback_failed = True
                    raise
                raise
            # Remove previous audio formats only after the audio/transcript pair
            # has been published successfully.
            for old in VOICES_DIR.glob(f"{stem}.*"):
                if old.is_file() and old != destination and old.suffix.lower() != ".txt":
                    try:
                        old.unlink()
                    except OSError as cleanup_error:
                        print(f"Warning: old voice variant cleanup failed: {cleanup_error}", file=sys.stderr)
        return dict(name=stem)
    finally:
        for leftover in (temp, transcript_temp):
            leftover.unlink(missing_ok=True)
        # Preserve backup copies if rollback itself failed, so recovery remains possible.
        if not locals().get("rollback_failed", False):
            for backup_file in (audio_backup, transcript_backup):
                backup_file.unlink(missing_ok=True)


@app.post("/voices/transcribe")
async def transcribe_voice(file: UploadFile = File(...), language: str = Form("")):
    """Transcreve um áudio de referência com o Whisper local, para o Estúdio de Voz."""
    raw = await file.read(VOICE_UPLOAD_LIMIT + 1)
    if len(raw) > VOICE_UPLOAD_LIMIT:
        raise HTTPException(413, "O arquivo de voz deve ter no máximo 50 MB.")
    if not voice_reference.whisper_available():
        raise HTTPException(503, "O Whisper não está instalado. Rode o instalar.bat de novo ou digite a transcrição.")
    temp = VOICES_DIR / f".transcribe.{uuid.uuid4().hex}.upload"
    try:
        temp.write_bytes(raw)
        lang = language.strip().lower()[:2] if language.strip().lower()[:2] in ("pt", "en", "es") else None
        text = voice_reference.transcribe(temp, lang)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(500, f"Não foi possível transcrever: {error}")
    finally:
        temp.unlink(missing_ok=True)
    if not text:
        raise HTTPException(422, "O Whisper não reconheceu fala neste áudio.")
    return dict(text=text)


@app.delete("/voices/{name}")
def delete_voice(name: str):
    # Serialize deletion with synthesis and upload so an in-use reference cannot
    # disappear or be replaced during inference.
    with ENGINE_INFERENCE_LOCK, _lock, VOICE_UPLOAD_LOCK:
        p = find_mine(name)
        if not p:
            raise HTTPException(404, "Voz não encontrada.")
        p.unlink()
        p.with_suffix(".txt").unlink(missing_ok=True)
        voice_reference.cache_path(p).unlink(missing_ok=True)
        return dict(ok=True)


@app.post("/presets/{pid}/regenerate")
def regenerate_preset(pid: str):
    preset = preset_by_id(pid)
    with ENGINE_INFERENCE_LOCK, _lock:
        run(lambda m: ensure_preset(m, preset, force=True))
    return dict(ok=True)


def split_sentences(text):
    sents = re.findall(r"[^.!?]+[.!?]+(?:\s+|$)|[^.!?]+$", text) or [text]
    chunks, cur = [], ""
    for s in (x.strip() for x in sents):
        if not s:
            continue
        if len(cur) + len(s) + 1 <= MAX_CHUNK:
            cur = f"{cur} {s}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)
    return chunks


PAUSE_RE = re.compile(
    r"<(short|long) pause>|<pause\s+(\d+(?:[.,]\d+)?)\s*s(?:ec(?:onds?)?)?>|\[(pausa[^\]]*)\]", re.I
)


def parse_text(text, para_pause=0.8):
    """Pausas: <short pause> 0,5 s, <long pause> 1,2 s, <pause 1s> (qualquer valor) e [pausa ...].
    Cada quebra de linha vira uma pausa de parágrafo (para_pause). Outras tags são removidas."""
    parts, pos = [], 0
    for m in PAUSE_RE.finditer(text):
        parts.append(("text", text[pos:m.start()]))
        if m.group(1):
            secs = 0.5 if m.group(1).lower() == "short" else 1.2
        elif m.group(2):
            secs = float(m.group(2).replace(",", "."))
        else:
            tag = m.group(3).lower()
            num = re.search(r"(\d+(?:[.,]\d+)?)\s*segundo", tag)
            secs = float(num.group(1).replace(",", ".")) if num else (1.2 if "longa" in tag else 0.5)
        parts.append(("pause", min(secs, 10.0)))
        pos = m.end()
    parts.append(("text", text[pos:]))

    clean = lambda v: re.sub(r"<[^>]+>|\[[^\]]*\]", "", v).strip()
    out = []
    for kind, val in parts:
        if kind == "pause":
            out.append((kind, val))
            continue
        lines = [clean(l) for l in re.split(r"\n+", val)]
        for i, line in enumerate(lines):
            if line:
                out.append(("text", line))
                if para_pause > 0 and any(lines[i + 1:]):
                    out.append(("pause", para_pause))
    # pausas seguidas viram uma só (vale a maior)
    merged = []
    for kind, val in out:
        if kind == "pause" and merged and merged[-1][0] == "pause":
            merged[-1] = ("pause", max(merged[-1][1], val))
        else:
            merged.append((kind, val))
    return merged


def tighten(wav, sr, keep=0.15):
    """Apara o silêncio que o modelo deixa no começo/fim de cada trecho, para as pausas ficarem exatas."""
    if len(wav) == 0:
        return wav
    peak = float(np.max(np.abs(wav)))
    if peak <= 0:
        return wav
    idx = np.where(np.abs(wav) > max(0.004, peak * 0.015))[0]
    if len(idx) == 0:
        return wav
    k = int(sr * keep)
    trecho = np.array(wav[max(0, idx[0] - k): min(len(wav), idx[-1] + k + 1)])
    # Entrada e saída suaves: o corte seco na emenda com a pausa fazia um clique.
    f = min(int(sr * 0.008), len(trecho) // 2)
    if f > 1:
        rampa = np.linspace(0.0, 1.0, f, dtype=trecho.dtype)
        trecho[:f] *= rampa
        trecho[-f:] *= rampa[::-1]
    return trecho


def make_cues(text, start, end, max_chars):
    """Quebra um trecho em legendas curtas e reparte o tempo de forma proporcional ao tamanho."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
        # prefere quebrar em pontuação quando a linha já tem tamanho razoável
        if cur[-1] in ".!?…" and len(cur) >= max_chars * 0.4:
            lines.append(cur)
            cur = ""
        elif cur[-1] in ",;:" and len(cur) >= max_chars * 0.7:
            lines.append(cur)
            cur = ""
    if cur:
        lines.append(cur)
    # evita legenda final minúscula: junta com a anterior se couber com folga
    if len(lines) > 1 and len(lines[-1]) < 8 and len(lines[-2]) + 1 + len(lines[-1]) <= max_chars * 1.3:
        lines[-2] = f"{lines[-2]} {lines[-1]}"
        lines.pop()
    total = sum(len(l) for l in lines) or 1
    cues, t = [], start
    for l in lines:
        d = (end - start) * len(l) / total
        cues.append(dict(start=round(t, 3), end=round(t + d, 3), text=l))
        t += d
    return cues


@app.post("/tts")
def tts(text: str = Form(...), voice: str = Form(""), style: str = Form(""), srt_chars: int = Form(42), para_pause: float = Form(0.8),
        engine: str = Form("voxcpm2"), salvar: str = Form("0"), legenda: str = Form("1"), rotulo: str = Form("")):
    kind, _, key = (voice or f"preset:{PRESETS[0]['id']}").partition(":")
    max_chars = max(15, min(srt_chars, 120))
    para_pause = max(0.0, min(para_pause, 5.0))
    # salvar=1: a interface pediu para gravar na pasta de narrações (amostras de voz não pedem).
    entregar = lambda dados: JSONResponse(  # noqa: E731
        salvar_narracao(dados, rotulo or key, legenda == "1") if salvar == "1" else dados)
    if engine != "voxcpm2":
        return entregar(tts_outro_motor(text, voice, engine, max_chars, para_pause))
    with ENGINE_INFERENCE_LOCK, _lock:
        def job(model):
            ref, transcript = None, None
            if kind == "mine":
                ref = find_mine(key)
                if not ref:
                    raise HTTPException(404, "Voz não encontrada.")
                # Transcrição que não corresponde ao áudio embaralha a narração: é ignorada.
                transcript = voice_reference.usable_transcript(ref)
            else:
                ref = ensure_preset(model, preset_by_id(key))
            sr = model.tts_model.sample_rate
            pieces, cues, pos = [], [], 0.0
            for k, v in parse_text(text, para_pause):
                if k == "pause":
                    silence = np.zeros(int(sr * v), dtype=np.float32)
                    pieces.append(silence)
                    pos += len(silence) / sr
                    continue
                for chunk in split_sentences(v) if v else []:
                    wav = tighten(synth(model, chunk, style=style.strip(), ref=ref, transcript=transcript), sr)
                    dur = len(wav) / sr
                    cues += make_cues(chunk, pos, pos + dur, max_chars)
                    pieces.append(wav)
                    pos += dur
            if not pieces:
                raise HTTPException(400, "Texto vazio.")
            out = np.concatenate(pieces)
            buf = io.BytesIO()
            sf.write(buf, out, sr, format="WAV", subtype="PCM_16")
            return dict(audio=base64.b64encode(buf.getvalue()).decode("ascii"), cues=cues, duration=round(len(out) / sr, 3))

        data = run(job)
    return entregar(data)


from ia_local import ROOT as SOCIAL_SOUND_DATA_ROOT  # noqa: E402
NARRACAO_DIR = saidas.narracao_dir(SOCIAL_SOUND_DATA_ROOT)


def salvar_narracao(dados: dict, rotulo: str, com_legenda: bool) -> dict:
    """Grava o WAV (e o SRT) na pasta de narrações em vez de depender do Downloads do navegador."""
    from legenda import montar_srt
    base = saidas.nome_arquivo("narracao", rotulo)
    audio_path = saidas.caminho_livre(NARRACAO_DIR, base, ".wav")
    audio_path.write_bytes(base64.b64decode(dados["audio"]))
    resposta = dict(dados, pasta=str(NARRACAO_DIR), arquivo=audio_path.name)
    cues = dados.get("cues") or []
    if com_legenda and cues:
        srt = montar_srt([{"texto": c["text"]} for c in cues], [c["start"] for c in cues],
                         [c["end"] for c in cues], dados.get("duration"))
        srt_path = audio_path.with_suffix(".srt")
        srt_path.write_text(srt, encoding="utf-8")
        resposta["arquivo_srt"] = srt_path.name
    return resposta


PASTAS_ABRIVEIS = {}  # preenchido depois que a Fila e o Diálogo definem as pastas


@app.post("/api/pastas/abrir")
def abrir_pasta_saida(dados: dict, request: Request):
    """Abre no Explorer uma das pastas fixas de saída (nunca um caminho enviado pela página)."""
    from ia_local import _guard_local_request
    _guard_local_request(request)
    pasta = PASTAS_ABRIVEIS.get(str(dados.get("tipo", "")))
    if pasta is None:
        raise HTTPException(400, "Pasta desconhecida.")
    saidas.abrir_pasta(pasta)
    return {"ok": True, "pasta": str(pasta)}


def tts_outro_motor(text, voice, engine, max_chars, para_pause):
    """Aba Narração com um motor opcional (Chatterbox, OmniVoice, F5-TTS, Supertonic): mesmo caminho do Diálogo,
    com uma voz só. O resultado tem o mesmo formato do VoxCPM2 (áudio em base64 + legendas)."""
    externos = narration_router.external_engines
    if engine not in externos["names"]:
        raise HTTPException(400, "Motor de voz inválido.")
    if not externos["ready"](engine):
        raise HTTPException(409, f"{externos['names'][engine]} não está instalado. Instale-o na aba Motores de Voz.")
    ctx = dict(DIALOGO_CTX, parse_text=lambda t, _pausa: parse_text(t, para_pause))
    try:
        dialogo.voz_externa(ctx, engine, voice)
        opts = {"pausa_falas": 0.0, "para_pause": 0.0, "max_chars": max_chars, "nome_na_legenda": False}
        sr, out, cues, _ = dialogo._trabalho_externo(ctx, f"tts-{uuid.uuid4().hex[:12]}",
                                                     [{"nome": None, "texto": text, "par": False}],
                                                     {"voz": voice, "estilo": ""}, {}, opts, engine)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:  # falha do motor: mostra o motivo na tela, não só "erro 500"
        raise HTTPException(500, str(e)[:600])
    buf = io.BytesIO()
    sf.write(buf, out, sr, format="WAV", subtype="PCM_16")
    return dict(audio=base64.b64encode(buf.getvalue()).decode("ascii"), cues=cues, duration=round(len(out) / sr, 3))


# Integrações de IA local e APIs externas (rotas protegidas para acesso local).
from ai_providers import router as ai_providers_router
from ia_local import router as ia_local_router
app.include_router(ai_providers_router)
app.include_router(ia_local_router)

# Fila persistente e divisão inteligente de narrações longas (VoxCPM2).
from ia_local import ROOT as SOCIAL_SOUND_DATA_ROOT  # noqa: E402
from narration_api import create_narration_router  # noqa: E402

# Narrações da Fila: <biblioteca>/SHARED/SOCIAL SOUND/NARRACOES/Fila (ou a pasta de dados, sem biblioteca).
FILA_DIR = saidas.fila_dir(SOCIAL_SOUND_DATA_ROOT)


def mover_narracoes_antigas():
    """Na primeira vez com a biblioteca, leva as narrações antigas (C:) para SHARED e corrige o banco."""
    if saidas.pasta_compartilhada() is None:
        return
    from narration_queue import NarrationQueue
    movidos = saidas.mover_conteudo(SOCIAL_SOUND_DATA_ROOT / "narracoes", FILA_DIR)
    if movidos:
        NarrationQueue(SOCIAL_SOUND_DATA_ROOT / "narration_queue.sqlite3").relocate_folders(
            {str(antigo): str(novo) for antigo, novo in movidos})
    saidas.mover_conteudo(BASE / "saidas", SAIDAS)


mover_narracoes_antigas()

narration_router = create_narration_router(
    lock=_lock, run=run, synth=synth, ensure_preset=ensure_preset, unload_engine=unload_voxcpm2,
    preset_by_id=preset_by_id, find_mine=find_mine, parse_text=parse_text,
    split_sentences=split_sentences, tighten=tighten,
    data_dir=SOCIAL_SOUND_DATA_ROOT, output_dir=FILA_DIR,
    inference_lock=ENGINE_INFERENCE_LOCK,
)
app.include_router(narration_router)

# Interface compilada (pasta server/web): aberta em http://localhost:8000
from fastapi.staticfiles import StaticFiles  # noqa: E402

# Aba Roteiro: acentos, números por extenso e vírgulas de respiração (veja roteiro.py)
from roteiro import router as roteiro_router  # noqa: E402

app.include_router(roteiro_router)
ROTEIRO_WEB = BASE / "roteiro_web"
if ROTEIRO_WEB.is_dir():
    app.mount("/roteiro", StaticFiles(directory=str(ROTEIRO_WEB), html=True), name="roteiro")

# Painel persistente da fila e da divisão inteligente de narrações.
NARRACOES_WEB = BASE / "narracoes"
if NARRACOES_WEB.is_dir():
    app.mount("/narracoes", StaticFiles(directory=str(NARRACOES_WEB), html=True), name="narracoes")

# Aba Legendas: SRT a partir de um áudio pronto e do roteiro (veja legenda.py)
from legenda import router as legenda_router  # noqa: E402

app.include_router(legenda_router)
LEGENDA_WEB = BASE / "legenda_web"
if LEGENDA_WEB.is_dir():
    app.mount("/legenda", StaticFiles(directory=str(LEGENDA_WEB), html=True), name="legenda")

# Aba Diálogo: várias vozes no mesmo áudio (veja dialogo.py). Usa o mesmo modelo carregado aqui.
import dialogo  # noqa: E402

def run_dialogo(fn):
    """Mantém o lock do modelo dentro do lock compartilhado de inferência."""
    with _lock:
        return run(fn)

DIALOGO_CTX = dict(
    lock=ENGINE_INFERENCE_LOCK, run=run_dialogo, synth=synth, tighten=tighten, make_cues=make_cues, parse_text=parse_text,
    split_sentences=split_sentences, ensure_preset=ensure_preset, find_mine=find_mine, preset_by_id=preset_by_id,
    saidas=SAIDAS, unload_engine=unload_voxcpm2, external=narration_router.external_engines,
)
app.include_router(dialogo.criar_router(DIALOGO_CTX))
# Áudios da fila: na biblioteca (SHARED) ou no diretório de dados do usuário, fora da pasta do programa.
NARRACAO_AUDIO_DIR = FILA_DIR
NARRACAO_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
PASTAS_ABRIVEIS.update(narracao=NARRACAO_DIR, fila=FILA_DIR, dialogo=SAIDAS)
# Tradução para o espanhol, usada por todas as telas (?lang=es).
app.mount("/idiomas", StaticFiles(directory=str(BASE / "idiomas")), name="idiomas")

# Limpeza de uma narração pronta (Estúdio de Voz) e memória da placa de vídeo.
import limpeza_audio  # noqa: E402
import memoria_gpu  # noqa: E402

LIMPOS_DIR = saidas.limpos_dir(SOCIAL_SOUND_DATA_ROOT)
LIMPOS_DIR.mkdir(parents=True, exist_ok=True)
PASTAS_ABRIVEIS["limpos"] = LIMPOS_DIR
app.include_router(limpeza_audio.criar_router(LIMPOS_DIR, saidas.nome_arquivo, saidas.caminho_livre))
app.mount("/saidas/limpos", StaticFiles(directory=str(LIMPOS_DIR)), name="limpos-audio")


def _so_este_computador(request):
    from ia_local import _guard_local_request
    _guard_local_request(request)


app.include_router(memoria_gpu.criar_router(
    inference_lock=ENGINE_INFERENCE_LOCK, descarregar=unload_voxcpm2,
    carregado=lambda: _model is not None, guardar=_so_este_computador))
app.mount("/saidas/narracoes", StaticFiles(directory=str(NARRACAO_AUDIO_DIR)), name="narracoes-audio")
app.mount("/saidas", StaticFiles(directory=str(SAIDAS)), name="saidas")
DIALOGO_WEB = BASE / "dialogo_web"
if DIALOGO_WEB.is_dir():
    app.mount("/dialogo", StaticFiles(directory=str(DIALOGO_WEB), html=True), name="dialogo")

# Janela principal com navegação lateral (Roteiro, Narração, Diálogo, Legendas e áreas de IA): http://localhost:8000/estudio/
ESTUDIO = BASE / "estudio"
if ESTUDIO.is_dir():
    app.mount("/estudio", StaticFiles(directory=str(ESTUDIO), html=True), name="estudio")

VOICE_STUDIO = BASE / "estudio_voz"
if VOICE_STUDIO.is_dir():
    app.mount("/estudio-voz", StaticFiles(directory=str(VOICE_STUDIO), html=True), name="estudio-voz")

AI_ASSETS = BASE / "ai_web"
if AI_ASSETS.is_dir():
    app.mount("/ai-assets", StaticFiles(directory=str(AI_ASSETS)), name="ai-assets")
MOTORES_WEB = BASE / "motores"
if MOTORES_WEB.is_dir():
    app.mount("/motores", StaticFiles(directory=str(MOTORES_WEB), html=True), name="motores")
for route_name in ("ia-roteiros", "ia-prompts", "ia-config"):
    workspace = BASE / route_name
    if workspace.is_dir():
        app.mount("/" + route_name, StaticFiles(directory=str(workspace), html=True), name=route_name)

WEB = BASE / "web"
if WEB.is_dir():
    app.mount("/", StaticFiles(directory=str(WEB), html=True), name="web")


if __name__ == "__main__":
    import uvicorn
    print(f"Social Sound - servidor de voz em http://localhost:8000 (dispositivo: {_device})")
    # Sem uma linha por pedido: a janela mostra só avisos, erros e o andamento da geração.
    # Para depurar, defina SOCIAL_SOUND_ACCESS_LOG=1 antes de iniciar.
    uvicorn.run(app, host="127.0.0.1", port=8000,
                access_log=os.environ.get("SOCIAL_SOUND_ACCESS_LOG") == "1")
