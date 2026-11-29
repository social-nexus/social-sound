"""Optional OmniVoice inference worker (non-commercial model weights)."""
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

MODEL = "k2-fsa/OmniVoice"
TOKENIZER = "bosonai/higgs-audio-v2-tokenizer"

def load(force_cpu=False):
    from omnivoice import OmniVoice  # importar leva minutos; o --download não precisa dele
    use_cuda = not force_cpu and os.environ.get("SOCIAL_SOUND_OMNIVOICE_DEVICE", "auto").lower() != "cpu" and torch.cuda.is_available()
    device = "cuda:0" if use_cuda else "cpu"
    return OmniVoice.from_pretrained(MODEL, device_map=device, dtype=torch.float16 if use_cuda else torch.float32)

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

def generate(model, item):
    args = {"text": item["text"], "language": "Portuguese", "num_step": 32, "speed": 1.0}
    if item["mode"] == "clone":
        args.update(ref_audio=item["reference_audio"], ref_text=item["reference_text"])
    elif item["mode"] == "design":
        args["instruct"] = item["instruction"]
    elif item["mode"] != "auto":
        raise ValueError("Modo OmniVoice inválido.")
    audio = model.generate(**args)
    if not audio:
        raise RuntimeError("OmniVoice não retornou áudio.")
    return np.asarray(audio[0], dtype=np.float32).reshape(-1)

def main():
    if len(sys.argv) != 2:
        return 2
    if sys.argv[1] == "--download":
        print(baixar(lambda: snapshot_download(repo_id=MODEL)))
        print(baixar(lambda: snapshot_download(repo_id=TOKENIZER)))
        return 0
    payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    try:
        model = load()
    except torch.cuda.OutOfMemoryError:
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        model = load(force_cpu=True)
    def render_segments(segments, settings):
        nonlocal model
        chunks = []
        for segment in segments:
            if segment["type"] == "pause":
                chunks.append(np.zeros(int(model.sampling_rate * float(segment["seconds"])), dtype=np.float32))
                continue
            item = dict(settings)
            item["text"] = str(segment.get("text", "")).strip()
            if not item["text"]:
                continue
            try:
                chunks.append(generate(model, item))
            except torch.cuda.OutOfMemoryError:
                if str(model.device).startswith("cpu"):
                    raise
                del model
                gc.collect()
                torch.cuda.empty_cache()
                model = load(force_cpu=True)
                chunks.append(generate(model, item))
        if not chunks:
            raise RuntimeError("OmniVoice não gerou áudio para uma das partes.")
        return np.concatenate(chunks)

    jobs = payload.get("parts") or [{"output": payload["output"], "segments": payload["segments"]}]
    for part in jobs:
        # A parte pode trazer a própria voz (Diálogo); senão vale a do pedido inteiro.
        audio = render_segments(part["segments"], {**payload, **part})
        output = Path(part["output"]).resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(f".{output.stem}.{uuid.uuid4().hex}.tmp.wav")
        try:
            sf.write(str(temporary), audio, model.sampling_rate, subtype="PCM_16")
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Erro no OmniVoice: {exc}", file=sys.stderr)
        raise SystemExit(1)
