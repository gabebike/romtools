#!/usr/bin/env python3
"""Compara dos capturas 256x224 y dice QUE pixels cambian y donde.

Uso:
    python diff_capturas.py <guardada> <nueva>
"""

from __future__ import annotations

import collections
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    a = np.asarray(Image.open(AQUI / sys.argv[1]).convert("RGB")).astype(int)
    b = np.asarray(Image.open(AQUI / sys.argv[2]).convert("RGB")).astype(int)
    d = (a != b).any(axis=2)
    n = int(d.sum())
    print(f"{sys.argv[1]} vs {sys.argv[2]}")
    print(f"pixeles distintos: {n} de {d.size}")
    if not n:
        print("SON IGUALES")
        return 0
    ys, xs = np.nonzero(d)
    print(f"caja: x {int(xs.min())}..{int(xs.max())}  y {int(ys.min())}..{int(ys.max())}")
    c = collections.Counter(ys.tolist())
    print("filas con mas diferencia:", c.most_common(8))
    print("primeras diferencias (x, y, guardada, nueva):")
    for i in range(min(20, n)):
        y, x = int(ys[i]), int(xs[i])
        print(f"   x={x:3d} y={y:3d}  {tuple(a[y, x])}  ->  {tuple(b[y, x])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
