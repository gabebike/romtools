"""Sonda rapida: color de la red y rachas horizontales/verticales en 4 PNG
(2 rectas conocidas, 2 diagonalizadas) para hallar un discriminador de vista."""
from pathlib import Path

import numpy as np
from PIL import Image

D = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3")
casos = ["b_002708.png", "b_033317.png", "b_012594.png", "b_050913.png"]

for nom in casos:
    arr = np.asarray(Image.open(D / nom).convert("RGB"))
    h, w, _ = arr.shape
    # colores mas frecuentes
    flat = arr.reshape(-1, 3)
    cols, cnt = np.unique(flat, axis=0, return_counts=True)
    top = sorted(zip(cnt.tolist(), cols.tolist()), reverse=True)[:6]
    # máximas rachas de un color "verde oscuro" (red/sombra) por fila y columna
    m = (arr[:, :, 1].astype(int) - arr[:, :, 0].astype(int) > 25) & \
        (arr[:, :, 1] > 40) & (arr[:, :, 1] < 160) & (arr[:, :, 2] < 120)

    def max_racha(mask):
        mejor = 0
        for i in range(mask.shape[0]):
            fila = mask[i].astype(np.int8)
            d = np.diff(np.concatenate(([0], fila, [0])))
            ini = np.nonzero(d == 1)[0]
            fin = np.nonzero(d == -1)[0]
            if len(ini):
                mejor = max(mejor, int((fin - ini).max()))
        return mejor

    rh = max_racha(m)
    rv = max_racha(m.T)
    print(f"{nom}: verde_racha_h={rh}  verde_racha_v={rv}  "
          f"top_colores={[(c, tuple(rgb)) for c, rgb in top]}")
