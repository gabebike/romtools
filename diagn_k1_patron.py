# Diagnostico 2: patron de los degradados de la red de ESTADIO (k1).
# Clasifica cada pixel de la banda en nivel 0 (par base), 1 (+6 en 555),
# 2 (+8 en 555) y mira si el patron se repite cada 8 o cada 16 columnas.
import numpy as np
from PIL import Image
from pathlib import Path

d = Path(r'K:\Documents\Mesen2\LuaScriptData\spc_pistas')
a = np.asarray(Image.open(d / 'comp_k1.png').convert('RGB')).astype(int)

# los cuatro colores base y sus dos variantes claras
PARES = {
    (0, 156, 41): [(49, 206, 90), (66, 222, 107)],
    (90, 132, 115): [(140, 181, 165), (156, 198, 181)],
    (49, 173, 74): [],
    (66, 189, 90): [],
}
print('nivel por fila (x de 10 a 245), . = base, 1 = +6, 2 = +8, ? = otro')
BASES = {(0, 156, 41), (90, 132, 115), (0, 123, 24)}
NIV1 = {(49, 206, 90), (140, 181, 165), (49, 173, 74)}
NIV2 = {(66, 222, 107), (156, 198, 181), (66, 189, 90)}
filas = {}
for y in range(104, 119):
    s = ''
    fila = {}
    for x in range(10, 246):
        c = tuple(int(v) for v in a[y, x])
        if c in BASES:
            s += '.'
            fila[x] = 0
        elif c in NIV1:
            s += '1'
            fila[x] = 1
        elif c in NIV2:
            s += '2'
            fila[x] = 2
        else:
            s += '?'
    filas[y] = fila
    print(f'{y:3d} {s}')
