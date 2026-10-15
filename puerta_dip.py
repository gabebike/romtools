#!/usr/bin/env python3
# puerta_dip.py - LA PUERTA DEL BARRIDO DE ARRANQUE (§17 de HALLAZGOS.md).
#
# Comprueba dos cosas con capturas del clon contra frames del ROM:
#
#   1. QUE EL DIP SIGUE LA TABLA MEDIDA.  Se captura el frame del PASO N de
#      fisica (no de render: ver Main.gd) y se coteja contra el frame
#      1034+N de m7probe (alineacion empirica confirmada en cuatro puntos,
#      ver §17) en la VENTANA DEL MURO, que es la zona sin sprites ni HUD
#      y por eso se puede cotejar EXACTA.  En los cuatro puntos la
#      coincidencia tiene que ser del 100,0 %, y ademas tiene que haber
#      pico: el frame +-2 tiene que puntuar menos que el esperado.
#
#   2. QUE EL CORTE CAE EN (1,0).  El paso 186 es el frame del corte
#      (panos.csv 1220 = (1,0)); se coteja imagen completa contra t01220 y
#      se pide un minimo.  Las diferencias que quedan son sprites/HUD/
#      estado de partido (nuestro partido y el del modo atraccion no son
#      el mismo), no geometria.
#
# Y de paso relevo la puerta historica del frame 400 (--sinpaneo --sinhud
# contra orig400), para que esta sola pase.
#
# OJO: las capturas se hacen VENTANADAS, porque en headless
# get_viewport().get_texture().get_image() devuelve null (el driver dummy
# no tiene framebuffer).  Se abre una ventana del juego unos segundos por
# captura; con --fixed-fps=60 el pacing del paso de fisica es fijo.
#
# Uso:  python puerta_dip.py
# Salida: TODO CORRECTO (exit 0) o el primer fallo con su detalle (exit 1).

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
PROY = AQUI.parent / "smash-tennis-godot"
M7 = Path(r"K:\Documents\Mesen2\LuaScriptData\m7probe")
GODOT = Path(os.environ.get(
    "GODOT_EXE",
    r"C:\Users\gab3\AppData\Local\Microsoft\WinGet\Packages"
    r"\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\Godot_v4.7.2-stable_win64.exe"))
TMP = Path(tempfile.gettempdir()) / "puerta_dip"

# paso, frame de m7probe esperado, ventana de filas del muro.  La ventana
# empieza un par de filas dentro del arte (mundo 303+) y acaba en 223.
PASOS = [
    (48, 1082, (145, 224)),    # suelo del barrido
    (60, 1094, (158, 224)),    # suelo, dx=-127
    (150, 1184, (183, 224)),   # recuperacion
    (185, 1219, (187, 224)),   # ultimo paso de la tabla
]
CORTE = (186, 1220, 0.78)
HISTORICA = (400, 0.97)


def capturar(paso: int, extra: list[str]) -> Path:
    """Lanza el clon y guarda el frame del PASO dado. Devuelve el PNG 256x224."""
    TMP.mkdir(parents=True, exist_ok=True)
    crudo = TMP / f"dip{paso}.png"
    salida = TMP / f"dip{paso}_256.png"
    crudo.unlink(missing_ok=True)
    salida.unlink(missing_ok=True)
    args = [str(GODOT), "--fixed-fps=60", "--path", str(PROY), "--",
            f"--captura={paso}:{crudo}"] + extra
    r = subprocess.run(args, capture_output=True, text=True, timeout=180)
    if not crudo.is_file():
        raise SystemExit(
            f"el paso {paso} no dejo captura (exit {r.returncode})\n"
            f"stdout: {r.stdout[-400:]}\nstderr: {r.stderr[-400:]}")
    # el log imprime pan y paso: valida que el reloj hizo lo pedido
    m = re.search(r"pan=\((-?\d+),(-?\d+)\) paso_arranque=(\d+)", r.stdout)
    if m is None:
        raise SystemExit(f"el paso {paso} no dejo el log de pan\n{r.stdout}")
    if int(m.group(3)) != paso and paso < 186:
        # en el corte el contador se para en 185 (la tabla ya se agoto)
        raise SystemExit(
            f"el paso {paso} salio con paso_arranque={m.group(3)}")
    im = Image.open(crudo).convert("RGB")
    if im.size != (256, 224):
        im = im.resize((256, 224), Image.NEAREST)
    im.save(salida)
    return salida


def coincide(a: Image.Image, b: Image.Image, filas: tuple[int, int]
             ) -> float:
    """Pixeles EXACTAMENTE iguales en la ventana de filas, como porcentaje."""
    pa = a.load()
    pb = b.load()
    y0, y1 = filas
    tot = ig = 0
    for y in range(y0, y1):
        for x in range(256):
            tot += 1
            if pa[x, y] == pb[x, y]:
                ig += 1
    return 100.0 * ig / tot


def cotejo(paso: int) -> None:
    png = Image.open(capturar(paso, [])).convert("RGB")
    for n, esperado, filas in PASOS:
        if n != paso:
            continue
        rom = Image.open(M7 / f"t{esperado:05d}.png").convert("RGB")
        pct = coincide(png, rom, filas)
        print(f"  paso {n:3d} vs t{esperado:05d}  "
              f"ventana muro {filas[0]}..{filas[1] - 1}: {pct:.1f} %")
        if pct < 99.9:
            raise SystemExit(
                f"FALLO: el paso {n} da {pct:.1f} % contra t{esperado} "
                f"(se espera 100,0: el muro es arte del propio ROM)")
        # el pico: +-2 frames tiene que puntuar peor
        for dz in (-2, 2):
            ctl = Image.open(M7 / f"t{esperado + dz:05d}.png").convert("RGB")
            pctc = coincide(png, ctl, filas)
            print(f"    control t{esperado + dz:05d} ({dz:+d}): {pctc:.1f} %")
            if pctc >= pct:
                raise SystemExit(
                    f"FALLO: t{esperado + dz} ({pctc:.1f} %) no puntua peor "
                    f"que t{esperado} ({pct:.1f} %): la alineacion no es "
                    "un pico")


def main() -> int:
    if not GODOT.is_file():
        raise SystemExit(f"no hay motor en {GODOT} (o pasa GODOT_EXE)")
    print("=" * 66)
    print("  PUERTA DEL BARRIDO DE ARRANQUE (§17)")
    print("=" * 66)
    print()
    for n, _, _ in PASOS:
        cotejo(n)
    # el corte
    n, frame, minimo = CORTE
    png = Image.open(capturar(n, [])).convert("RGB")
    rom = Image.open(M7 / f"t{frame:05d}.png").convert("RGB")
    pct = coincide(png, rom, (0, 224))
    print(f"  corte paso {n} vs t{frame:05d}  imagen completa: {pct:.1f} %")
    if pct < minimo * 100:
        raise SystemExit(
            f"FALLO: el corte da {pct:.1f} %, por debajo de "
            f"{minimo * 100:.0f} % (¿el corte no cae en (1,0)?)")
    # la puerta historica
    n, minimo = HISTORICA
    png = Image.open(capturar(n, ["--sinpaneo", "--sinhud"])).convert("RGB")
    orig = Image.open(AQUI / "orig400.png").convert("RGB")
    pct = coincide(png, orig, (0, 224))
    print(f"  historica paso {n} vs orig400  imagen completa: {pct:.1f} %")
    if pct < minimo * 100:
        raise SystemExit(
            f"FALLO: el frame 400 da {pct:.1f} %, por debajo de "
            f"{minimo * 100:.0f} %")
    print()
    print("TODO CORRECTO")
    return 0


if __name__ == "__main__":
    sys.exit(main())
