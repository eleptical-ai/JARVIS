@echo off
setlocal
title JARVIS - Free Local AI

where ollama >nul 2>nul
if errorlevel 1 (
  echo Ollama is not installed.
  echo Install it from https://ollama.com/download/windows and reopen this script.
  pause
  exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed or is not on PATH.
  echo Install Python 3.12+ from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)

echo.
echo JARVIS local AI mode uses Ollama on this PC. No paid model API is required.
echo First, in another terminal, download a model with: ollama pull qwen2.5:3b
echo Ensure Ollama is running, then continue.
echo.
set /p READY=Have you installed Ollama and downloaded qwen2.5:3b? (Y/N):
if /I not "%READY%"=="Y" exit /b 0

rem Create a fresh, cryptographically random token each launch. Never commit a token.
for /f "delims=" %%T in ('python -c "import secrets; print(secrets.token_urlsafe(32))"') do set "JARVIS_API_TOKEN=%%T"
if not defined JARVIS_API_TOKEN (
  echo Failed to generate a secure JARVIS API token. Check Python and try again.
  pause
  exit /b 1
)
set "AI_PROVIDER=openai_compatible"
set "AI_API_KEY=ollama-local-no-billing"
set "AI_BASE_URL=http://127.0.0.1:11434/v1"
set "AI_MODEL=qwen2.5:3b"
set "HOST=127.0.0.1"
set "PORT=8080"
set "CORS_ALLOWED_ORIGINS=http://127.0.0.1:8080"
set "JARVIS_PUBLIC_CHAT=false"

echo.
echo A fresh local API token has been generated for this session.
echo Copy it into the API token field in the JARVIS page when using protected tools.
echo Do not share the token. It will change when you restart this launcher.
echo Local API token: %JARVIS_API_TOKEN%
echo.
echo Starting JARVIS at http://127.0.0.1:8080
echo Keep this terminal open. This server is bound to localhost only.
python jarvis_cloud.py
pause
