@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "VENV=.venv-build"
set "PY=%VENV%\Scripts\python.exe"
if exist "%PY%" goto check
python -c "import sys; assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32" >nul 2>&1
if errorlevel 1 (
    py -3.12 -m venv "%VENV%" || exit /b 1
) else (
    python -m venv "%VENV%" || exit /b 1
)
:check
"%PY%" -c "import sys,platform; assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32 and platform.machine().upper()=='AMD64', 'Need Python 3.12 x64 in .venv-build'" || exit /b 1
"%PY%" -m pip install --disable-pip-version-check -r requirements-build.txt || exit /b 1
"%PY%" package_windows.py %*
exit /b %errorlevel%
