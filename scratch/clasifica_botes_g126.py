# -*- coding: utf-8 -*-
"""Reconstruye la gravedad real $0126 de cada contacto desde la traza.

No usa $012A como si fuera $0126: la gravedad efectiva se deduce de la
diferencia de velocidad entre frames consecutivos, que es exactamente
$0126 mientras la pelota no cambia de rama (rebote, cenit, golpe).

Objetivo: ver si los 307 contactos de estado_v1.log se explican con
    v_out = floor($0168 * (|vz_prev| + $0126) / 256)
sin excepciones, incluidos los 85 contactos de pelota muerta.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])
COEFS = (128, 153, 166, 171, 179, 192)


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
por_f = {d["f"]: i for i, d in enumerate(filas)}


def es_contacto(a, b):
    return (a["bz"] > 0 and b["bz"] == 0
            and a["vz"] < 0 and b["vz"] > 0)


contactos = []
for i in range(1, len(filas)):
    a, b = filas[i - 1], filas[i]
    if es_contacto(a, b):
        contactos.append((i, a, b))

print(f"contactos: {len(contactos)}")

# gravedad observada entre dos frames consecutivos sin contacto
def g_observada(i):
    """Gravedad aplicada en el frame i (entre i-1 e i)."""
    if i < 1 or i >= len(filas):
        return None
    a, b = filas[i - 1], filas[i]
    if es_contacto(a, b):
        return None
    if (a["vz"] >= 0) != (b["vz"] >= 0):
        return None
    g = a["vz"] - b["vz"]
    if 0 < g < 100:
        return g
    return None


def candidatos(i, a, b):
    c = []
    # gravedad del frame anterior y del anterior a ese
    for k in (i - 1, i - 2, i - 3):
        g = g_observada(k)
        if g is not None:
            c.append((f"obs_{i-k}", g))
    c.append(("g2", b.get("g2", 0)))
    c.append(("g1", b.get("g1", 0)))
    # gravedad derivada del rebote anterior (si lo hubo)
    prev_cont = None
    for j in range(i - 1, 0, -1):
        if j < len(filas) and es_contacto(filas[j - 1], filas[j]):
            prev_cont = filas[j]
            break
    if prev_cont is not None:
        gd = ((0xE0 * prev_cont["vz"]) // 256) // 16
        c.append(("der_prev", gd))
    # rango completo para diagnostico
    for g in range(0, 64):
        c.append(("rango", g))
    return c


def explica(a, b, g):
    v1 = b["vz"]
    # override
    for coef in COEFS:
        if v1 == (512 * coef) // 256:
            return ("override", coef, 512, g)
    vin = -a["vz"] + g
    if vin <= 0:
        return None
    for coef in COEFS:
        if v1 == (coef * vin) // 256:
            return ("normal", coef, vin, g)
    return None


cnt = collections.Counter()
fallos = []
detalle = []
for i, a, b in contactos:
    # primero probar los candidatos medidos, en orden
    elegido = None
    vistos = set()
    for nombre, g in candidatos(i, a, b):
        if (nombre, g) in vistos:
            continue
        vistos.add((nombre, g))
        h = explica(a, b, g)
        if h:
            elegido = (nombre, g, h)
            break
    if elegido is None:
        cnt["sin"] += 1
        fallos.append((i, a, b))
    else:
        cnt[elegido[0]] += 1
        detalle.append((i, a, b, elegido))

print("origen de la gravedad:")
for k, n in cnt.most_common():
    print(f"  {k:10s} {n:3d}")
print()
for i, a, b in fallos:
    print(f"FALLO f={b['f']} v0={a['vz']} v1={b['vz']} "
          f"g1={b.get('g1')} g2={b.get('g2')} c14e={b.get('c14e')}")
print()

# resumen por coeficiente y modo
por = collections.Counter()
for i, a, b, (nombre, g, (modo, coef, vin, gg)) in detalle:
    por[(coef, modo, nombre)] += 1
for k, n in sorted(por.items()):
    print(f"  coef=0x{k[0]:02X} modo={k[1]:8s} g_via={k[2]:8s} n={n}")

print()
print("detalle de los que no son g2:")
for i, a, b, (nombre, g, (modo, coef, vin, gg)) in detalle:
    if nombre != "g2":
        print(f"  f={b['f']} v0={a['vz']} v1={b['vz']} g={g} via={nombre} "
              f"coef=0x{coef:02X} modo={modo} c14e={b.get('c14e')}")
