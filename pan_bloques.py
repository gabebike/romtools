#!/usr/bin/env python3
"""La estructura temporal del log de scroll: que pasa frame a frame.

Imprime, por bloques de N frames, el rango de hscroll y vscroll de BG1 y el
valor de bgMode, para ver donde hay partido y donde hay transicion.

Uso:
    python pan_bloques.py [N]
"""

from __future__ import annotations

import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
M7 = r"R:\Documents\Mesen2\LuaScriptData\m7probe"


def leer() -> list[dict[str, float]]:
    lineas = [s.rstrip("\n") for s in open(os.path.join(M7, "m7scroll.txt"),
                                           encoding="utf-8", errors="replace")]
    claves = []
    for s in lineas:
        if s.startswith("  ") and s.strip():
            claves.append(s.strip())
        elif claves:
            break
    cols = ["frame"] + claves
    usar = ["frame", "ppu.bgMode", "ppu.layers[0].hscroll",
            "ppu.layers[0].vscroll", "ppu.mode7.centerX", "ppu.mode7.centerY",
            "ppu.mode7.matrix[0]", "ppu.mode7.matrix[3]"]
    idx = [cols.index(u) for u in usar]
    out = []
    for s in lineas:
        if "\t" not in s:
            continue
        v = s.split("\t")
        if len(v) != len(cols):
            continue
        try:
            d = {n: float(v[i]) for n, i in zip(usar[1:], idx[1:])}
            d["frame"] = int(float(v[idx[0]]))
        except ValueError:
            continue
        out.append(d)
    return out


def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    filas = leer()
    print(f"frames: {len(filas)}  de {filas[0]['frame']} a {filas[-1]['frame']}")
    modos = sorted({f["ppu.bgMode"] for f in filas})
    print(f"bgMode distintos: {modos}")
    mats = sorted({(f["ppu.mode7.matrix[0]"], f["ppu.mode7.matrix[3]"])
                   for f in filas})
    print(f"matriz (A,D) distintas: {mats[:10]}{'...' if len(mats) > 10 else ''}")
    print()
    print(" bloques   n   hscroll min..max (dist) | vscroll min..max (dist) "
          "| bgMode")
    por = {}
    for f in filas:
        por.setdefault(f["frame"] // n, []).append(f)
    for b in sorted(por):
        g = por[b]
        hs = [f["ppu.layers[0].hscroll"] for f in g]
        vs = [f["ppu.layers[0].vscroll"] for f in g]
        md = sorted({f["ppu.bgMode"] for f in g})
        marca = ""
        if min(hs) != max(hs) or min(vs) != max(vs):
            marca = "  *"
        print(f" {b*n:5d}..{b*n+len(g)-1:5d} {len(g):4d}   "
              f"{min(hs):6.0f}..{max(hs):6.0f} ({len(set(hs)):3d}) | "
              f"{min(vs):6.0f}..{max(vs):6.0f} ({len(set(vs)):3d}) | "
              f"{md}{marca}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
