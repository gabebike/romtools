# Diagnostico: que pixeles quedan mal en la banda de la red de ESTADIO (k1)
import numpy as np
from PIL import Image
from pathlib import Path

d = Path(r'R:\Documents\Mesen2\LuaScriptData\spc_pistas')
cap = np.asarray(Image.open('salida/captura2_stadium_256.png').convert('RGB')).astype(int)
comp = np.asarray(Image.open(d / 'comp_k1.png').convert('RGB')).astype(int)
ref = np.roll(comp, -1, axis=1)          # la comp esta +1 px en x
mal = (cap[103:119, 7:250] != ref[103:119, 7:250]).any(axis=2)
print('mal por fila (estadio):')
for y in range(103, 119):
    n = int(mal[y - 103].sum())
    if not n:
        continue
    xs = [x + 7 for x in range(243) if mal[y - 103, x]]
    tramos = []
    for x in xs:
        if tramos and x == tramos[-1][1] + 1:
            tramos[-1][1] = x
        else:
            tramos.append([x, x])
    # que colores: el clon pinta uno, la comp el otro
    ej = []
    for x in xs[:6]:
        ej.append((x, tuple(int(v) for v in cap[y, x]), tuple(int(v) for v in ref[y, x])))
    print(f'  fila {y}: {n:4d} px  {len(tramos)} tramos  ej {ej}')
