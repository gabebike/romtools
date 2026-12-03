# anim_jug.ps1 - LANZA LA SONDA DE ANIMACIONES Y ESPERA A listo.txt.
#
# Por que existe: la corrida dura varios minutos y hay que ir viendo el
# progreso sin bloquear.  Copia el patron de volcar_pistas.ps1, pero con
# Start-Process (no bloquea) y vigilando listo.txt en vez de un tiempo fijo.
#
# Uso:  powershell -File anim_jug.ps1
# Salida: progreso cada 5 s; termina al ver listo.txt o al agotar el timeout.

$ErrorActionPreference = "Stop"
$carp = "R:\Documents\Mesen2\LuaScriptData\anim_jug"
$mesen = "C:\Users\gab3\AppData\Local\Programs\Mesen2\Mesen.exe"
$script = "R:\Documents\Proyecto predeterminado\romtools\anim_jug.lua"
$rom = "C:\Users\gab3\AppData\Local\Temp\opencode\smash.sfc"
$timeout = 1100

# la corrida anterior se CONSERVA como anim_jug_v1 (volcaba tipo 1: sirve para
# medir si testrunner es determinista entre corridas comparando PNGs)
$v1 = "R:\Documents\Mesen2\LuaScriptData\anim_jug_v1"
if (Test-Path $carp) {
    if (Test-Path $v1) { Remove-Item $v1 -Recurse -Force }
    Move-Item $carp $v1 -Force
}
New-Item -ItemType Directory -Path $carp -Force | Out-Null

Get-Process Mesen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force }
Start-Sleep -Milliseconds 400

$t0 = Get-Date
# OJO: Start-Process NO comilla solo los argumentos con espacios (el camino
# "Proyecto predeterminado" se partia en dos y Mesen no encontraba el script;
# medido: 200 s sin arrancado.txt).  Van entre comillas literales.
Start-Process -FilePath $mesen -ArgumentList @("--testrunner", "`"$script`"", "`"$rom`"", "--timeout=$timeout") | Out-Null
Write-Output "lanzado: timeout=$timeout s  script=$script"

$ult = -1
while ($true) {
    Start-Sleep -Seconds 5
    $s = ((Get-Date) - $t0).TotalSeconds
    if (Test-Path "$carp\listo.txt") {
        Write-Output "LISTO tras $([math]::Round($s)) s"
        Get-Content "$carp\listo.txt"
        break
    }
    if (-not (Get-Process Mesen -ErrorAction SilentlyContinue)) {
        Write-Output "Mesen termino a los $([math]::Round($s)) s"
        break
    }
    if ($s -gt $timeout + 60) {
        Write-Output "timeout del guion ($([math]::Round($s)) s): se mata Mesen"
        Get-Process Mesen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force }
        break
    }
    $n = (Get-ChildItem $carp -Filter "f*.png" -ErrorAction SilentlyContinue).Count
    if ($n -ne $ult) {
        $ult = $n
        Write-Output "  $([math]::Round($s)) s: $n capturas"
        if (Test-Path "$carp\diario.txt") {
            Select-String -Path "$carp\diario.txt" -Pattern "VRAM CAMBIO|PARTIDO|FALLIDO" |
                Select-Object -Last 3 | ForEach-Object { "    " + $_.Line }
        }
    }
}
Write-Output "fin"
