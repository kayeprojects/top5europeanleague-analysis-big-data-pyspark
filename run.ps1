# Skrip PowerShell sekali klik untuk menjalankan pipeline Big Data Top-5 Liga Eropa
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== Menjalankan Pipeline Big Data Top-5 Liga Eropa ===" -ForegroundColor Cyan
python "$PSScriptRoot\pipeline.py" @args

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nSelesai! Buka outputs\EPL_Analytics_Dashboard.html untuk melihat dashboard interaktif." -ForegroundColor Green
}
