"""
zonas_W.py - LAS PALETAS MARCADAS `W` EN paletas_zona.txt.

`paletas_zona.txt` marca algunas lineas con `W` delante de las marcas:

    0D0811  W+4sat |  ...

Medido en cgram_morada.py, la pista MORADA esta en 0D0811 (indice 64) y la
`dura` en 0D0C11 (indice 96), LAS DOS con `W`.  Si `W` significa "esta paleta
se carga", y hay un numero razonable de ellas en una fase, la lista es
candidata a ser el mapa de las NUEVE pistas.

Este script solo cuenta y lista: la marca, el indice, y si algun color medido
de una pista conocida cae dentro.

Uso:  python zonas_W.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ZONA = Path(__file__).resolve().parent / "salida" / "paletas_zona.txt"

# Colores MEDIDOS en pantalla, uno por pista de la que tenemos captura.
CONOCIDAS = {
    "morada": [(107, 90, 156), (107, 115, 214), (165, 107, 66)],
    "dura":   [(90, 132, 115), (173, 140, 115)],
    "noche":  [(57, 90, 132), (49, 82, 123)],
}

FILAS_RE = re.compile(r"^([0-9A-F]{6})\s+(W\s+)?(.+?)\s*\|\s*(.*)$")
FASE_RE = re.compile(r"^===== fase (\S+)")


def dist(a, b) -> float:
    return float(np.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))


def main() -> None:
    out, fase = [], "?"
    for ln in ZONA.read_text(encoding="utf-8", errors="replace").splitlines():
        m = FASE_RE.match(ln)
        if m:
            fase = m.group(1)
            continue
        m = FILAS_RE.match(ln)
        if not m:
            continue
        dir_, w, marcas, resto = m.groups()
        cols = [tuple(int(v) for v in c.split(","))
                for c in re.findall(r"\d+\s*,\s*\d+\s*,\s*\d+", resto)]
        if len(cols) == 16:
            out.append(dict(fase=fase, dir=dir_, W=bool(w),
                            marcas=marcas.strip(), cols=cols))

    print("=" * 74)
    print("PALETAS MARCADAS CON W")
    print("=" * 74)
    print()
    for f in sorted({p["fase"] for p in out}):
        todos = [p for p in out if p["fase"] == f]
        w = [p for p in todos if p["W"]]
        print(f"  fase {f}: {len(w)} con W de {len(todos)} paletas "
              f"({len(todos) * 0x20:#x} bytes)")
        for p in w:
            n = (int(p["dir"], 16) - 0x0D0011) // 0x20
            # con que pista cuadra, por color exacto
            ties = []
            for nom, cols in CONOCIDAS.items():
                if any(dist(c, q) == 0 for c in cols for q in p["cols"]):
                    ties.append(nom)
            # color dominante de la cancha = el que mas veces aparece
            col, cnt = np.unique(np.array(p["cols"], dtype=np.uint8),
                                 axis=0, return_counts=True)
            dom = tuple(int(v) for v in col[int(np.argmax(cnt))])
            print(f"      idx {n:3d}  {p['dir']}  {p['marcas']:<10} "
                  f"color {str(dom):18} "
                  + (f"  -> {', '.join(ties)}" if ties else ""))
        print()

    print("  Todas las fases y sus marcas:")
    for f in sorted({p["fase"] for p in out}):
        for m in sorted({p["marcas"] for p in out if p["fase"] == f}):
            n = sum(1 for p in out if p["fase"] == f and p["marcas"] == m)
            nw = sum(1 for p in out if p["fase"] == f and p["marcas"] == m
                     and p["W"])
            print(f"    fase {f}  '{m}': {nw} con W de {n}")


if __name__ == "__main__":
    main()
