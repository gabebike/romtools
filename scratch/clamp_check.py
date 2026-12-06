# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
path = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_rebote_v2\botes.log")
eventos = {}
for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
    if not linea or linea.startswith("#"):
        continue
    p = linea.split()
    tipo = p[0]
    d = {}
    for t in p[1:]:
        if "=" in t:
            k, v = t.split("=", 1)
            try: d[k] = int(v)
            except ValueError: pass
    if "f" in d and d["f"] <= 31999:
        eventos.setdefault(d["f"], {})[tipo] = d
n = 0
menores = []
for f, e in eventos.items():
    if "GRF" not in e or "ENT" not in e:
        continue
    n += 1
    if e["GRF"]["g126"] < e["ENT"]["g12a"]:
        menores.append((f, e["ENT"]["g12a"], e["GRF"]["g126"], e["ENT"]["d2"]))
print(f"primeros contactos con GRF: {n}")
print(f"derivada < g2: {len(menores)}")
for x in menores[:20]:
    print("  f=%d g2=%d derivada=%d d2=%d" % x)
iguales = sum(1 for f, e in eventos.items() if "GRF" in e and "ENT" in e and e["GRF"]["g126"] == e["ENT"]["g12a"])
print(f"derivada == g2: {iguales}")