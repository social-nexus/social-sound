"""Worker isolado do Chatterbox Multilingual (Resemble AI, código e pesos MIT).

Recebe um JSON com "parts"; cada parte pode trazer a própria voz ("reference_audio"), o que permite o
Diálogo usar várias vozes numa só execução. Sem referência, usa a voz própria do modelo.
"""
import gc, json, os, sys, time, uuid

# Gerar não precisa de internet: o instalador já baixou tudo. Sem isto, bibliotecas internas ainda
# consultam o Hugging Face e uma rede instável (ou antivírus interceptando HTTPS) derruba a narração.
if sys.argv[1:2] != ["--download"]:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download

REPO = "ResembleAI/chatterbox"
FILES = ["ve.pt", "t3_mtl23ls_v2.safetensors", "s3gen.pt", "grapheme_mtl_merged_expanded_v1.json", "conds.pt", "Cangjie5_TC.json"]


def load(force_cpu=False):
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS  # import demorado; o --download não precisa dele
    use_cuda = not force_cpu and os.environ.get("SOCIAL_SOUND_CHATTERBOX_DEVICE", "auto").lower() != "cpu" and torch.cuda.is_available()
    device = "cuda" if use_cuda else "cpu"
    print(f"Carregando Chatterbox em {device}...", file=sys.stderr)
    # Só arquivos locais: o instalador já baixou tudo; assim a geração não depende da internet.
    folder = snapshot_download(repo_id=REPO, allow_patterns=FILES, local_files_only=True)
    return ChatterboxMultilingualTTS.from_local(folder, device)


def baixar(download, tentativas=5):
    """Repete o download quando a conexão cai no meio; o que já foi baixado não é baixado de novo."""
    for tentativa in range(1, tentativas + 1):
        try:
            return download()
        except Exception as exc:  # noqa: BLE001
            if tentativa == tentativas:
                raise
            espera = 10 * tentativa
            print(f"Download interrompido ({exc}). Tentando de novo em {espera} s ({tentativa}/{tentativas - 1})...",
                  file=sys.stderr, flush=True)
            time.sleep(espera)


class Voices:
    """Prepara cada voz de referência uma vez só (o Chatterbox recalcula tudo a cada chamada)."""

    def __init__(self, model):
        self.model = model
        self.default = model.conds
        self.current = None
        self.cache = {}

    def use(self, reference, exaggeration):
        key = (reference or "", float(exaggeration))
        if key == self.current:
            return
        if key in self.cache:
            self.model.conds = self.cache[key]
        elif reference:
            self.model.prepare_conditionals(reference, exaggeration=float(exaggeration))
            self.cache[key] = self.model.conds
        else:
            if self.default is None:
                raise RuntimeError("O Chatterbox não tem voz padrão: escolha uma voz de referência.")
            self.model.conds = self.default
        self.current = key


def main():
    if len(sys.argv) != 2:
        return 2
    if sys.argv[1] == "--download":
        print(baixar(lambda: snapshot_download(repo_id=REPO, allow_patterns=FILES)))
        return 0
    payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    try:
        model = load()
    except torch.cuda.OutOfMemoryError:
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        model = load(force_cpu=True)
    voices = Voices(model)

    def speak(text, settings):
        nonlocal model, voices
        reference = settings.get("reference_audio") if settings.get("mode", "clone") == "clone" else None
        exaggeration = float(settings.get("exaggeration", 0.5))
        args = dict(language_id="pt", cfg_weight=float(settings.get("cfg_weight", 0.5)), exaggeration=exaggeration)
        try:
            voices.use(reference, exaggeration)
            wav = model.generate(text, **args)
        except torch.cuda.OutOfMemoryError:
            if str(model.device).startswith("cpu"):
                raise
            del model
            gc.collect()
            torch.cuda.empty_cache()
            model = load(force_cpu=True)
            voices = Voices(model)
            voices.use(reference, exaggeration)
            wav = model.generate(text, **args)
        return np.asarray(wav.squeeze(0).cpu().numpy(), dtype=np.float32).reshape(-1)

    jobs = payload.get("parts") or [{"output": payload["output"], "segments": payload["segments"]}]
    for part in jobs:
        settings = {**payload, **part}
        chunks = []
        for segment in part["segments"]:
            if segment["type"] == "pause":
                chunks.append(np.zeros(int(model.sr * float(segment["seconds"])), dtype=np.float32))
                continue
            text = str(segment.get("text", "")).strip()
            if text:
                chunks.append(speak(text, settings))
        if not chunks:
            raise RuntimeError("O Chatterbox não gerou áudio para uma das partes.")
        output = Path(part["output"]).resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(f".{output.stem}.{uuid.uuid4().hex}.tmp.wav")
        try:
            sf.write(str(temporary), np.concatenate(chunks), model.sr, subtype="PCM_16")
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Erro no Chatterbox: {exc}", file=sys.stderr)
        raise SystemExit(1)
