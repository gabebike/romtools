"""¿Se mueve la camara durante el partido?  Se sigue la linea blanca de fondo.

Se detectan las filas con muchos pixeles blancos (lineas de la pista) y se
compara su posicion frame a frame: si la camara panea, las filas se mueven.
"""
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\fisica2")


def main():
    filas_pico = []
    for f in range(2600, 3000, 2):
        p = CARP / f"f{f:05d}.png"
        if not p.exists():
            continue
        im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
        blanco = (im[:, :, 0] > 240) & (im[:, :, 1] > 240) & (im[:, :, 2] > 240)
        cuenta = blanco.sum(axis=1)
        # las filas de linea tienen muchos pixeles blancos
        picos = [y for y in range(1, 223) if cuenta[y] > 30 and cuenta[y] >= cuenta[y - 1]
                 and cuenta[y] >= cuenta[y + 1]]
        filas_pico.append((f, picos[:6]))

    for f, p in filas_pico[:18]:
        print(f"F{f}: {p}")

    # ¿cambian las filas de la linea a lo largo del tiempo?
    con = [p for _, p in filas_pico if len(p) >= 2]
    print(f"\nframes con >=2 lineas: {len(con)}/{len(filas_pico)}")
    if con:
        prim = Counter(p[0] for p in con)
        print("fila de la primera linea (mas comun):", prim.most_common(6))
        seg = Counter(p[1] for p in con)
        print("fila de la segunda linea (mas comun):", seg.most_common(6))
        print(f"rango primera: {min(p[0] for p in con)}..{max(p[0] for p in con)}")
        print(f"rango segunda: {min(p[1] for p in con)}..{max(p[1] for p in con)}")


if __name__ == "__main__":
    main()
