@echo off
REM Rede: o Python passa a tentar IPv4 primeiro. Em redes com IPv6 quebrado os downloads de
REM modelos (Hugging Face) e do PyTorch ficavam parados. Ver server\netfix\sitecustomize.py
set "PYTHONPATH=%~dp0server\netfix"
set "PIP_DEFAULT_TIMEOUT=60"
set "PIP_RETRIES=10"
set "HF_HUB_DISABLE_SYMLINKS_WARNING=1"

REM Biblioteca de modelos Social Nexus (compartilhada com o Social Music Beat).
REM Especificacao: docs\ARMAZENAMENTO.md. Para escolher/trocar a pasta: configurar_armazenamento.bat
REM (Sem blocos com parenteses: os caminhos podem conter "(" ou ")".)
set "SOCIAL_NEXUS_MODELS_DIR="
if exist "%LOCALAPPDATA%\SocialNexus\model-storage.bat" call "%LOCALAPPDATA%\SocialNexus\model-storage.bat"
if not defined SOCIAL_NEXUS_MODELS_DIR goto sem_biblioteca

REM Pesos e caches na biblioteca central; programas e ambientes Python ficam na instalacao.
set "SOCIAL_SOUND_MODELS_DIR=%SOCIAL_NEXUS_MODELS_DIR%\LLM"
set "HF_HOME=%SOCIAL_NEXUS_MODELS_DIR%\HuggingFace"
set "HF_HUB_CACHE=%SOCIAL_NEXUS_MODELS_DIR%\HuggingFace\hub"
set "HUGGINGFACE_HUB_CACHE=%SOCIAL_NEXUS_MODELS_DIR%\HuggingFace\hub"
set "TRANSFORMERS_CACHE=%SOCIAL_NEXUS_MODELS_DIR%\HuggingFace\hub"
set "TORCH_HOME=%SOCIAL_NEXUS_MODELS_DIR%\Torch"
set "SUPERTONIC_CACHE_DIR=%SOCIAL_NEXUS_MODELS_DIR%\Narradores\Supertonic3"
REM Downloads do pip (PyTorch etc., varios GB) tambem na biblioteca, e nao no C:.
set "PIP_CACHE_DIR=%SOCIAL_NEXUS_MODELS_DIR%\Cache\pip"
goto biblioteca_fim

:sem_biblioteca
REM Instalacao antiga ainda sem biblioteca: usa os caches padrao do sistema
REM (%USERPROFILE%\.cache), que tambem sao compartilhados com o Social Music Beat.
if not defined SUPERTONIC_CACHE_DIR set "SUPERTONIC_CACHE_DIR=%LOCALAPPDATA%\SocialNexus\Models\Narradores\Supertonic3"
:biblioteca_fim

REM Alternativa manual para a pasta de GGUF (normalmente desnecessaria).
REM set "SOCIAL_SOUND_MODELS_DIR=D:\IA_MODELS\LLM"

REM Alternativa manual para o modelo de acentos MARK (padrao: biblioteca\Social-Sound\MARK).
REM set "SOCIAL_SOUND_MARK_DIR=D:\IA_MODELS\Social-Sound\MARK"

REM Opcional: forcar CPU para VoxCPM2.
REM set "DEVICE=cpu"
