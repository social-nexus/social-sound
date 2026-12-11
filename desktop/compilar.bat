@echo off
REM Gera o "Social Sound.exe" na pasta principal. Precisa do Rust (https://rustup.rs) e das
REM ferramentas C++ do Visual Studio. So quem desenvolve precisa rodar isto.
cd /d "%~dp0"
cargo build --release
if errorlevel 1 exit /b 1
copy /y "target\release\social-sound.exe" "..\Social Sound.exe" >nul
if errorlevel 1 exit /b 1
echo Pronto: "Social Sound.exe" criado na pasta principal.
