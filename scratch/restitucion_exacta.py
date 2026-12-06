# -*- coding: utf-8 -*-
"""Reconstruye el coeficiente $0168 de cada bote de estado_v1.log.

El codigo de $01:937A..$93B1 niega la velocidad vertical y multiplica su
parte entera por $0168.  En el frame del contacto la gravedad ya se ha
sumado a la velocidad: el incremento es g2 ($012A).  Por tanto:

    vz_despues = floor($0168 * (|vz_antes| + g2) / 256)

y el coeficiente entero se recupera con

    $0168 ~= vz_despues * 256 / (|vz_antes| + g2)
"""
from __future__ import annotations

import collections
import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])
NOMBRE = {
    128: "0x80 (0.500) resort/playa?",
    153: "0x99 (0.598)",
    166: "0xA6 (0.648) tierra",
    171: "0xAB (0.668) dura",
    179: "0xB3 (0.699) cesped",
    192: "0xC0 (0.750)",
}


def carga(path: Path):
    prev = None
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
        if "f" not in d:
            continue
        if prev is not None:
            yield prev, d
        prev = d


filas = []
for a, b in carga(PATH):
    if a["bz"] <= 0 or b["bz"] != 0:
        continue
    if a["vz"] >= 0 or b["vz"] <= 0:
        continue
    contacto = -a["vz"] + b.get("g2", 0)
    if contacto <= 0:
        continue
    coef = b["vz"] * 256.0 / contacto
    filas.append((b["f"], a["vz"], b["vz"], b.get("g2", 0), coef))

print(f"botes detectados: {len(filas)}")
hist = collections.Counter()
for f, v0, v1, g2, c in filas:
    if 90.0 <= c <= 220.0:
        hist[round(c)] += 1
print("coeficiente entero reconstruido (solo 90..220):")
for k, n in sorted(hist.items()):
    print(f"  ~{k:3d}  0x{k:02X}  {n:3d} botes   {NOMBRE.get(k, '')}")
print()

# agrupa por coeficiente redondeado y muestra residual exacto
grupos = collections.defaultdict(list)
for f, v0, v1, g2, c in filas:
    k = round(c)
    if 90.0 <= c <= 220.0 and k in NOMBRE:
        esperado = (k * (-v0 + g2)) // 256
        grupos[k].append((f, v0, v1, g2, c, esperado))

for k in sorted(grupos):
    g = grupos[k]
    exactos = sum(1 for x in g if x[2] == x[5])
    print(f"0x{k:02X} ({k}/256 = {k/256:.3f}): {len(g)} botes, "
          f"{exactos}/{len(g)} con floor exacto")
    for f, v0, v1, g2, c, esp in g[:5]:
        print(f"   f={f:6d}  {v0:6d} + g2 {g2:3d} -> {v1:4d} "
              f"(esperado {esp:4d}, coef {c:.4f})")
