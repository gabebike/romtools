# -*- coding: utf-8 -*-
"""Eventos (golpes, piques, red) alrededor de cada fin de punto.

Uso: python eventos_punto.py [estado.log]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado.log")


def carga(path: Path):
    filas = []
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
            filas.append(d)
    return filas


filas = carga(PATH)
print(f"filas {len(filas)}  {filas[0]['f']}..{filas[-1]['f']}")

eventos = []          # (f, tipo, fila)
for a, b in zip(filas, filas[1:]):
    if b["f"] != a["f"] + 1:
        continue
    dvx = b["vx"] - a["vx"]
    dvp = b["vp"] - a["vp"]
    dvz = b["vz"] - a["vz"]
    es_pique = (a["bz"] > 0 and b["bz"] <= 2 and b["vz"] > 0)
    es_golpe = (not es_pique) and (abs(dvx) + abs(dvp) >= 350
                                  or (abs(dvz) >= 100 and b["bz"] > 200))
    if es_pique:
        eventos.append((b["f"], "PIQUE", a, b))
    elif es_golpe:
        # red: profundidad cerca del plano medio y altura baja
        # ($142E/$142F y $1432/$1433 son 8.8: el pixel es el byte alto)
        net = 100 <= (b["by"] >> 8) <= 150 and (b["bz"] >> 8) < 30
        eventos.append((b["f"], "RED" if net else "GOLPE", a, b))

# transiciones de $014E 0 -> 65535
trans = []
for a, b in zip(filas, filas[1:]):
    if b["f"] != a["f"] + 1:
        continue
    if a["c14e"] == 0 and b["c14e"] == 0xFFFF:
        trans.append(b)

print(f"transiciones c14e: {len(trans)}  eventos: {len(eventos)}")
for t in trans:
    f = t["f"]
    previos = [e for e in eventos if e[0] <= f][-7:]
    print(f"\n=== c14e en f={f}  marcador={t['s130']}-{t['s132']} "
          f"1402={t['s1402']} 148/14A/14C/150={t['c148']}/{t['c14a']}/{t['c14c']}/{t['c150']}")
    print(f"    pelota f={f} bx={(t['bx']>>8)} by={(t['by']>>8)} bz={(t['bz']>>8)} "
          f"v=({t['vx']},{t['vp']},{t['vz']})")
    for ef, tipo, a, b in previos:
        print(f"    {ef:5d} {tipo:5s} bx={(b['bx']>>8):3d} by={(b['by']>>8):3d} "
              f"bz={(b['bz']>>8):5d} v=({b['vx']:5d},{b['vp']:5d},{b['vz']:5d}) "
              f"c14e={b['c14e']}")
