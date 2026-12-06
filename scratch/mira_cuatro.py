# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
path = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado_v1.log")
objetivo = (3759, 21693, 23245, 25430)
filas = {}
for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
    if not linea.startswith("f="):
        continue
    d = {}
    for t in linea.split():
        if "=" in t:
            k, v = t.split("=", 1)
            try: d[k] = int(v)
            except ValueError: pass
    if "f" in d:
        filas[d["f"]] = d
for f in objetivo:
    print(f"--- f={f} ---")
    for g in range(f-3, f+3):
        d = filas.get(g)
        if d:
            print(f"  f={g} bz={d['bz']:5d} vz={d['vz']:6d} d2={d.get('d2')} d4={d.get('d4')} c14e={d.get('c14e')}")
        else:
            print(f"  f={g} (sin linea)")