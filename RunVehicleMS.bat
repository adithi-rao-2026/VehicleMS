@'
@echo off
cd /d "%~dp0"
start /min cmd /c "call .venv\Scripts\activate.bat && uvicorn main:app --port 8001"
timeout /t 5 /nobreak >nul
start http://127.0.0.1:8001
'@ | Out-File -FilePath "RunVehicleMS.bat" -Encoding ascii