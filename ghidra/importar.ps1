# Importa la ROM de Smash Tennis en Ghidra (loader SNES de ghidra-snes),
# corre el analisis automatico y exporta funciones/simbolos/llamadas/cadenas.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File romtools\ghidra\importar.ps1
#   powershell ... -File importar.ps1 -Reimportar   (borra el proyecto y vuelve a empezar)
#
# Requiere: GHIDRA_INSTALL_DIR apuntando a la instalacion de Ghidra con la
# extension ghidra-snes instalada, y un JDK 21 en el PATH o en JAVA_HOME.
#
# Nota importante: analyzeHeadless.bat se rompe con rutas que tienen espacios
# ("Proyecto predeterminado"), asi que el proyecto, la copia de la ROM y la
# salida viven en %LOCALAPPDATA%\ghidra_smash.  Los CSV se copian al final a
# romtools\ghidra\salida, que es lo que leen las demas herramientas.

param(
    [string]$Rom      = "R:\win\Smash Tennis (Europe).sfc",
    [string]$Repo     = "R:\Documents\Proyecto predeterminado",
    [switch]$Reimportar
)

$ErrorActionPreference = "Stop"

$G = $env:GHIDRA_INSTALL_DIR
if (-not $G) {
    $G = "C:\herramientas\ghidra_12.1.4_PUBLIC"
    $env:GHIDRA_INSTALL_DIR = $G
}
if (-not (Test-Path "$G\support\analyzeHeadless.bat")) {
    throw "No encuentro analyzeHeadless.bat en $G\support"
}
if (-not (Test-Path $Rom)) {
    throw "No encuentro la ROM en $Rom"
}

$ext = Join-Path $G "Ghidra\Extensions\ghidra-snes"
if (-not (Test-Path $ext)) {
    throw "Falta la extension ghidra-snes en $ext"
}

$scripts = Join-Path $PSScriptRoot "scripts"
if (-not (Test-Path $scripts)) {
    throw "No encuentro $scripts"
}

# Rutas sin espacios (ver nota de arriba).
$Base     = Join-Path $env:LOCALAPPDATA "ghidra_smash"
$RomLocal = Join-Path $Base "rom\smash_eu.sfc"
$Proyecto = Join-Path $Base "proyecto"
$Tmp      = Join-Path $Base "salida"
$Salida   = Join-Path $Repo "romtools\ghidra\salida"

New-Item -ItemType Directory -Force -Path (Split-Path $RomLocal) | Out-Null
New-Item -ItemType Directory -Force -Path $Proyecto | Out-Null
New-Item -ItemType Directory -Force -Path $Tmp | Out-Null
New-Item -ItemType Directory -Force -Path $Salida | Out-Null

if ($Reimportar) {
    Get-ChildItem $Proyecto -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
    Get-ChildItem $Tmp -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
}

Copy-Item $Rom $RomLocal -Force
Get-ChildItem $Tmp -Filter *.csv -ErrorAction SilentlyContinue | Remove-Item -Force

# Las semillas tambien van a la ruta sin espacios: analyzeHeadless parte los
# argumentos por espacios y "Proyecto predeterminado" rompe el -postScript.
$Semillas = Join-Path $Repo "romtools\ghidra\semillas.txt"
if (-not (Test-Path $Semillas)) {
    throw "No encuentro las semillas en $Semillas"
}
Copy-Item $Semillas (Join-Path $Base "semillas.txt") -Force

$log = Join-Path $Salida "importar.log"
"== $(Get-Date -Format o) ==" | Out-File -FilePath $log -Encoding utf8
"ROM      : $Rom"      | Out-File -FilePath $log -Append -Encoding utf8
"Proyecto : $Proyecto" | Out-File -FilePath $log -Append -Encoding utf8
"Salida   : $Tmp"      | Out-File -FilePath $log -Append -Encoding utf8
"Ghidra   : $G"        | Out-File -FilePath $log -Append -Encoding utf8

# -loader SnesRomLoader: detecta LoROM/HiROM y mapea la ROM al espacio de 24
# bits (LoROM: 80-FF:8000-FFFF), que es el mismo que usan las sondas de Mesen.
# -noanalysis: el analisis automatico aborta en ConstantPropagationAnalyzer
# (ver REA_GHIDRA.md); el desensamblado lo hace DesensamblarSnes.java.
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& "$G\support\analyzeHeadless.bat" `
    $Proyecto "smash_snes" `
    -import $RomLocal `
    -loader SnesRomLoader `
    -overwrite `
    -noanalysis `
    -analysisTimeoutPerFile 2400 `
    -scriptPath $scripts `
    -postScript DesensamblarSnes.java (Join-Path $Base "semillas.txt") `
    -postScript ExportarSnes.java $Tmp 2>&1 |
    Tee-Object -FilePath $log -Append
$codigo = $LASTEXITCODE
$sw.Stop()

"exit=$codigo  segundos=$([math]::Round($sw.Elapsed.TotalSeconds,1))" |
    Out-File -FilePath $log -Append -Encoding utf8

if ($codigo -ne 0) {
    throw "analyzeHeadless termino con $codigo (ver $log)"
}

Get-ChildItem $Tmp -Filter *.csv | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $Salida $_.Name) -Force
    $n = (Get-Content $_.FullName | Measure-Object -Line).Lines
    Write-Output ("{0,-16} {1,8} lineas" -f $_.Name, $n)
}
Copy-Item (Join-Path $Tmp "resumen.txt") (Join-Path $Salida "resumen.txt") -Force -ErrorAction SilentlyContinue
Write-Output "OK: ver $log"
