"""dbg_fondo.py - POR QUE UN FRAME NO SALE FONDO.

Uso:  python dbg_fondo.py t1595
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import hitbox as H                               # noqa: E402
import sprites_fondo as SF                       # noqa: E402


def main(p: str) -> None:
    sec, f = p[0], int(p[1:])
    meta = SF.cargar(sec)
    rgb = np.asarray(Image.open(
        os.path.join(H.M7, f"{sec}{f:05d}.png")).convert("RGB"))
    det = H.jugadores_frame(rgb)
    print(f"{p}: cens={meta[f - 1, 4]} pan_y={meta[f - 1, 5]}")
    print(f"  cajas: {[None if c is None else tuple(c[:4]) for c in det[:2]]}")
    for lado in (0, 1):
        caja = det[lado]
        if caja is None:
            continue
        region = SF._margen(tuple(caja[:4]))
        vent = np.nonzero((meta[:, 0] >= f - 1 - SF.VENTANA)
                          & (meta[:, 0] <= f - 1 + SF.VENTANA))[0]
        vent = [i for i in vent
                if abs(i - (f - 1)) > SF.EXCLUIR
                and np.isfinite(meta[i, 4]) and np.isfinite(meta[i, 5])]
        exact = [i for i in vent
                 if meta[i, 4] == meta[f - 1, 4]
                 and meta[i, 5] == meta[f - 1, 5]]
        ncaja = npel = ok = 0
        for i in exact:
            b = SF._toca(SF._cajas_m(sec, i), region)
            q = SF._pelota_encima(meta[i], region)
            ncaja += b
            npel += q
            ok += not (b or q)
        print(f"  lado {lado} region {region}: ventana={len(vent)} "
              f"exactos={len(exact)} con caja={ncaja} con pelota={npel} "
              f"validos={ok}")
        med, n, al, mal = SF.fondo_de(sec, f, meta, region)
        print(f"     fondo_de -> n={n} alineado={al} sin_fondo={mal} "
              f"{'FALLO' if med is None else 'ok'}")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["t1595", "t894"]:
        main(a)
