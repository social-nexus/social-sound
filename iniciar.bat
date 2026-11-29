@echo off
chcp 65001 >nul
call "%~dp0config.bat"
if not defined SOCIAL_NEXUS_MODELS_DIR goto biblioteca_ok
if exist "%SOCIAL_NEXUS_MODELS_DIR%" goto biblioteca_ok
echo.
echo ERRO: A biblioteca de modelos nao esta disponivel:
echo %SOCIAL_NEXUS_MODELS_DIR%
echo Conecte o SSD configurado ou execute configurar_armazenamento.bat para escolher outra pasta.
pause
exit /b 1
:biblioteca_ok
if not defined SOCIAL_NEXUS_MODELS_DIR echo Dica: execute configurar_armazenamento.bat para guardar os modelos num SSD de sua escolha.
echo Ligando o Social Sound... (a primeira vez demora um pouco)
REM Servidor local principal (voz, roteiro, dialogo e legendas)
cd /d "%~dp0server"
start "Social Sound - servidor" /min "%~dp0server\.venv\Scripts\python.exe" "%~dp0server\server.py"
:espera_ini
set /a n=0
:espera
timeout /t 2 /nobreak >nul
curl -s http://localhost:8000/voices | findstr /c:"presets" >nul
if not errorlevel 1 goto abrir
set /a n+=1
if %n% LSS 60 goto espera
echo.
echo ERRO: O servidor do Social Sound nao respondeu apos 120 segundos.
echo Verifique a instalacao e tente executar instalar.bat novamente.
echo Se o problema continuar, procure mensagens de erro na janela do servidor.
pause
exit /b 1
:abrir
start "" msedge --app=http://localhost:8000/estudio/ --window-size=1400,900
exit /b 0
