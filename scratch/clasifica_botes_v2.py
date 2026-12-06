# -*- coding: utf-8 -*-
"""Clasificacion exacta de los 307 contactos de estado_v1.log.

Modelo medido en $01:937A..$93B1:
    v_in = |vz_prev| + gravedad_del_frame
    si $14C2 != 0: v_in = $0200 y se limpia el flag
    v_out = floor($0168 * v_in / 256)

$14C2 no esta en el log, pero su efecto es inconfundible: v_out es
exactamente floor(512 * $0168 / 256) y no depende de vz_prev.  Los
contactos con $014E != 0 son pelota muerta (fin de punto), no botes
vivos; se separan para no mezclar dos rutinas.

No es una puerta: es la verificacion de los 307 contactos.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])
COEFS = (128, 153, 166, 171, 179, 192)
NOMBRE = {128: "0x80 gag", 153: "0x99", 166: "0xA6 tierra",
          171: "0xAB dura", 179: "0xB3 cesped", 192: "0xC0 gag"}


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


def explica(a, b):
    """Devuelve (modo, coef, v_in) o None."""
    v1 = b["vz"]
    # 1) override $14C2: 512 * coef / 256 = 2 * coef
    for c in COEFS:
        if v1 == (512 * c) // 256:
            return ("override", c, 512)
    # 2) bote normal con la gravedad del frame
    for nombre, g in (("g2", b.get("g2", 0)), ("g1", b.get("g1", 0))):
        vin = -a["vz"] + g
        if vin <= 0:
            continue
        for c in COEFS:
            if v1 == (c * vin) // 256:
                return (nombre, c, vin)
    # 3) sin gravedad (contacto en el mismo frame del golpe)
    vin = -a["vz"]
    if vin > 0:
        for c in COEFS:
            if v1 == (c * vin) // 256:
                return ("sin_g", c, vin)
    return None


vivos = []
muertos = []
for a, b in carga(PATH):
    if a["bz"] <= 0 or b["bz"] != 0:
        continue
    if a["vz"] >= 0 or b["vz"] <= 0:
        continue
    fila = (a, b, explica(a, b))
    if b.get("c14e", 0) != 0:
        muertos.append(fila)
    else:
        vivos.append(fila)

print(f"contactos detectados: {len(vivos) + len(muertos)}")
print(f"  bola viva ($014E==0): {len(vivos)}")
print(f"  bola muerta ($014E!=0): {len(muertos)}")
print()

for titulo, filas in (("VIVOS", vivos), ("MUERTOS", muertos)):
    cnt = collections.Counter()
    fallos = []
    por_coef = collections.Counter()
    for a, b, h in filas:
        if h is None:
            cnt["sin_clasificar"] += 1
            fallos.append((a, b))
        else:
            cnt[h[0]] += 1
            por_coef[(h[1], h[0])] += 1
    print(f"=== {titulo} ===")
    print(f"  exactos: {len(filas) - len(fallos)}/{len(filas)}")
    for k, n in cnt.items():
        print(f"    {k}: {n}")
    print("  coeficientes:")
    for (c, modo), n in sorted(por_coef.items()):
        print(f"    0x{c:02X} {c:3d} {NOMBRE.get(c, '?'):9s} via {modo}: {n}")
    if fallos:
        print("  sin explicacion:")
        for a, b in fallos:
            print(f"    f={b['f']} v0={a['vz']} v1={b['vz']} "
                  f"g1={b.get('g1')} g2={b.get('g2')} "
                  f"c14e={b.get('c14e')} c150={b.get('c150')}")
    print()
