# fisica.ps1 - lanza fisica.lua (RAM+OAM+CGRAM+scroll) y espera listo.txt.
#
# Uso:  powershell -File fisica.ps1
# Salida: progreso; termina al ver listo.txt o al agotar el timeout.

$ErrorActionPreference = "Stop"
$carp = "R:\Documents\Mesen2\LuaScriptData\fisica"
$mesen = "C:\Users\gab3\AppData\Local\Programs\Mesen2\Mesen.exe"
$script = "R:\Documents\Proyecto predeterminado\romtools\fisica.lua"
$rom = "C:\Users\gab3\AppData\Local\Temp\opencode\smash.sfc"
$timeout = 1200

if (Test-Path $carp) { Remove-Item $carp -Recurse -Force }
New-Item -ItemType Directory -Path $carp -Force | Out-Null

Get-Process Mesen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force }
Start-Sleep -Milliseconds 400

$t0 = Get-Date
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
        Write-Output "Mesen termino a los $([math]::Round($s)) s (sin listo.txt)"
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
        Write-Output "  $([math]::Round($s)) s: $n png"
    }
}
Write-Output "fin"
