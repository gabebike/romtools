# corre_oficiales.ps1 - RAFAGA DE JUEGO DE LAS PISTAS PARA EXTRAER LOS OFICIALES.
#
# Por que existe: spc_oficiales.lua vuela una pista por corrida (numero en
# pista.txt) y cada corrida dura hasta que llega a F_PARTIDO+18000.  Este
# guion encadena las corridas y archiva los PNG por pista.
#
# Uso:  powershell -File corre_oficiales.ps1 1 0 2     (solo esas)
#       powershell -File corre_oficiales.ps1           (las que falten)
#
# La extraccion de los PNG la hace romtools/exporta_jueces_pistas.py.

$ErrorActionPreference = "Stop"
$carp = "K:\Documents\Mesen2\LuaScriptData\spc_oficiales"
$mesen = "C:\Users\gab3\AppData\Local\Programs\Mesen2\Mesen.exe"
$script = "K:\Documents\Proyecto predeterminado\romtools\spc_oficiales.lua"
$rom = "C:\Users\gab3\AppData\Local\Temp\opencode\smash.sfc"
New-Item -ItemType Directory -Path $carp -Force | Out-Null

if ($args.Count -gt 0) { $kases = $args | ForEach-Object { [int]$_ } }
else { $kases = 0..8 }

# segundos de corrida: la navegacion son ~3050 frames y el partido 18000, o
# sea ~21000 frames; a ~45 fps son ~470 s.  620 deja margen.
$seg = 620

foreach ($k in $kases) {
    $dest = "$carp\p$k"
    if ((Get-ChildItem "$dest\of_k$k`_*.png" -ErrorAction SilentlyContinue).Count -ge 6) {
        Write-Output ("k=" + $k + " ya tenia capturas (" +
            (Get-ChildItem "$dest\of_k$k`_*.png").Count + "), se salta")
        continue
    }

    Get-Process Mesen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force }
    Start-Sleep -Milliseconds 400

    # limpiar TODO menos las carpetas de pistas ya hechas (p0..p8)
    Get-ChildItem $carp -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -notmatch "^p\d$" } | ForEach-Object {
            Remove-Item $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
        }
    Set-Content -Path "$carp\pista.txt" -Value "$k" -NoNewline

    $t0 = Get-Date
    & $mesen --testrunner $script $rom --timeout=$seg | Out-Null
    while ((Get-Date) - $t0 -lt [TimeSpan]::FromSeconds(($seg + 30))) {
        if (-not (Get-Process Mesen -ErrorAction SilentlyContinue)) { break }
        Start-Sleep -Seconds 5
    }
    Get-Process Mesen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.Id -Force }

    $s = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    $movidos = 0
    Get-ChildItem $carp -File | ForEach-Object {
        if ($_.Name -match "^of_k$k`_" -or $_.Name -match "resumen_k$k" -or
            $_.Name -in @("diario.txt")) {
            Move-Item $_.FullName (Join-Path $dest $_.Name) -Force
            $movidos++
        }
    }
    $png = (Get-ChildItem "$dest\of_k$k`_*.png" -ErrorAction SilentlyContinue).Count
    $res = Test-Path "$dest\resumen_k$k.txt"
    Write-Output ("k=" + $k + "  " + $s + " s  ficheros=" + $movidos +
        "  capturas=" + $png + "  resumen=" + $res)
}
Write-Output "RAFAGA TERMINADA"
