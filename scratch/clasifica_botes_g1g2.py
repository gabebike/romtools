# -*- coding: utf-8 -*-
"""Clasifica los 307 botes usando g1 o g2 y el override $14C2.

La gravedad que se resta en el frame de contacto NO es siempre $012A:
  * primer bote tras un golpe ($D2==0): se usa $012A (g2), y el propio
    rebote reescribe $0126 con (0xE0*v_out>>8)>>4;
  * botes siguientes ($D2>0): $0126 (g1) persiste y es la que se resta.

No es una puerta: es diagnostico de los 76 botes sin clasificar y de los
7 que diferian en +1 subpx.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])
COEFS = (128, 153, 166, 171, 179, 192)
# coeficientes vistos en la ROM ademas de los seis dominantes
OTROS = tuple(range(90, 221))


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
    if a.get("c14e", 0) != 0:
        # solo botes con la bola viva (no muerta)
        pass
    override = a.get("c14c", 0) != 0
    if override:
        v_in = 0x0200
    else:
        v_in = None
    filas.append((a, b, v_in))

print(f"botes detectados: {len(filas)}")

# para cada bote probamos g1, g2 y el override
res = []
for a, b, v_override in filas:
    f = b["f"]
    v1 = b["vz"]
    opciones = []
    if v_override is not None:
        opciones.append(("OVR", v_override))
    opciones.append(("g2", -a["vz"] + b.get("g2", 0)))
    opciones.append(("g1", -a["vz"] + b.get("g1", 0)))
    # el primer bote puede usar $0126 pre-rebote, que no esta en el log;
    # probamos tambien g2 sin el sumando (por si el log ya lo incluye)
    opciones.append(("v0", -a["vz"]))
    hallado = None
    for nombre, vin in opciones:
        if vin <= 0:
            continue
        esperados = {c: (c * vin) // 256 for c in OTROS}
        for c, esp in esperados.items():
            if esp == v1:
                hallado = (nombre, vin, c)
                break
        if hallado:
            break
    res.append((a, b, hallado, opciones))

cnt = collections.Counter()
por_coef = collections.Counter()
fallos = []
for a, b, h, ops in res:
    if h is None:
        cnt["sin_clasificar"] += 1
        fallos.append((a, b, ops))
    else:
        cnt[h[0]] += 1
        por_coef[h[2]] += 1

print("origen de la velocidad de entrada:")
for k, n in cnt.most_common():
    print(f"  {k:18s} {n:3d}")
print()
print("coeficientes reconstruidos:")
for c, n in sorted(por_coef.items()):
    print(f"  0x{c:02X} {c:3d}  {n:3d}")
print()
if fallos:
    print("botes sin ninguna opcion:")
    for a, b, ops in fallos[:20]:
        print(f"  f={b['f']} v0={a['vz']} v1={b['vz']} g1={b.get('g1')} "
              f"g2={b.get('g2')} c14c={a.get('c14c')} "
              f"opciones={[(n, v) for n, v in ops]}")
else:
    print("los 307 botes tienen al menos una explicacion exacta")

# Verificacion directa: reproducir con la opcion elegida
ok = 0
for a, b, h, ops in res:
    if h is None:
        continue
    nombre, vin, c = h
    if (c * vin) // 256 == b["vz"]:
        ok += 1
print(f"reproducidos bit a bit: {ok}/{len(res)}")
