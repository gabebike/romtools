# volcar_pistas.ps1 - VUELCA LAS NUEVE PISTAS CONSECUTIVAMENTE.
#
# Por que existe: spc_pistas.lua vuela una sola pista por corrida (el numero
# de pista lo lee de pista.txt), y una corrida tarda unos 260 s.  Este
# guion las hace todas las que falten sin tener que estar pendiente.
#
# Uso:  powershell -File volcar_pistas.ps1 1 2 3     (solo esas)
#       powershell -File volcar_pistas.ps1           (las que falten)

$ErrorActionPreference = "Stop"
$carp = "K:\Documents\Mesen2\LuaScriptData\spc_pistas"
$mesen = "C:\Users\gab3\AppData\Local\Programs\Mesen2\Mesen.exe"
$script = "K:\Documents\Proyecto predeterminado\romtools\spc_pistas.lua"
$rom = "C:\Users\gab3\AppData\Local\Temp\opencode\smash.sfc"

if ($args.Count -gt 0) { $kases = $args | ForEach-Object { [int]$_ } }
else { $kases = 1..8 }

foreach ($k in $kases) {
    $dest = "$carp\p$k"
    if ((Test-Path "$dest\vram_k$k.bin") -and (Test-Path "$dest\cgram_k$k.bin")) {
        Write-Output ("k=" + $k + " ya estaba volcada, se salta")
        continue
    }

    Get-Process Mesen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force }
    Start-Sleep -Milliseconds 400

    # limpiar TODO menos las carpetas de pistas ya volcadas (p0..p8)
    Get-ChildItem $carp | Where-Object { $_.Name -notmatch "^p\d$" } | ForEach-Object {
        Remove-Item $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
    }
    Set-Content -Path "$carp\pista.txt" -Value "$k" -NoNewline

    $t0 = Get-Date
    & $mesen --testrunner $script $rom --timeout=340 | Out-Null
    while ((Get-Date) - $t0 -lt [TimeSpan]::FromSeconds(360)) {
        if (-not (Get-Process Mesen -ErrorAction SilentlyContinue)) { break }
        Start-Sleep -Seconds 5
    }
    Get-Process Mesen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force }

    $s = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    $movidos = 0
    Get-ChildItem $carp -File | ForEach-Object {
        if ($_.Name -match "_k$k" -or $_.Name -in @("diario.txt", "cabecera.txt")) {
            Move-Item $_.FullName (Join-Path $dest $_.Name) -Force
            $movidos++
        }
    }
    $vram = Test-Path "$dest\vram_k$k.bin"
    $cgram = Test-Path "$dest\cgram_k$k.bin"
    Write-Output ("k=" + $k + "  " + $s + " s  ficheros=" + $movidos +
        "  vram=" + $vram + "  cgram=" + $cgram)
}
Write-Output "TODAS LAS PISTAS VOLCADAS"
