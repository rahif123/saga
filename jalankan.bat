@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Menyiapkan Tsumii untuk pertama kali...
  py -3 -m venv .venv || goto gagal
  .venv\Scripts\python -m pip install -q -r requirements.txt || goto gagal
)
start "" .venv\Scripts\pythonw.exe -m saga.server
goto :eof
:gagal
echo Gagal menyiapkan. Pastikan Python 3.12 atau lebih baru sudah terpasang.
pause
