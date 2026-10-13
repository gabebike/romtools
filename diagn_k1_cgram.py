# Diagnostico 4: los tonos claros de la red de ESTADIO, ¿vienen de la paleta
# (CGRAM) o del color math?  Busca el color base del damero, (0,156,41), en
# el cgram_k1.bin y imprime la fila entera de 16 colores en RGB8.
import numpy as np
from pathlib import Path

d = Path(r'K:\Documents\Mesen2\LuaScriptData\spc_pistas')
cgram = np.fromfile(d / 'cgram_k1.bin', dtype=np.uint8)
assert len(cgram) == 512, len(cgram)
colores = []
for i in range(256):
    c = int(cgram[2 * i]) | (int(cgram[2 * i + 1]) << 8)
    colores.append(tuple(((v << 3) | (v >> 2)) for v in
                         ((c >> 0) & 31, (c >> 5) & 31, (c >> 10) & 31)))
buscar = (0, 156, 41)
donde = [i for i, c in enumerate(colores) if c == buscar]
print('base (0,156,41) en CGRAM:', donde)
for i in donde:
    fila = i // 16
    print(f'--- fila de paleta {fila} (colores {fila*16}..{fila*16+15}):')
    for j in range(16):
        print(f'  [{j:2d}] {colores[fila*16+j]}')
