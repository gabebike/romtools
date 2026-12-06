# -*- coding: utf-8 -*-
"""Segmenta estado.log por id de golpe y cuenta piques por vuelo."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado.log")
filas = []
for linea in PATH.read_text(encoding="utf-8", errors="replace").splitlines():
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

print(f"frames {filas[0]['f']}..{filas[-1]['f']} n={len(filas)}")

# piques reales: vz<0 antes y vz>0 despues, con bzh <= 2
piques = []
for a, b in zip(filas, filas[1:]):
    if b["f"] != a["f"] + 1:
        continue
    if a["vz"] < 0 <= b["vz"] and b["bzh"] <= 2:
        piques.append(b)

# segmentos por id (se ignora id=0)
segmentos = []
ini = None
id_prev = None
for fila in filas:
    if fila["id"] != id_prev:
        if ini is not None:
            segmentos.append((id_prev, ini, fila))
        id_prev = fila["id"]
        ini = fila
if ini is not None:
    segmentos.append((id_prev, ini, filas[-1]))

print(f"piques={len(piques)} segmentos_id={len(segmentos)}")
print("\n=== segmentos con piques y cambio de marcador ===")
for sid, a, b in segmentos:
    ps = [p for p in piques if a["f"] < p["f"] <= b["f"]]
    if not ps and a["s130"] == b["s130"] and a["s132"] == b["s132"]:
        continue
    print(f"\nid={sid} f={a['f']}..{b['f']} ({b['f']-a['f']} f)"
          f" marcador {a['s130']}-{a['s132']} -> {b['s130']}-{b['s132']}"
          f" 1402={a['s1402']} 14E={a['c14e']}")
    for p in ps:
        print(f"   pique f={p['f']} (+{p['f']-a['f']}) bx={p['bx']} by={p['by']}"
              f" bzh={p['bzh']} vz_post={p['vz']} 14E={p['c14e']}"
              f" s180={p['s180']} s182={p['s182']}")
