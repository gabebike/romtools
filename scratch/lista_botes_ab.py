# -*- coding: utf-8 -*-
"""Lista todos los botes del grupo 0xAB y marca los que no cuadran.

No es una puerta: es diagnostico de los 7 +1 subpx de §43.2.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])
COEF = 171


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
    if round(coef) != COEF:
        continue
    esperado = (COEF * contacto) // 256
    filas.append((b["f"], a, b, contacto, esperado))

print(f"botes 0xAB: {len(filas)}")
print("f        v0  g1  g2  v_in  v1  esp  dif   bz_prev bzf_prev bzh_prev  bz  bzf  bzh")
for f, a, b, contacto, esp in filas:
    dif = b["vz"] - esp
    marca = "  <-- +1" if dif else ""
    print(f"{f:8d} {a['vz']:6d} {b.get('g1', 0):3d} {b.get('g2', 0):3d} {contacto:5d} "
          f"{b['vz']:4d} {esp:4d} {dif:+3d}   "
          f"{a['bz']:7d} {a.get('bzf', 0):7d} {a.get('bzh', 0):7d}  "
          f"{b['bz']:5d} {b.get('bzf', 0):5d} {b.get('bzh', 0):5d}{marca}")

print()
print("solo diferencias:")
for f, a, b, contacto, esp in filas:
    if b["vz"] != esp:
        print(f"f={f} v0={a['vz']} g2={b.get('g2', 0)} v_in={contacto} "
              f"v1={b['vz']} esp={esp} dif={b['vz'] - esp:+d} "
              f"coef={b['vz'] * 256.0 / contacto:.6f} "
              f"bz_prev={a['bz']} bzf_prev={a.get('bzf', 0)} "
              f"bzh_prev={a.get('bzh', 0)} bz={b['bz']} "
              f"bzf={b.get('bzf', 0)} bzh={b.get('bzh', 0)}")
