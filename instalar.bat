@echo off
chcp 65001 >nul
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
call "%~dp0config.bat"
echo ==================================================
echo  Social Sound - instalacao completa
echo  (motor de voz, aba Roteiro e aba Legendas)
echo ==================================================

echo.
echo [0/6] Biblioteca de modelos (pasta onde ficam os pesos de IA)...
if not defined SOCIAL_NEXUS_MODELS_DIR goto configurar_armazenamento
if not exist "%SOCIAL_NEXUS_MODELS_DIR%" goto armazenamento_indisponivel
REM A biblioteca ja existe (talvez criada pelo Social Music Beat): traz para ela
REM caches antigos que ainda estejam fora e confere a configuracao.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0helper\storage_manager.ps1" -App social-sound -Root "%SOCIAL_NEXUS_MODELS_DIR%"
if errorlevel 2 goto cancelado_armazenamento
if errorlevel 1 goto falha_armazenamento
goto armazenamento_pronto

:configurar_armazenamento
echo Vamos escolher onde os modelos de IA serao guardados.
echo Se o computador tem mais de um SSD, escolha o que voce quer usar para os modelos.
echo O Social Music Beat, se instalado, usa a mesma pasta e nao baixa de novo o que ja estiver la.
set "SOCIAL_SOUND_STORAGE_NO_PAUSE=1"
call "%~dp0configurar_armazenamento.bat"
set "STORAGE_EXIT=%ERRORLEVEL%"
set "SOCIAL_SOUND_STORAGE_NO_PAUSE="
if "%STORAGE_EXIT%"=="2" goto cancelado_armazenamento
if not "%STORAGE_EXIT%"=="0" goto falha_armazenamento

:armazenamento_pronto
call "%~dp0config.bat"
if not defined SOCIAL_NEXUS_MODELS_DIR goto falha_armazenamento
if not exist "%SOCIAL_NEXUS_MODELS_DIR%" goto falha_armazenamento
echo.
echo Destino dos modelos:
echo   Biblioteca .......... %SOCIAL_NEXUS_MODELS_DIR%
echo   Modelos GGUF ........ %SOCIAL_SOUND_MODELS_DIR%
echo   Hugging Face ........ %HF_HOME%
echo   PyTorch ............. %TORCH_HOME%
echo   Supertonic 3 ........ %SUPERTONIC_CACHE_DIR%
echo   MARK (acentos) ...... %SOCIAL_NEXUS_MODELS_DIR%\Social-Sound\MARK
cd /d "%~dp0server"

echo.
echo [1/6] Criando o ambiente Python 3.11...
py -3.11 -m venv .venv
if errorlevel 1 goto sem_python
if not exist ".venv\Scripts\python.exe" goto sem_python
call .venv\Scripts\activate
python -m pip install --upgrade pip
if errorlevel 1 goto falha

echo.
echo [2/6] Instalando o motor de voz (PyTorch e VoxCPM, varios GB)...
python -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124
if errorlevel 1 goto falha
python -m pip install voxcpm fastapi "uvicorn[standard]" python-multipart soundfile httpx "keyring>=25.5,<26"
if errorlevel 1 goto falha
python -m pip check
if errorlevel 1 goto falha

echo.
echo [3/6] Instalando os complementos das abas Roteiro e Legendas...
python -m pip install onnxruntime num2words faster-whisper
if errorlevel 1 echo AVISO: nao consegui instalar algum complemento. As abas Roteiro e Legendas podem ficar limitadas. Rode este instalar.bat de novo mais tarde.
python -m pip check
if errorlevel 1 echo AVISO: foram encontrados conflitos nas dependencias opcionais. Consulte a mensagem acima.

echo.
echo [4/6] Baixando o modelo de voz VoxCPM2 (varios GB, pode demorar)...
python -c "from huggingface_hub import snapshot_download; snapshot_download('openbmb/VoxCPM2')"
if errorlevel 1 echo AVISO: o modelo de voz nao terminou de baixar. Ele sera baixado na primeira narracao, ou rode este instalar.bat de novo.

echo.
echo [5/6] Baixando o modelo de acentos da aba Roteiro (cerca de 42 MB)...
python -c "import roteiro; roteiro._baixar(); e=roteiro.DOWNLOAD['erro']; print(('AVISO: ' + e + '. A aba Roteiro usara o dicionario de reserva; voce pode tentar baixar novamente dentro da aba.') if e else 'Modelo de acentos baixado com sucesso.')"


echo.
echo [6/6] Baixando o modelo Whisper base da aba Legendas (cerca de 150 MB)...
python -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8'); print('Whisper base ok')"
if errorlevel 1 echo AVISO: o modelo Whisper sera baixado no primeiro uso do modo Preciso.

echo.
echo Pronto! Agora use o iniciar.bat
pause
exit /b 0

:armazenamento_indisponivel
echo.
echo A biblioteca de modelos configurada nao esta acessivel: %SOCIAL_NEXUS_MODELS_DIR%
echo Conecte o SSD e rode o instalar.bat de novo, ou execute configurar_armazenamento.bat para escolher outra pasta.
echo Nada sera baixado no disco do Windows por conta propria.
pause
exit /b 1

:cancelado_armazenamento
echo.
echo A escolha da pasta de modelos foi cancelada. Nada foi instalado nem movido.
pause
exit /b 1

:falha_armazenamento
echo.
echo Nao foi possivel preparar a biblioteca de modelos. Leia a mensagem acima.
echo Os arquivos originais foram preservados. Rode o instalar.bat de novo depois de corrigir.
pause
exit /b 1

:sem_python
echo.
echo Python 3.11 nao encontrado. Instale em python.org e marque "Add python.exe to PATH". Depois rode este instalar.bat de novo.
pause
exit /b 1

:falha
echo.
echo A instalacao falhou. Leia a mensagem acima e tente de novo.
pause
exit /b 1
