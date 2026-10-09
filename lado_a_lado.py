#!/usr/bin/env python3
"""Monta el original y una captura uno al lado del otro (y su diferencia).

Uso:
    python lado_a_lado.py [captura] [escala]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent


def main() -> int:
    cap = sys.argv[1] if len(sys.argv) > 1 else "salida/captura_proj_256.png"
    z = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    a = Image.open(AQUI / "orig400.png").convert("RGB")
    b = Image.open(AQUI / cap).convert("RGB")
    w, h = a.size
    d = (np.asarray(a).astype(int) != np.asarray(b).astype(int)).any(axis=2)
    dif = Image.fromarray((d * 255).astype(np.uint8)).convert("RGB")
    gap = 6
    lienzo = Image.new("RGB", (w * 3 + gap * 2, h), (40, 40, 40))
    lienzo.paste(a, (0, 0))
    lienzo.paste(b, (w + gap, 0))
    lienzo.paste(dif, (2 * (w + gap), 0))
    if z != 1:
        lienzo = lienzo.resize((lienzo.width * z, lienzo.height * z), Image.NEAREST)
    out = AQUI / "salida" / "lado_a_lado.png"
    lienzo.save(out)
    print(f"{out}  {lienzo.size[0]}x{lienzo.size[1]}  (original | {cap} | diferencia "
          f"blanco=distinto)  z={z}  distintos={int(d.sum())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
