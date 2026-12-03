"""Proyecta los 962 botes de traza3.bin sobre la rejilla del ROM ($7E9000)
y clasifica cada bote con las reglas descubiertas:
  - $01:9775: x16 debe estar en [104,408] (con $0106=1); si no -> sin evento
  - $01:98A7: si x16>=512 o y16>=512 -> estado $D4=17 (OUT fuera de mapa)
  - si no, celda = rejilla[(y16//8)*64 + (x16//8)]:
      0    -> tabla ROM $80C33E (fallback)
      1..9 -> superficie valida (stz $0150)
      >=10 -> dispatch de estados ($94EC) -> logica OUT/rebote de pared
"""
from pathlib import Path

REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin").read_bytes()

REG = 1092  # traza3: 4 frame + 1088 WRAM ($1000..$1440), SIN byte de llamada
n = len(TRAZA) // REG
print(f"registros: {n} (bytes {len(TRAZA)})")

botes = []
for i in range(n):
    off = i * REG
    frame = int.from_bytes(TRAZA[off:off + 4], "little")
    wram = TRAZA[off + 4:off + 4 + 1088]
    # WRAM empieza en $1000 -> offset 0 es $1000
    def w(addr):
        return wram[addr - 0x1000]
    x16 = w(0x142B) | (w(0x142C) << 8)
    y16 = w(0x142F) | (w(0x1430) << 8)
    z = w(0x1433)
    botes.append((frame, x16, y16, z))

# Mapa de conteo sobre la rejilla
mapa = [[0] * 64 for _ in range(64)]
fuera_mapa = 0
fuera_x = 0
for frame, x16, y16, z in botes:
    if x16 >= 512 or y16 >= 512:
        fuera_mapa += 1
        continue
    if not (104 <= x16 <= 408):
        fuera_x += 1
    mapa[y16 // 8][x16 // 8] += 1

print(f"fuera de mapa (x/y>=512): {fuera_mapa}; fuera de franja x [104,408]: {fuera_x}")

# Histograma de valores de rejilla en los botes
hist = {}
for frame, x16, y16, z in botes:
    if x16 >= 512 or y16 >= 512:
        k = "FUERA"
    else:
        k = REJ[(y16 // 8) * 64 + (x16 // 8)]
    hist[k] = hist.get(k, 0) + 1
print("valor rejilla en botes:", dict(sorted(hist.items(), key=lambda kv: str(kv[0]))))

print("\nMapa de botes (cada caracter = 1 bote, max 9; '.' = 0):")
print("     " + "".join(str((c // 10) % 10) for c in range(64)))
print("     " + "".join(str(c % 10) for c in range(64)))
for fila in range(64):
    linea = "".join("." if mapa[fila][c] == 0 else (str(mapa[fila][c]) if mapa[fila][c] < 9 else "#") for c in range(64))
    marca = "" if any(mapa[fila]) else ""
    print(f"{fila:3d} {linea}{marca}")

# Distribucion de y16 y x16 en los botes
ys = sorted(y16 for _, _, y16, _ in botes)
xs = sorted(x16 for _, x16, _, _ in botes)
print(f"\ny16: min {ys[0]} p25 {ys[len(ys)//4]} med {ys[len(ys)//2]} p75 {ys[3*len(ys)//4]} max {ys[-1]}")
print(f"x16: min {xs[0]} p25 {xs[len(xs)//4]} med {xs[len(xs)//2]} p75 {xs[3*len(xs)//4]} max {xs[-1]}")

# Botes por fila (y16//8) y por valor de rejilla
print("\nbotes por fila de celda (y16//8):")
for fila in range(64):
    c = sum(mapa[fila])
    if c:
        print(f"  fila {fila:2d} (y16 {fila*8:3d}-{fila*8+7:3d}): {c}")
