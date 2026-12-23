@echo off
setlocal
cd /d "%~dp0"
echo === Menjalankan Pipeline Big Data Top-5 Liga Eropa ===
python "%~dp0pipeline.py" %*
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Pipeline gagal dengan kode keluar %ERRORLEVEL%.
    exit /b %ERRORLEVEL%
)
echo.
echo Selesai! Buka outputs\EPL_Analytics_Dashboard.html untuk melihat dashboard interaktif.
endlocal
