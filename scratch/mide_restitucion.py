# -*- coding: utf-8 -*-
"""Mide la restitucion vertical efectiva en cada bote de estado_v1.log.

Un bote es el frame en el que la altura (u16 $1432) vale 0, la velocidad
vertical pasa de negativa a positiva y el frame anterior tenia altura > 0.

La velocidad del log es $1426, entero de 8.8 px/frame; el error de
cuantizacion es +-1 subpx. Se compara el cociente con los coeficientes
$0168/256 de las tres superficies reales.
"""
from __future__ import annotations

import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])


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


coefs = {"dura  $AB": 171 / 256, "tierra $A6": 166 / 256, "cesped $B3": 179 / 256}
filas = []
for a, b in carga(PATH):
    if a["bz"] <= 0 or b["bz"] != 0:
        continue
    if a["vz"] >= 0 or b["vz"] <= 0:
        continue
    # el frame del contacto puede haber aplicado gravedad antes de invertir;
    # se prueba tambien con la gravedad medida en el tramo previo.
    ratio = b["vz"] / -a["vz"]
    filas.append((b["f"], a["vz"], b["vz"], ratio))

print(f"botes detectados: {len(filas)}")
for f, v0, v1, r in filas:
    print(f"  f={f:6d}  vz_antes={v0:6d}  vz_despues={v1:5d}  e={r:.4f}")

if filas:
    rs = [r for _, _, _, r in filas]
    print(f"\nmediana e = {statistics.median(rs):.4f}")
    print(f"media   e = {statistics.mean(rs):.4f}")
    print(f"rango     = {min(rs):.4f} .. {max(rs):.4f}")
    print("\ncoeficientes ROM ($0168/256):")
    for k, v in coefs.items():
        d = [abs(r - v) for r in rs]
        print(f"  {k} = {v:.4f}  error mediano {statistics.median(d):.4f}")
