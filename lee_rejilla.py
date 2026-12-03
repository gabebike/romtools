"""Lee rejilla.bin (2 volcados de 4096 B de $7E9000), los compara y dibuja
la rejilla 64x64 en ASCII para ver la forma de la cancha."""
from pathlib import Path

p = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin")
data = p.read_bytes()
print(f"bytes totales: {len(data)}")
a = data[:4096]
b = data[4096:8192] if len(data) >= 8192 else b""
if b:
    print(f"volcados identicos: {a == b}")

hist = {}
for v in a:
    hist[v] = hist.get(v, 0) + 1
print("histograma:", dict(sorted(hist.items())))

# La rejilla se indexa idx = ((y & 0x1F8) << 3) + ((x & 0x1F8) >> 3)
# = (fila_celda * 64 + col_celda), celda = 8x8 unidades de mundo.
# fila_celda = y//8, col_celda = x//8  (y,x en unidades de mundo 0..511)
print("\nRejilla (fila = y//8 de arriba y16=0 a abajo y16=511; col = x//8):")
print("     " + "".join(str((c // 10) % 10) for c in range(64)))
print("     " + "".join(str(c % 10) for c in range(64)))
for fila in range(64):
    linea = "".join(str(a[fila * 64 + col]) for col in range(64))
    print(f"{fila:3d} {linea}")
