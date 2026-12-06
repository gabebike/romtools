# -*- coding: utf-8 -*-
"""Lista los contactos con $14C2 != 0 medidos por la sonda directa y los
compara con los que el clasificador viejo *inferia* por v_out == 512*coef/256.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BOTES = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_rebote_v2\botes.log")
ESTADO = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado_v1.log")
COEFS = (128, 153, 166, 171, 179, 192)
FRAME_MAX = 31999

directos = {}
for linea in BOTES.read_text(encoding="utf-8", errors="replace").splitlines():
    if not linea.startswith("ENT "):
        continue
    d = {}
    for t in linea.split()[1:]:
        if "=" in t:
            k, v = t.split("=", 1)
            try:
                d[k] = int(v)
            except ValueError:
                pass
    if d.get("f", 10 ** 9) > FRAME_MAX:
        continue
    if d.get("c14c2", 0) != 0:
        directos[d["f"]] = d["coef"]

filas = []
for linea in ESTADO.read_text(encoding="utf-8", errors="replace").splitlines():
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

inferidos = {}
for i in range(1, len(filas)):
    a, b = filas[i - 1], filas[i]
    if not (a["bz"] > 0 and b["bz"] == 0 and a["vz"] < 0 and b["vz"] > 0):
        continue
    for coef in COEFS:
        if b["vz"] == (512 * coef) // 256:
            inferidos[b["f"]] = coef
            break

print(f"directos $14C2 != 0: {len(directos)}")
for f in sorted(directos):
    print(f"  f={f} coef=0x{directos[f]:02X}")
print(f"\ninferidos por v_out: {len(inferidos)}")
for f in sorted(inferidos):
    marca = "OK" if f in directos else "FALSO POSITIVO"
    print(f"  f={f} coef=0x{inferidos[f]:02X}  {marca}")
faltan = set(directos) - set(inferidos)
if faltan:
    print("\ndirectos que el clasificador viejo no vio:")
    for f in sorted(faltan):
        print(f"  f={f} coef=0x{directos[f]:02X}")
