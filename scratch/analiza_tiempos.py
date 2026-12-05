# -*- coding: utf-8 -*-
"""Tiempos medidos alrededor de cada fin de punto en estado_v1.log."""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = Path(sys.argv[1])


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
por_f = {d["f"]: d for d in filas}
print(f"filas {len(filas)} rango {filas[0]['f']}..{filas[-1]['f']}")

puntos = []
for a, b in zip(filas, filas[1:]):
    if b["f"] == a["f"] + 1 and a["c14e"] == 0 and b["c14e"] == 0xFFFF:
        puntos.append(b["f"])

print(f"puntos: {len(puntos)}")


def cambia(campo, f0, f1):
    out = []
    for f in range(f0 + 1, min(f1, filas[-1]["f"])):
        a = por_f.get(f - 1)
        b = por_f.get(f)
        if a and b and a[campo] != b[campo]:
            out.append((f, b[campo]))
    return out


for i, f in enumerate(puntos):
    d = por_f[f]
    print(f"\n=== punto {i+1} fin f={f}  marcador={d['s130']}-{d['s132']} "
          f"interno={d['s180']}-{d['s182']}  1402={d['s1402']}")
    disp = cambia("s130", f, f + 400) + cambia("s132", f, f + 400)
    print(f"  display 0130/0132: {disp[:6]}")
    print(f"  interno 0180/0182: {cambia('s180', f, f + 1600) + cambia('s182', f, f + 1600)}")
    print(f"  014E vuelve a 0: {cambia('c14e', f, f + 500)}")
    print(f"  1402 cambios: {cambia('s1402', f, f + 500)}")
    # primer frame con id distinto o velocidad de golpe
    ids = []
    for g in range(f, min(f + 500, filas[-1]["f"])):
        dd = por_f.get(g)
        if dd and dd["id"] != d["id"]:
            ids.append((g, dd["id"], dd["bz"] >> 8, dd["vx"], dd["vp"]))
            break
    print(f"  id cambia: {ids}")
    # primer frame con altura > 20 px (saque/bola en juego) tras el punto
    alto = []
    for g in range(f, min(f + 500, filas[-1]["f"])):
        dd = por_f.get(g)
        if dd and (dd["bz"] >> 8) > 20:
            alto.append(g)
            break
    print(f"  primera altura>20px: {alto}")
