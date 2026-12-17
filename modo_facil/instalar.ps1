# Prepara una PC con Windows para crear videos. Se puede ejecutar varias veces: solo hace lo que falta.
param([switch]$Comprobar)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$base = Split-Path -Parent $PSScriptRoot
$motor = Join-Path $base 'MoneyPrinterTurbo'
$python = Join-Path $motor '.venv\Scripts\python.exe'
$listo = Join-Path $motor '.venv\instalacion-completa.txt'
# Versión exacta con la que se probó la aplicación
$version = '0e8c80f92707f8ec421909db6c77ec52fd293006'

function Update-Ruta {
    # Un programa recién instalado no aparece en esta ventana hasta volver a leer la ruta
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Find-Python {
    $rutas = @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "$env:ProgramFiles\Python312\python.exe")
    foreach ($r in $rutas) { if (Test-Path $r) { return $r } }
    return $null
}
function Test-Programa($nombre) { return [bool](Get-Command $nombre -ErrorAction SilentlyContinue) }
function Test-Librerias {
    if (-not (Test-Path $python)) { return $false }
    if (Test-Path $listo) { return $true }
    & $python -c "import importlib.util as u, sys; sys.exit(any(u.find_spec(m) is None for m in ('streamlit', 'faster_whisper', 'websockets', 'requests', 'numpy', 'loguru')))"
    return $LASTEXITCODE -eq 0
}
function Test-Navegador {
    foreach ($r in "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Google\Chrome\Application\chrome.exe") { if (Test-Path $r) { return $true } }
    return $false
}
function Show-Estado($nombre, $bien, $nota) {
    if ($bien) { Write-Host "  [listo] $nombre" -ForegroundColor Green } else { Write-Host "  [falta] $nombre - $nota" -ForegroundColor Yellow }
}
function Install-Programa($id, $nombre) {
    if (-not (Test-Programa 'winget')) { throw "Falta $nombre y esta PC no tiene winget. Instala 'Instalador de aplicación' desde Microsoft Store y vuelve a intentar." }
    Write-Host "Instalando $nombre..."
    winget install --id $id --exact --source winget --scope user
    Update-Ruta
}

try {
    Write-Host "`nRevisando esta PC...`n"
    $faltaPython = -not (Find-Python); $faltaFfmpeg = -not (Test-Programa 'ffmpeg')
    $faltaMotor = -not (Test-Path (Join-Path $motor 'requirements.txt')); $faltaLibrerias = -not (Test-Librerias)
    Show-Estado 'Python 3.12' (-not $faltaPython) 'el lenguaje en que está hecha la aplicación'
    Show-Estado 'FFmpeg' (-not $faltaFfmpeg) 'une la imagen y el sonido'
    Show-Estado 'MoneyPrinterTurbo' (-not $faltaMotor) 'proyecto libre que usamos como base'
    Show-Estado 'Librerías de Python' (-not $faltaLibrerias) 'descarga grande, puede demorar varios minutos'
    Show-Estado 'Microsoft Edge o Chrome' (Test-Navegador) 'instálalo tú; dibuja las animaciones'
    Show-Estado 'Claude Code (opcional)' (Test-Programa 'claude') 'sin él, los videos salen solo con plantillas'

    if ($Comprobar) { Write-Host "`nSolo era una revisión: no se instaló nada."; exit 0 }
    if ($faltaPython -or $faltaFfmpeg -or $faltaMotor -or $faltaLibrerias) {
        if ((Read-Host "`n¿Instalar lo que falta? Escribe S y presiona Enter") -notmatch '^[sS]') { Write-Host 'No se instaló nada.'; exit 0 }
        if ($faltaPython) { Install-Programa 'Python.Python.3.12' 'Python 3.12'; if (-not (Find-Python)) { throw 'No se pudo instalar Python 3.12.' } }
        if ($faltaFfmpeg) { Install-Programa 'Gyan.FFmpeg' 'FFmpeg'; if (-not (Test-Programa 'ffmpeg')) { throw 'No se encuentra FFmpeg. Reinicia la PC y abre Instalar.bat otra vez.' } }
        if ($faltaMotor) {
            if (Test-Path $motor) { throw "La carpeta $motor existe, pero está incompleta. Cámbiale el nombre y vuelve a intentar." }
            Write-Host 'Descargando MoneyPrinterTurbo...'
            $zip = Join-Path $env:TEMP "mpt-$version.zip"
            Invoke-WebRequest "https://github.com/harry0703/MoneyPrinterTurbo/archive/$version.zip" -OutFile $zip -UseBasicParsing
            Expand-Archive $zip $base -Force
            Rename-Item (Join-Path $base "MoneyPrinterTurbo-$version") 'MoneyPrinterTurbo'
            Remove-Item $zip
        }
        if ($faltaLibrerias) {
            if (-not (Test-Path $python)) { & (Find-Python) -m venv (Join-Path $motor '.venv'); if ($LASTEXITCODE) { throw 'No se pudo preparar Python.' } }
            Write-Host 'Instalando las librerías...'
            & $python -m pip install --disable-pip-version-check -r (Join-Path $motor 'requirements.txt')
            if ($LASTEXITCODE) { throw 'No se pudieron instalar las librerías. Revisa tu internet y abre Instalar.bat otra vez: continuará donde quedó.' }
            Set-Content $listo $version
        }
    }
    Write-Host "`nTodo listo. Ahora:" -ForegroundColor Green
    Write-Host '  1. Abre "Crear Video.bat" y guarda tus claves gratuitas.'
    Write-Host '  2. Abre "Encender Bot.bat" para pedir videos desde el celular.'
    exit 0
} catch {
    Write-Host "`nNo se pudo terminar: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
