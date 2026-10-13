# Diagnostico 5: que pixeles quedan mal en la banda de la red de las pistas
# con residuo pequeno (resort 52, temple 24, beach 55, mountain 25).
import numpy as np
from PIL import Image
from pathlib import Path

d = Path(r'K:\Documents\Mesen2\LuaScriptData\spc_pistas')
for p, k in [('resort', 0), ('temple', 2), ('beach', 3), ('mountain', 4)]:
    cap = np.asarray(Image.open(f'salida/captura2_{p}_256.png').convert('RGB')).astype(int)
    comp = np.asarray(Image.open(d / f'comp_k{k}.png').convert('RGB')).astype(int)
    ref = np.roll(comp, -1, axis=1)
    mal = (cap[103:119, 7:250] != ref[103:119, 7:250]).any(axis=2)
    print(f'--- {p} (k{k})')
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
        ej = [(x, tuple(int(v) for v in cap[y, x]), tuple(int(v) for v in ref[y, x]))
              for x in xs[:4]]
        print(f'  fila {y}: {n:3d} px  {tramos[:8]}{"..." if len(tramos) > 8 else ""}')
        print(f'          ej {ej}')
