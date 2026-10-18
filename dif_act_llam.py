# dif_act_llam.py - Diff VRAM f1856 (FL11) vs f1875 (fuerza_llam9) para ver
# exactamente que sube el juego al activar la llamada (tiles? mapa?).
from pathlib import Path
import numpy as np

d1 = Path(r"K:\Documents\Mesen2\LuaScriptData\fl11_pinta")
d2 = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")

a = np.frombuffer((d1 / "vram_1856.bin").read_bytes(), dtype=np.uint8)
b = np.frombuffer((d2 / "vram_llam.bin").read_bytes(), dtype=np.uint8)
assert a.shape == b.shape == (0x10000,)

diff = np.nonzero(a != b)[0]
print(f"{len(diff)} bytes cambiados f1856->f1875")
if len(diff):
    zonas = {}
    for addr in diff:
        z = addr & ~0xFF
        zonas.setdefault(z, []).append(int(addr))
    for z in sorted(zonas):
        print(f"  0x{z:04X}: {len(zonas[z])} B")

# ¿los tiles de FINAL SET (124,159,246...) estaban ya en f1856?
V16 = a
V75 = b


def tile_bytes(V, idx):
    off = 0xA000 + idx * 16
    return bytes(V[off:off + 16])


usados = [122, 124, 125, 159, 174, 176, 189, 194, 195, 196, 204, 205, 206, 207,
          221, 222, 227, 228, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252]
print("\n== presencia de tiles del texto en f1856 vs f1875 ==")
faltan16 = []
for i in usados:
    t16, t75 = tile_bytes(V16, i), tile_bytes(V75, i)
    estado = "iguales" if t16 == t75 else ("vacio->dato" if t16 == b"\x00" * 16 else "CAMBIA")
    if t16 == b"\x00" * 16:
        faltan16.append(i)
    print(f"  tile{i:3d}: {estado}")
print(f"\ntiles vacios en f1856: {faltan16}")

# ¿el mapa 0xD000 filas 22-24 cambio?
print("\n== mapa 0xD000 filas 21..25 en f1856 vs f1875 ==")
for fila in range(21, 26):
    off = 0xD000 + fila * 64
    m16 = a[off:off + 64]
    m75 = b[off:off + 64]
    mismo = np.array_equal(m16, m75)
    print(f"  fila{fila}: {'igual' if mismo else 'CAMBIA'}")
    if not mismo:
        print("    f1856:", [int(x) for x in m16[16:48]])
        print("    f1875:", [int(x) for x in m75[16:48]])
