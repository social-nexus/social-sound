@echo off
REM Liga o servidor sem janela. Usado pelo "Social Sound.exe" (pasta desktop).
REM Sem blocos com parenteses: os caminhos podem conter "(" ou ")".
chcp 65001 >nul
call "%~dp0..\config.bat"
if not defined SOCIAL_NEXUS_MODELS_DIR goto biblioteca_ok
if exist "%SOCIAL_NEXUS_MODELS_DIR%" goto biblioteca_ok
echo ERRO: a biblioteca de modelos nao esta disponivel: %SOCIAL_NEXUS_MODELS_DIR%
echo Conecte o SSD configurado ou execute configurar_armazenamento.bat para escolher outra pasta.
exit /b 3
:biblioteca_ok
cd /d "%~dp0..\server"
"%CD%\.venv\Scripts\python.exe" -u "%CD%\server.py"
