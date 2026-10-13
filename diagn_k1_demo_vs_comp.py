# Diagnostico 6c: el frame f1559 (paneo de la intro) vs la comp (paneo 0).
# Patron aclarado RELATIVO al primer px de damero de cada uno.
import numpy as np
from PIL import Image
from pathlib import Path

BASES = {(0, 156, 41), (90, 132, 115)}
NIV1 = {(49, 206, 90), (140, 181, 165)}
NIV2 = {(66, 222, 107), (156, 198, 181)}
TODOS = BASES | NIV1 | NIV2

# --- el frame del demo, paneado.  La fila del damero se detecta por los
# VERDES del oscuro (la cancha de LODGE no tiene (0,156,41) en su moteado,
# solo el tono claro (90,132,115), asi que contar verdes separa la banda).
a = np.asarray(Image.open(
    Path(r'K:\Documents\Mesen2\LuaScriptData\spc_demo3')
    / 'parte_k4_f001559.png').convert('RGB')).astype(int)
verdes = np.zeros((224, 256), bool)
for c in {(0, 156, 41), (49, 206, 90), (66, 222, 107)}:
    verdes |= (a == c).all(axis=2)
filas = [y for y in range(224) if verdes[y].sum() > 60]
print('filas con damero:', filas[:4], '...', filas[-4:] if filas else '')
y0 = min(filas)
# primera fila: el borde superior de la trama (justo debajo del cable)
xs = np.nonzero(verdes[y0])[0]
print(f'dem0: primera fila de damero {y0}, x de {xs.min()} a {xs.max()}')
patron_demo = {}
for y in filas:
    for x in range(int(xs.min()), 256):
        c = tuple(int(v) for v in a[y, x])
        if c in NIV1:
            patron_demo[(x - int(xs.min()), y - y0)] = 1
        elif c in NIV2:
            patron_demo[(x - int(xs.min()), y - y0)] = 2
print('px aclarados demo:', len(patron_demo))

# --- la comp, paneo 0 (x0 = 10)
b = np.asarray(Image.open(
    Path(r'K:\Documents\Mesen2\LuaScriptData\spc_pistas')
    / 'comp_k1.png').convert('RGB')).astype(int)
patron_comp = {}
for y in range(104, 119):
    for x in range(10, 250):
        c = tuple(int(v) for v in b[y, x])
        if c in NIV1:
            patron_comp[(x - 10, y - 104)] = 1
        elif c in NIV2:
            patron_comp[(x - 10, y - 104)] = 2
print('px aclarados comp:', len(patron_comp))

comunes = set(patron_demo) & set(patron_comp)
iguales = sum(1 for k in comunes if patron_demo[k] == patron_comp[k])
print(f'coinciden en {len(comunes)} posiciones, de ellas {iguales} igual nivel')
print(f'solo demo {len(set(patron_demo) - set(patron_comp))}, '
      f'solo comp {len(set(patron_comp) - set(patron_demo))}')
