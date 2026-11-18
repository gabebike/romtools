# Diagnostico 6b: franjas de LODGE en tres frames con paneo distinto.
# Detecta la banda de la red por sus colores de damero (base + aclarados) y
# compara el patron aclarado RELATIVO al borde izquierdo de la banda.
import numpy as np
from PIL import Image
from pathlib import Path

d = Path(r'R:\Documents\Mesen2\LuaScriptData\spc_demo3')
BASES = {(0, 156, 41), (90, 132, 115)}
NIV1 = {(49, 206, 90), (140, 181, 165)}
NIV2 = {(66, 222, 107), (156, 198, 181)}
TODOS = BASES | NIV1 | NIV2
patrones = {}
for f in ['parte_k4_f001559.png', 'parte_k5_f001679.png', 'parte_k6_f001799.png']:
    a = np.asarray(Image.open(d / f).convert('RGB')).astype(int)
    es_red = np.zeros((224, 256), bool)
    for c in TODOS:
        es_red |= (a == c).all(axis=2)
    # filas con mucha red: la banda son 14 filas seguidas de ~230 px.  Se
    # busca la racha mas larga de filas seguidas, por si una fila de cancha
    # con el tono (90,132,115) se colara con menos de 150 px.
    filas = [y for y in range(224) if es_red[y].sum() > 150]
    if not filas:
        print(f, 'no se ve la banda')
        continue
    racha, mejor = [], []
    for y in filas:
        if racha and y == racha[-1] + 1:
            racha.append(y)
        else:
            if len(racha) > len(mejor):
                mejor = racha
            racha = [y]
    if len(racha) > len(mejor):
        mejor = racha
    y0, y1 = min(mejor), max(mejor)
    xs = np.nonzero(es_red[y0:y1 + 1].any(axis=0))[0]
    x0 = int(xs.min())
    print(f'{f}: banda filas {y0}-{y1} x {x0}-{int(xs.max())} '
          f'(filas rojas: {len(filas)})')
    patron = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, 256):
            c = tuple(int(v) for v in a[y, x])
            if c in NIV1:
                patron[(x - x0, y - y0)] = 1
            elif c in NIV2:
                patron[(x - x0, y - y0)] = 2
    patrones[f] = (patron, y0, x0)
    print(f'   px aclarados: {len(patron)}')
fs = list(patrones)
for i in range(len(fs)):
    for j in range(i + 1, len(fs)):
        pa = patrones[fs[i]][0]
        pb = patrones[fs[j]][0]
        comunes = set(pa) & set(pb)
        iguales = sum(1 for k in comunes if pa[k] == pb[k])
        print(f'{fs[i][7:12]} vs {fs[j][7:12]}: comunes={len(comunes)} '
              f'iguales={iguales} solo_a={len(set(pa) - set(pb))} '
              f'solo_b={len(set(pb) - set(pa))}')
