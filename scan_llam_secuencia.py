# scan_llam_secuencia.py - Secuencia de las bandas de texto del mapa
# 0xD000 (filas 1-3 = marcador, 14-16 = llamadas medias) frame a frame
# (cada 16) en la ventana del NET del demo, para situar cuando aparece
# y desaparece la llamada y cuando cambia el marcador.
# Mide, no supone: imprime firmas (tiles distintos por banda) y las
# celdas con tinta de la banda media.
from pathlib import Path
import sys

import numpy as np

FL13 = Path(r"R:\Documents\Mesen2\LuaScriptData\fl13_cosecha")

def banda_info(v, fila0, nf):
    """Devuelve (tiles_distintos, n_celdas_con_entrada) de las filas
    fila0..fila0+nf-1 del mapa."""
    tiles = set()
    celdas = 0
    for fila in range(fila0, fila0 + nf):
        off = 0xD000 + fila * 64
        for col in range(32):
            t, a = int(v[off + col * 2]), int(v[off + col * 2 + 1])
            tile = t | ((a & 3) << 8)
            if tile:
                tiles.add(tile)
                celdas += 1
    return tiles, celdas


if __name__ == "__main__":
    # uso: python scan_llam_secuencia.py [inicio] [fin]  (default 4640 5140)
    rango0 = int(sys.argv[1]) if len(sys.argv) > 1 else 4640
    rango1 = int(sys.argv[2]) if len(sys.argv) > 2 else 5140
    prev_top, prev_mid = None, None
    for n in range(rango0, rango1, 16):
        p = FL13 / ("vram_%04d.bin" % n)
        if not p.exists():
            print("  f%d: sin dump" % n)
            continue
        v = np.frombuffer(p.read_bytes(), dtype=np.uint8)
        tt, ct = banda_info(v, 1, 3)
        tm, cm = banda_info(v, 14, 3)
        estado_top = (tuple(sorted(tt)), ct)
        estado_mid = (tuple(sorted(tm)), cm)
        marca_t = "" if estado_top == prev_top else "  <TOP CAMBIA>"
        marca_m = "" if estado_mid == prev_mid else "  <MID CAMBIA>"
        print("  f%5d  top:%3d celdas %3d tiles %s  mid:%3d celdas%s%s%s"
              % (n, ct, len(tt), "si" if ct else "no",
                 cm, marca_t, marca_m,
                 ("  tiles=" + ",".join(str(t) for t in sorted(tm)))
                 if estado_mid != prev_mid and cm else ""))
        prev_top, prev_mid = estado_top, estado_mid
