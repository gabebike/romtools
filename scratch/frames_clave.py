# -*- coding: utf-8 -*-
"""Imprime frames clave con posiciones en pixeles (byte alto) y fraccion."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])
OBJETIVO = {int(x) for x in sys.argv[2:]}


def carga(path: Path):
    for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not linea.startswith("f="):
            continue
        d = {}
        for t in linea.split():
            if "=" in t:
                k, v = t.split("=", 1)
                try:
                    d[k] = int(v)
                except ValueError:
                    pass
        if "f" in d:
            yield d


print("f      x(px)  x.fr  y(px)  y.fr  h(px)  h.fr   vx      vp      vz"
      "      c14e  c148 c14a c14c c150  marc  1402 p1st p1x p1z p2st p2x p2z id")
for d in carga(PATH):
    if d["f"] not in OBJETIVO:
        continue
    print(f"{d['f']:5d}  {d['bx']>>8:5d} {d['bx']&255:4d} "
          f"{d['by']>>8:5d} {d['by']&255:4d} "
          f"{d['bz']>>8:5d} {d['bz']&255:4d} "
          f"{d['vx']:6d} {d['vp']:6d} {d['vz']:6d} "
          f"{d['c14e']:5d} {d['c148']:4d} {d['c14a']:4d} {d['c14c']:4d} {d['c150']:4d} "
          f"{d['s130']}-{d['s132']}  {d['s1402']:2d} "
          f"{d['p1st']:2d} {d['p1x']>>8:3d} {d['p1z']>>8:3d} "
          f"{d['p2st']:2d} {d['p2x']>>8:3d} {d['p2z']>>8:3d} "
          f"{d['id']:2d}")
