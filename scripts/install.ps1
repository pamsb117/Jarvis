# Instalador de JARVIS para Windows. Ejecutar desde la carpeta del repo:
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Get-Command py -ErrorAction SilentlyContinue) -and -not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Necesitas Python 3.10 o superior: https://www.python.org/downloads/ (marca 'Add to PATH')" -ForegroundColor Red
    exit 1
}
$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }

Write-Host "Creando entorno virtual..."
& $py -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e .
& .\.venv\Scripts\python.exe -m pip install --no-deps openwakeword==0.6.0

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Creado .env: abrelo y pon tu ANTHROPIC_API_KEY." -ForegroundColor Yellow
}

# Lanzador en el escritorio
$launcher = Join-Path ([Environment]::GetFolderPath("Desktop")) "Jarvis.bat"
"@echo off`r`ncd /d `"$PWD`"`r`n.venv\Scripts\jarvis.exe %*`r`npause" | Set-Content -Encoding ASCII $launcher

Write-Host "`nListo. Abre 'Jarvis' en el escritorio o ejecuta: .venv\Scripts\jarvis" -ForegroundColor Green
