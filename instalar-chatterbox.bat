@echo off
chcp 65001 >nul
setlocal
call "%~dp0config.bat"

echo ==================================================
echo  Social Sound - instalacao opcional Chatterbox Multilingual
echo ==================================================
echo.
echo Codigo e pesos MIT: uso comercial permitido.
echo Cada audio gerado recebe uma marca d'agua inaudivel (Perth) que identifica IA.
echo Use apenas a sua voz ou vozes com autorizacao.
echo https://huggingface.co/ResembleAI/chatterbox
echo.
echo Onde os arquivos ficam:
echo   Ambiente Python ... %~dp0server\.venvs\chatterbox
if defined HF_HUB_CACHE echo   Modelos ........... %HF_HUB_CACHE%
if not defined HF_HUB_CACHE echo   Modelos ........... %USERPROFILE%\.cache\huggingface\hub

if not defined SOCIAL_NEXUS_MODELS_DIR goto biblioteca_ok
if exist "%SOCIAL_NEXUS_MODELS_DIR%" goto biblioteca_ok
echo ERRO: a biblioteca compartilhada nao esta disponivel: %SOCIAL_NEXUS_MODELS_DIR%
if not "%SOCIAL_SOUND_INSTALL_FROM_UI%"=="1" pause
exit /b 1
:biblioteca_ok
cd /d "%~dp0server"
if exist ".venvs\chatterbox\Scripts\python.exe" goto venv_ok
echo.
echo [1/4] Criando ambiente Python separado...
py -3.11 -m venv ".venvs\chatterbox"
if errorlevel 1 goto sem_python
:venv_ok
set "CBX_PY=%~dp0server\.venvs\chatterbox\Scripts\python.exe"

echo.
echo [2/4] Instalando PyTorch CUDA 12.4 e Chatterbox...
"%CBX_PY%" -m pip install --timeout 60 --retries 10 --upgrade pip
if errorlevel 1 goto falha
"%CBX_PY%" -m pip install --timeout 60 --retries 10 "torch==2.6.0" "torchaudio==2.6.0" --index-url https://download.pytorch.org/whl/cu124
if errorlevel 1 goto falha
"%CBX_PY%" -m pip install --timeout 60 --retries 10 "chatterbox-tts==0.1.7"
if errorlevel 1 goto falha
"%CBX_PY%" -m pip check
if errorlevel 1 goto falha

echo.
echo [3/4] Baixando o modelo (aprox. 3,2 GB) para o cache compartilhado...
"%CBX_PY%" "%~dp0server\tts_engines\chatterbox_worker.py" --download
if errorlevel 1 goto falha

echo.
echo [4/4] Verificando instalacao...
"%CBX_PY%" -c "import torch, chatterbox.mtl_tts; print('Chatterbox instalado; CUDA disponivel:', torch.cuda.is_available())"
if errorlevel 1 goto falha

echo.
echo Chatterbox instalado. O ambiente VoxCPM2 nao foi alterado.
echo Reinicie o Social Sound para atualizar o catalogo.
if not "%SOCIAL_SOUND_INSTALL_FROM_UI%"=="1" pause
exit /b 0

:sem_python
echo Python 3.11 nao encontrado. Instale Python 3.11 e tente novamente.
if not "%SOCIAL_SOUND_INSTALL_FROM_UI%"=="1" pause
exit /b 1

:falha
echo.
echo A instalacao do Chatterbox falhou. O VoxCPM2 permanece intacto.
echo Verifique a mensagem acima. Voce pode executar este arquivo novamente.
if not "%SOCIAL_SOUND_INSTALL_FROM_UI%"=="1" pause
exit /b 1
