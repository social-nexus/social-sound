# Network: Python tries IPv4 first (broken IPv6 used to stall Hugging Face/PyTorch downloads).
# See server/netfix/sitecustomize.py. Disable with SOCIAL_SOUND_PREFER_IPV4=0.
SOCIAL_SOUND_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
export PYTHONPATH="$SOCIAL_SOUND_ROOT/server/netfix"
export PIP_DEFAULT_TIMEOUT=60
export PIP_RETRIES=10

# Social Nexus model library, shared with Social Music Beat (spec: docs/ARMAZENAMENTO.md).
# Either export SOCIAL_NEXUS_MODELS_DIR in the environment, or create
# ${XDG_CONFIG_HOME:-$HOME/.config}/social-nexus/model-storage.sh containing:
#   export SOCIAL_NEXUS_MODELS_DIR="/mnt/ssd2/IA_MODELS"
SOCIAL_NEXUS_STORAGE_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/social-nexus/model-storage.sh"
if [ -z "${SOCIAL_NEXUS_MODELS_DIR:-}" ] && [ -f "$SOCIAL_NEXUS_STORAGE_FILE" ]; then
  . "$SOCIAL_NEXUS_STORAGE_FILE"
fi
if [ -n "${SOCIAL_NEXUS_MODELS_DIR:-}" ]; then
  export SOCIAL_SOUND_MODELS_DIR="${SOCIAL_NEXUS_MODELS_DIR}/LLM"
  export HF_HOME="${SOCIAL_NEXUS_MODELS_DIR}/HuggingFace"
  export HF_HUB_CACHE="${SOCIAL_NEXUS_MODELS_DIR}/HuggingFace/hub"
  export HUGGINGFACE_HUB_CACHE="${SOCIAL_NEXUS_MODELS_DIR}/HuggingFace/hub"
  export TRANSFORMERS_CACHE="${SOCIAL_NEXUS_MODELS_DIR}/HuggingFace/hub"
  export TORCH_HOME="${SOCIAL_NEXUS_MODELS_DIR}/Torch"
  export SUPERTONIC_CACHE_DIR="${SOCIAL_NEXUS_MODELS_DIR}/Narradores/Supertonic3"
  # pip downloads (PyTorch etc.) also go to the library.
  export PIP_CACHE_DIR="${SOCIAL_NEXUS_MODELS_DIR}/Cache/pip"
fi
if [ -z "${SUPERTONIC_CACHE_DIR:-}" ]; then
  export SUPERTONIC_CACHE_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/social-nexus/models/Narradores/Supertonic3"
fi

# Optional manual GGUF directory when not using the shared library:
# export SOCIAL_SOUND_MODELS_DIR="$HOME/IA_MODELS/LLM"
# Optional MARK accent model folder (default: $SOCIAL_NEXUS_MODELS_DIR/Social-Sound/MARK).
# export SOCIAL_SOUND_MARK_DIR="$HOME/IA_MODELS/Social-Sound/MARK"
# Optional: force CPU mode for VoxCPM2:
# export DEVICE=cpu
# On Apple Silicon, DEVICE=mps may work, but has not been tested.
