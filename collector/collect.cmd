@echo off
setlocal
cd /d "%~dp0.."
if not exist "collector\local\input.xlsx" (
  python -m collector.batch --template "collector\local\input.xlsx"
  echo Fill collector\local\input.xlsx, save, close and run again.
) else (
  python -m collector.batch --input "collector\local\input.xlsx" --out "collector\local\batch"
)
pause
