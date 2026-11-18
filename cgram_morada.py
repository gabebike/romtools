"""
cgram_morada.py - A QUE DIRECCION DE PALETA CORRESPONDE LA PISTA MORADA.

Dos medidas independientes se pueden cruzar aqui:

  A. cgram6.bin es la CGRAM REAL de la sesion que dibuja la pista morada
     (pantalla6_f*).  Sacando los 256 colores se ve en que posicion de paleta
     estan los colores de cancha que ya hemos medido en pantalla:

         cancha cercana   (107, 90,156)   filas 119-223
         cancha lejana    (107,115,214)   filas  48- 95

  B. romtools/salida/paletas_zona.txt son paletas leidas DEL ROM, con este
     formato (ya leido, no hay que adivinarlo):

         ===== fase 11
         0D0011  +4sat |  24,132,255  82,  0,  0  ...   <- 16 colores

     una linea = una paleta de 16 colores de 2 bytes, direcciones separadas
     exactamente por 0x20.

Si la paleta de cgram6 aparece en paletas_zona.txt, sale la direccion, y con
ella la tecla.  dura y noche ya estan confirmadas (k=8 y k=10); este script
busca la de la morada.

Uso:  python cgram_morada.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DATOS = Path(r"R:\Documents\Mesen2\LuaScriptData\Example")
ZONA = Path(__file__).resolve().parent / "salida" / "paletas_zona.txt"

# Medidos en pantalla6_f1 con los sprites enmascarados (pista_morada.py)
CERCA = (107, 90, 156)
LEJOS = (107, 115, 214)

FILAS_RE = re.compile(r"^([0-9A-F]{6})\s+(W\s+)?(.+?)\s*\|\s*(.*)$")
FASE_RE = re.compile(r"^===== fase (\S+)")


def snes_rgb(b: bytes) -> list[tuple[int, int, int]]:
    out = []
    for i in range(0, len(b), 2):
        w = b[i] | (b[i + 1] << 8)
        r, g, bl = w & 31, (w >> 5) & 31, (w >> 10) & 31
        out.append(((r << 3) | (r >> 2), (g << 3) | (g >> 2),
                    (bl << 3) | (bl >> 2)))
    return out


def dist(a, b) -> float:
    return float(np.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))


def leer_zona() -> list[tuple[str, str, str, list[tuple]]]:
    """(fase, direccion, marcas, 16 colores) por linea."""
    out, fase, marcas = [], "?", ""
    for ln in ZONA.read_text(encoding="utf-8", errors="replace").splitlines():
        m = FASE_RE.match(ln)
        if m:
            fase = m.group(1)
            marcas = ""
            continue
        m = FILAS_RE.match(ln)
        if not m:
            continue
        dir_, w, marcas, resto = m.groups()
        cols = []
        for c in re.findall(r"\d+\s*,\s*\d+\s*,\s*\d+", resto):
            cols.append(tuple(int(v) for v in re.split(r"\s*,\s*", c)))
        if len(cols) == 16:
            out.append((fase, dir_, (w or "").strip() + marcas, cols))
    return out


def main() -> None:
    print("=" * 74)
    print("CGRAM DE LA SESION MORADA  ->  PALETA EN EL ROM")
    print("=" * 74)
    print()

    cg = snes_rgb((DATOS / "cgram6.bin").read_bytes())
    print(f"  cgram6.bin: {len(cg)} colores = {len(cg) // 16} paletas de 16")
    print()

    # que paleta(s) contienen los dos colores de cancha
    print("  paletas que contienen los colores de cancha medidos:")
    cand = []
    for p in range(len(cg) // 16):
        blo = cg[p * 16:(p + 1) * 16]
        dc = min(dist(CERCA, c) for c in blo)
        dl = min(dist(LEJOS, c) for c in blo)
        if dc == 0 or dl == 0:
            cand.append((p, dc, dl, blo))
    for p, dc, dl, blo in cand:
        marca = "".join("*" if c in (CERCA, LEJOS) else " " for c in blo)
        print(f"    paleta {p} (CGRAM {p * 16:3d}-"
              f"{p * 16 + 15:3d})   cerca {dc:5.1f}  lejos {dl:5.1f}   {marca}")
        print("      " + "  ".join(f"{c[0]:3d},{c[1]:3d},{c[2]:3d}"
                                   for c in blo[:8]))
        print("      " + "  ".join(f"{c[0]:3d},{c[1]:3d},{c[2]:3d}"
                                   for c in blo[8:]))
    if not cand:
        print("    NINGUNA: los colores de cancha no estan juntos en una paleta")
        print()
        print("    Buscando uno por uno:")
        for nom, col in (("cerca", CERCA), ("lejos", LEJOS)):
            hits = [p for p in range(len(cg)) if cg[p] == col]
            print(f"      {nom} {col} -> posiciones CGRAM {hits}")
    print()

    zona = leer_zona()
    print(f"  paletas_zona.txt: {len(zona)} paletas leidas "
          f"(fases: {sorted({z[0] for z in zona})})")
    print()

    # ahora: la(s) paleta(s) candidata(s) de cgram6, contra el ROM
    for p, dc, dl, blo in cand:
        print(f"  --- cruzando la paleta {p} de cgram6 contra el ROM ---")
        filas = []
        for fase, dir_, marcas, cols in zona:
            d = max(dist(a, b) for a, b in zip(blo, cols))
            dmed = sum(dist(a, b) for a, b in zip(blo, cols)) / 16
            filas.append((dmed, d, fase, dir_, marcas))
        filas.sort()
        for dmed, d, fase, dir_, marcas in filas[:5]:
            print(f"      media {dmed:7.2f}  peor {d:7.2f}   "
                  f"fase {fase:>4}  {dir_}  {marcas}")
        print()

    # y al reves: alguna paleta del ROM con los dos colores de cancha
    print("  --- paletas del ROM que contienen los colores de cancha ---")
    for fase, dir_, marcas, cols in zona:
        dc = min(dist(CERCA, c) for c in cols)
        dl = min(dist(LEJOS, c) for c in cols)
        if dc < 8 or dl < 8:
            print(f"      fase {fase:>4}  {dir_}  {marcas}   "
                  f"cerca {dc:5.1f}  lejos {dl:10.1f}")
    print()

    # ---- las otras dos pistas con colores MEDIDOS, para calibrar el mapa ---
    # noche: medido en orig400 (tramado_densidad.py / court_view.gd)
    # dura : medido en las 1801 capturas f2600..f4400 (fondo_dura.py)
    conocidas = {
        "morada": [CERCA, LEJOS, (214, 198, 189), (165, 107, 66)],
        "noche ": [(57, 90, 132), (49, 82, 123), (181, 181, 198)],
        "dura  ": [(90, 132, 115), (173, 140, 115)],
    }
    print("  --- paleta de cada pista con colores medidos ---")
    for nom, cols in conocidas.items():
        hits = []
        for fase, dir_, marcas, fila in zona:
            if all(any(dist(c, f) == 0 for f in fila) for c in cols):
                hits.append((fase, dir_, marcas))
        if not hits:
            print(f"    {nom}  SIN COINCIDENCIA exacta en el ROM")
            continue
        for fase, dir_, marcas in hits:
            n = (int(dir_, 16) - 0x0D0011) // 0x20
            print(f"    {nom}  fase {fase:>4}  {dir_}  {marcas}   "
                  f"indice en la zona = {n}")
    print()
    print("  (el indice es la posicion de la paleta dentro del volcado:")
    print("   dir = 0x0D0011 + 0x20 * indice, y es con el que se habla del")
    print("   'k' de dura y noche.)")
    print()


if __name__ == "__main__":
    main()
