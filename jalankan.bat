@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Menyiapkan Tsumii untuk pertama kali...
  py -3 -m venv .venv || goto gagal
  .venv\Scripts\python -m pip install -q -r requirements.txt || goto gagal
)
start "" /b cmd /c "timeout /t 2 /nobreak >nul & start "" msedge --user-data-dir="%cd%\.profil-edge" --no-first-run --no-default-browser-check --app=http://127.0.0.1:8765/"
.venv\Scripts\python -m saga.server
goto :eof
:gagal
echo Gagal menyiapkan. Pastikan Python 3.12 atau lebih baru sudah terpasang.
pause
