# Instalador de JARVIS para Windows. Ejecutar desde la carpeta del repo:
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1
$ErrorActionPreference = "Continue"
Set-Location (Split-Path $PSScriptRoot -Parent)

function Fail($msg) {
    Write-Host "`nERROR: $msg" -ForegroundColor Red
    exit 1
}

function Run {
    & $args[0] $args[1..($args.Length - 1)]
    if ($LASTEXITCODE -ne 0) { Fail "Fallo el comando: $($args -join ' ')" }
}

# Las librerias de voz solo funcionan con Python 3.10 a 3.13 (3.12 es la recomendada).
$supported = @("3.12", "3.11", "3.13", "3.10")
$py = $null

if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($v in $supported) {
        & py "-$v" -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { $py = @("py", "-$v"); break }
    }
}
if (-not $py -and (Get-Command python -ErrorAction SilentlyContinue)) {
    $ver = & python -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($supported -contains $ver) { $py = @("python") }
}
if (-not $py) {
    Write-Host "No encuentro Python 3.10-3.13 (las versiones mas nuevas aun no son compatibles)." -ForegroundColor Red
    Write-Host "Instala Python 3.12 con:" -ForegroundColor Yellow
    Write-Host "    winget install Python.Python.3.12"
    Write-Host "Luego cierra esta ventana, abre una nueva y vuelve a ejecutar el instalador."
    exit 1
}

$pyExe = $py[0]
$pyArgs = @($py | Select-Object -Skip 1)
$version = & $pyExe @pyArgs -c "import sys; print(sys.version.split()[0])"
Write-Host "Usando Python $version"

if (Test-Path .venv) {
    Write-Host "Borrando el entorno anterior..."
    Remove-Item -Recurse -Force .venv
}

Write-Host "Creando entorno virtual..."
& $pyExe @pyArgs -m venv .venv
if ($LASTEXITCODE -ne 0) { Fail "No se pudo crear el entorno virtual" }

$venvPy = ".\.venv\Scripts\python.exe"
Run $venvPy -m pip install --upgrade pip
Run $venvPy -m pip install -e .
Run $venvPy -m pip install --no-deps openwakeword==0.6.0

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Creado .env: abrelo y pon tu ANTHROPIC_API_KEY." -ForegroundColor Yellow
}

# Lanzador en el escritorio
$launcher = Join-Path ([Environment]::GetFolderPath("Desktop")) "Jarvis.bat"
"@echo off`r`ncd /d `"$PWD`"`r`n.venv\Scripts\jarvis.exe %*`r`npause" | Set-Content -Encoding ASCII $launcher

Write-Host "`nListo. Abre 'Jarvis' en el escritorio o ejecuta: .venv\Scripts\jarvis" -ForegroundColor Green
