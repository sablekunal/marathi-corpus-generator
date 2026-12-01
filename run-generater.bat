@echo off
setlocal
cd /d "%~dp0"

if "%NVIDIA_API_KEY%"=="" (
    if exist ".env" (
        for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
            if "%%A"=="NVIDIA_API_KEY" set "NVIDIA_API_KEY=%%B"
        )
    )
)

if "%NVIDIA_API_KEY%"=="" (
    echo [ERROR] NVIDIA_API_KEY is not set.
    echo Set NVIDIA_API_KEY in your environment or create a .env file with:
    echo   NVIDIA_API_KEY=nvapi-...
    exit /b 1
)

set "NUM_SUBMISSIONS=150"
set "MAX_DURATION_SECONDS=1800"
set "MAX_WORKERS=8"
set "MIN_DELAY_SECONDS=15"
set "MAX_DELAY_SECONDS=35"

echo Starting Marathi Corpus Generator (~30 mins, up to 150 submissions)...
python generate_and_submit.py
set "EXIT_CODE=%ERRORLEVEL%"
echo Finished with exit code %EXIT_CODE%.
exit /b %EXIT_CODE%
