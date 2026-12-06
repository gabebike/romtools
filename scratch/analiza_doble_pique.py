# -*- coding: utf-8 -*-
"""Analiza estado.log de sonda_doble_pique: puntos y piques.

Uso: python analiza_doble_pique.py [ruta_estado.log]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEFECTO = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_doble_pique\estado.log")
CAMPOS = ("f", "bz", "bzf", "bzh", "bx", "by", "vx", "vp", "vz",
          "s1402", "c14e", "c148", "c14a", "c14c", "c150",
          "p1470", "p1472", "p1476", "s130", "s132", "s180", "s182",
          "p1st", "p1x", "p1z", "p2st", "p2x", "p2z",
          "id", "idprev", "g1", "g2", "scrx", "scry")


def carga(path: Path):
    filas = []
    for linea in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not linea.startswith("f="):
            continue
        d = {}
        for trozo in linea.split():
            if "=" in trozo:
                k, v = trozo.split("=", 1)
                try:
                    d[k] = int(v)
                except ValueError:
                    pass
        if "f" in d:
            filas.append(d)
    return filas


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFECTO
    filas = carga(path)
    print(f"frames: {len(filas)}  {filas[0]['f']}..{filas[-1]['f']}")

    # --- piques: el byte entero de altura llega a 0 y vz pasa de negativa a
    # positiva (o al reves si el eje se dibuja invertido).  Se listan ambos.
    piques = []
    for a, b in zip(filas, filas[1:]):
        if b["f"] != a["f"] + 1:
            continue
        cruce = (a["vz"] < 0 <= b["vz"]) or (a["vz"] > 0 >= b["vz"])
        if cruce and min(a["bzh"], b["bzh"]) <= 1:
            piques.append(b)
    print(f"piques detectados: {len(piques)}")

    # --- cambios de marcador
    print("\n=== cambios de marcador ($0130/$0132) ===")
    cambios = []
    for a, b in zip(filas, filas[1:]):
        if b["f"] != a["f"] + 1:
            continue
        if (a["s130"], a["s132"]) != (b["s130"], b["s132"]):
            cambios.append(b)
            previos = [p for p in piques if p["f"] <= b["f"]]
            ult = previos[-1] if previos else None
            p2 = previos[-2] if len(previos) >= 2 else None
            print(f"\nf={b['f']}  {a['s130']}-{a['s132']} -> {b['s130']}-{b['s132']}"
                  f"  (s180/s182={b['s180']}/{b['s182']})")
            print(f"  pelota: bx={b['bx']} by={b['by']} bzh={b['bzh']}"
                  f" vz={b['vz']} id={b['id']} 1402={b['s1402']} 14E={b['c14e']}")
            for etiqueta, p in (("pique-1", p2), ("pique", ult)):
                if p:
                    print(f"  {etiqueta}: f={p['f']} (+{b['f']-p['f']} f)"
                          f" bx={p['bx']} by={p['by']} bzh={p['bzh']}"
                          f" vz_post={p['vz']} id={p['id']}")

    # --- resumen de piques con su contexto
    print("\n=== primeros 40 piques ===")
    for p in piques[:40]:
        print(f"  f={p['f']} bx={p['bx']} by={p['by']} vz={p['vz']}"
              f" id={p['id']} 1402={p['s1402']} 14E={p['c14e']}"
              f" marcador={p['s130']}-{p['s132']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
