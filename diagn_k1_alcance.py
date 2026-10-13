# Diagnostico 3: alcance de los pixeles que quedan mal, por pista y banda.
# clon (captura2_*_256) vs comp (+1 alineada). Sirve para ver donde hay arte
# propio (estadio: franjas de luz) ademas de la banda de la red.
import numpy as np
from PIL import Image
from pathlib import Path

d = Path(r'K:\Documents\Mesen2\LuaScriptData\spc_pistas')
M = [('resort', 0), ('stadium', 1), ('temple', 2), ('beach', 3),
     ('mountain', 4), ('grass', 5), ('hard', 6), ('clay', 7)]
bandas = [('grada 0-45', 0, 46), ('lejos 46-102', 46, 103),
          ('red 103-118', 103, 119), ('dentro 119-204', 119, 205),
          ('cerca 205-223', 205, 224)]
cab = f'{"pista":9s} ' + ' '.join(f'{n.split()[0]:>7s}' for n, _, _ in bandas)
print(cab)
for p, k in M:
    cap = np.asarray(Image.open(f'salida/captura2_{p}_256.png').convert('RGB')).astype(int)
    comp = np.asarray(Image.open(d / f'comp_k{k}.png').convert('RGB')).astype(int)
    ref = np.roll(comp, -1, axis=1)
    mal = (cap != ref).any(axis=2)
    fila = []
    for nom, r0, r1 in bandas:
        n = int(mal[r0:r1, 7:250].sum())
        fila.append(f'{n:7d}')
    print(f'{p:9s} ' + ' '.join(fila))
