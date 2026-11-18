#!/usr/bin/env python3
# puerta_dip.py - LA PUERTA DEL BARRIDO DE ARRANQUE (§20.9 de HALLAZGOS.md).
#
# Comprueba cuatro cosas con capturas del clon contra frames del ROM:
#
#   1. QUE EL INTRO SIGUE LA TABLA MEDIDA.  Se captura el frame del PASO N de
#      fisica (no de render: ver Main.gd) y se coteja contra el frame
#      75+N de m7probe -alineacion empirica confirmada con el pico de +-2,
#      ver §20.9- en una ventana de filas sin sprites, HUD ni publico (la
#      niebla del publico tiene su propia cadencia y no casa frame a frame).
#      En los cuatro puntos la coincidencia tiene que ser del 100,0 %, y
#      ademas tiene que haber pico: el frame +-2 tiene que puntuar menos.
#      La tabla es el tramo 76..209 de panos.csv: el intro EMPIEZA ARRIBA
#      (pico (-61,+42), con los linieres y el juez en pantalla) y BAJA a la
#      pista, que es lo que pide el usuario y lo que hace el attract.
#
#   2. QUE EL BARRIDO ACABA EN (1,0).  El paso 134 es el ultimo de la tabla
#      (frame 209 de panos.csv, el reposo medido); el log tiene que decir
#      pan=(1,0).  No hay corte: el ultimo valor medido ya es el reposo.
#
#   3. QUE EL ARTE PROFUNDO SIGUE EXACTO.  El barrido de match-start
#      (1035..1219, del reposo al suelo -159 y corte a (1,0)) ya no se
#      cablea como intro porque el original lo hace con un plano cercano
#      (t01100) que el clon no dibuja.  Para no perder la puerta de ese
#      arte, se fuerza ese paneo con --panfuerza=-118:-159 en el paso 48 y
#      se coteja contra t01082 en la ventana del muro (100,0 % + pico).
#
#   4. LA PUERTA HISTORICA del frame 400 (--sinpaneo --sinhud contra
#      orig400), para que esta sola pase.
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
M7 = Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")
if not M7.exists():
    M7 = (Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe")
          if Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe").exists()
          else Path(r"R:\Documents\Mesen2\LuaScriptData\m7probe"))
GODOT = Path(os.environ.get(
    "GODOT_EXE",
    r"C:\Users\gab3\AppData\Local\Microsoft\WinGet\Packages"
    r"\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\Godot_v4.7.2-stable_win64_console.exe"))
TMP = Path(tempfile.gettempdir()) / "puerta_dip"

# paso, frame de m7probe esperado, ventana de filas del fondo.  La ventana
# evita a proposito las filas del publico (estado de niebla propio) y las de
# jugadores/HUD (en el ROM el partido sigue; en el clon esta retenido).
PASOS = [
    (10, 85, (0, 25)),      # vista alta: muro del fondo sobre los linieres
    (20, 95, (0, 16)),      # vista alta descendente: muro
    (30, 105, (0, 24)),     # bajando: muro alto
    (40, 115, (0, 20)),     # bajando a media altura: muro
    (50, 125, (53, 70)),    # entrando a pista: fondo despejado
    (60, 135, (48, 67)),    # plano medio: pista sin nadie
    (120, 195, (118, 157)), # reposo: fondo de pista
]
FIN_TABLA = (134, (1, 0))
PROFUNDO = (48, 1082, (-118, -159), (145, 224))
HISTORICA = (400, 0.97)


def capturar(paso: int, extra: list[str]) -> tuple[Path, tuple[int, int]]:
    """Lanza el clon y guarda el frame del PASO dado.

    Devuelve el PNG 256x224 y el paneo que imprimio el log."""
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
    if int(m.group(3)) != paso and paso < FIN_TABLA[0]:
        raise SystemExit(
            f"el paso {paso} salio con paso_arranque={m.group(3)}")
    im = Image.open(crudo).convert("RGB")
    if im.size != (256, 224):
        im = im.resize((256, 224), Image.NEAREST)
    im.save(salida)
    return salida, (int(m.group(1)), int(m.group(2)))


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
    png, _ = capturar(paso, ["--pista=night"])
    png = Image.open(png).convert("RGB")
    for n, esperado, filas in PASOS:
        if n != paso:
            continue
        rom = Image.open(M7 / f"t{esperado:05d}.png").convert("RGB")
        pct = coincide(png, rom, filas)
        print(f"  paso {n:3d} vs t{esperado:05d}  "
              f"ventana fondo {filas[0]}..{filas[1] - 1}: {pct:.1f} %")
        if pct < 99.9:
            raise SystemExit(
                f"FALLO: el paso {n} da {pct:.1f} % contra t{esperado} "
                f"(se espera 100,0: es fondo del propio ROM)")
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
    print("  PUERTA DEL BARRIDO DE ARRANQUE (§20.9)")
    print("=" * 66)
    print()
    for n, _, _ in PASOS:
        cotejo(n)
    # el final de la tabla cae en el reposo medido (1,0)
    n, esperado = FIN_TABLA
    _, pan = capturar(n, ["--pista=night"])
    print(f"  fin de tabla paso {n}  pan={pan} (se espera {esperado})")
    if pan != esperado:
        raise SystemExit(
            f"FALLO: el paso {n} acaba en pan={pan}, no en {esperado}")
    # el arte del suelo del barrido de match-start, forzando el paneo
    n, frame, (dx, dy), filas = PROFUNDO
    png, pan = capturar(n, [f"--panfuerza={dx}:{dy}", "--pista=night"])
    if pan != (dx, dy):
        raise SystemExit(
            f"FALLO: --panfuerza={dx}:{dy} salio con pan={pan}")
    png = Image.open(png).convert("RGB")
    rom = Image.open(M7 / f"t{frame:05d}.png").convert("RGB")
    pct = coincide(png, rom, filas)
    print(f"  profundo paso {n} vs t{frame:05d}  "
          f"ventana muro {filas[0]}..{filas[1] - 1}: {pct:.1f} %")
    if pct < 99.9:
        raise SystemExit(
            f"FALLO: el arte profundo da {pct:.1f} % contra t{frame} "
            f"(se espera 100,0)")
    for dz in (-2, 2):
        ctl = Image.open(M7 / f"t{frame + dz:05d}.png").convert("RGB")
        pctc = coincide(png, ctl, filas)
        print(f"    control t{frame + dz:05d} ({dz:+d}): {pctc:.1f} %")
        if pctc >= pct:
            raise SystemExit(
                f"FALLO: t{frame + dz} ({pctc:.1f} %) no puntua peor que "
                f"t{frame} ({pct:.1f} %)")
    # la puerta historica
    n, minimo = HISTORICA
    png, _ = capturar(n, ["--sinpaneo", "--sinhud", "--pista=night"])
    png = Image.open(png).convert("RGB")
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
