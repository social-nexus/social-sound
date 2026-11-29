@echo off
chcp 65001 >nul
title Social Nexus - Biblioteca de modelos
REM Escolhe ou troca a pasta (o SSD) onde ficam os modelos do Social Sound e do Social Music Beat.
REM Especificacao: docs\ARMAZENAMENTO.md
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0helper\storage_manager.ps1" -App social-sound %*
set "STORAGE_EXIT=%ERRORLEVEL%"
if "%STORAGE_EXIT%"=="0" goto fim
echo.
if "%STORAGE_EXIT%"=="2" echo Configuracao cancelada. Nada foi alterado.
if not "%STORAGE_EXIT%"=="2" echo A configuracao nao foi concluida. Os arquivos originais foram preservados.
:fim
echo.
if not "%SOCIAL_SOUND_STORAGE_NO_PAUSE%"=="1" pause
exit /b %STORAGE_EXIT%
