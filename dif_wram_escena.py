# dif_wram_escena.py - Diff WRAM f1152 vs f1164 (FL12) para localizar el
# buffer donde el juego compone los tiles del texto de llamada durante la
# carga de escena, y ver si contiene las piezas del texto o la fuente.
from pathlib import Path
import numpy as np

d = Path(r"K:\Documents\Mesen2\LuaScriptData\fl12_antes")
a = np.frombuffer((d / "wram_1152.bin").read_bytes(), dtype=np.uint8)
b = np.frombuffer((d / "wram_1164.bin").read_bytes(), dtype=np.uint8)
assert a.shape == b.shape == (0x20000,), (a.shape, b.shape)

diff = np.nonzero(a != b)[0]
print(f"{len(diff)} bytes WRAM cambiados f1152->f1164")
zonas = {}
for addr in diff:
    z = int(addr) & ~0xFF
    zonas.setdefault(z, []).append(int(addr))
for z in sorted(zonas):
    print(f"  7E:{z:04X}: {len(zonas[z])} B")

# ¿aparecen los tiles del texto (122,124,125...) en WRAM?
c = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")
Vf = np.frombuffer((c / "vram_llam.bin").read_bytes(), dtype=np.uint8)

usados = [122, 124, 125, 159, 174, 176, 189, 194, 195, 196, 204, 205, 206, 207,
          221, 222, 227, 228, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252]
tiles = {}
for i in usados:
    off = 0xA000 + i * 16
    tiles[i] = bytes(Vf[off:off + 16])

# busca cada tile en WRAM f1164
print("\n== tiles del texto en WRAM f1164 ==")
for i, tb in tiles.items():
    k = int(np.where((b == tb[0]))[0][0]) if (b == tb[0]).any() else -1
    # busqueda rapida con windows
    hit = None
    if tb[0] != 0:
        cand = np.nonzero(b == tb[0])[0]
        for off in cand:
            if off + 16 <= len(b) and bytes(b[off:off + 16]) == tb:
                hit = int(off)
                break
    print(f"  tile{i:3d}: {'7E:%04X' % hit if hit is not None else 'NO'}")

# busca la secuencia completa de las filas del texto (fila22 mapa)
print("\n== buffers WRAM con datos tipo tile 2bpp (patron de bytes) ==")
# volcado de regiones cambiadas > 32 B para inspeccion manual
for z in sorted(zonas):
    n = len(zonas[z])
    if n >= 32:
        chunk = b[z:z + 256]
        print(f"  7E:{z:04X} ({n} B): {bytes(chunk[:32]).hex()}")
