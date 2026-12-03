"""Sonda interna de traza2.bin: ¿es $1430:$142F el entero de pantalla de y?

Formato (§24.3, 24 bits fijos little-endian):
  y = bytes $142E (frac), $142F (entero baja), $1430 (entero alta)
  x = bytes $142A (frac), $142B (entero baja), $142C (entero alta)
  z = bytes $1432 (frac), $1433 (entero)

Comprueba:
  1. wraps de $142F acompañados de incremento de $1430;
  2. continuidad de y16 dentro de segmentos de juego;
  3. rangos de y16 en los botes (fila de sombra = y16 - 128).
"""
import collections
import struct
from pathlib import Path

TRAZA2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REG = 4 + 1088 + 1
W0 = 0x1000
O_X, O_XH = 0x142B - W0, 0x142C - W0
O_Y, O_YH = 0x142F - W0, 0x1430 - W0
O_Z = 0x1433 - W0
O_VZ = 0x1426 - W0

data = TRAZA2.read_bytes()
n = len(data) // REG

regs = []
for i in range(n):
    off = i * REG
    fr = struct.unpack_from("<I", data, off)[0]
    w = data[off + 4: off + 4 + 1088]
    regs.append((fr, (w[O_XH] << 8) | w[O_X], (w[O_YH] << 8) | w[O_Y],
                 w[O_Z], struct.unpack_from("<h", w, O_VZ)[0]))

print(f"registros {len(regs)}  frames {regs[0][0]}..{regs[-1][0]}")

# 1) wraps de y-baja
ok_wraps = malos_wraps = 0
ejemplo_malo = []
for i in range(len(regs) - 1):
    a, b = regs[i], regs[i + 1]
    ya, yb = a[2] & 0xFF, b[2] & 0xFF
    if ya >= 250 and yb <= 6:
        if b[2] == a[2] + (256 - ya) + yb and (b[2] >> 8) == (a[2] >> 8) + 1:
            ok_wraps += 1
        else:
            malos_wraps += 1
            if len(ejemplo_malo) < 6:
                ejemplo_malo.append((a[0], a[2], b[2]))
print(f"wraps de y con carry correcto: {ok_wraps}  malos: {malos_wraps}")
for e in ejemplo_malo:
    print("   mal wrap fr", e)

# 2) continuidad de y16 (sin contar resets por y=0)
malos = []
resets = 0
for i in range(len(regs) - 1):
    a, b = regs[i], regs[i + 1]
    if a[2] == 0 or b[2] == 0:
        resets += 1
        continue
    if abs(b[2] - a[2]) > 16:
        malos.append((a[0], a[2], b[2]))
print(f"transiciones con y=0 (resets): {resets}  saltos >16 en juego: {len(malos)}")
for m in malos[:12]:
    print("   salto fr", m)

# 3) botes: y16 en el frame del bote
botes = []
for i in range(len(regs) - 1):
    a, b = regs[i], regs[i + 1]
    if a[4] < 0 <= b[4] and b[3] <= 1 and b[2] != 0:
        botes.append((b[0], b[2]))
print(f"\nbotes con y16 valida: {len(botes)}")
hist = collections.Counter((y // 32) * 32 for _, y in botes)
for k in sorted(hist):
    print(f"  y16 {k:3d}-{k+31:3d} (fila {k-128:4d}..{k+31-128:4d}): {hist[k]:3d}")
rango = [y for _, y in botes]
print(f"y16 botes: min {min(rango)} max {max(rango)}")

# 4) rachas crudas alrededor de 3 botes
for fr_obj in (botes[0][0], botes[len(botes) // 2][0], botes[-1][0]):
    print(f"\n--- racha alrededor del bote fr {fr_obj} ---")
    for r in regs:
        if fr_obj - 6 <= r[0] <= fr_obj + 6:
            print(f"  fr {r[0]:>6} x16={r[1]:>5} y16={r[2]:>5} z={r[3]:>3} vz={r[4]:>5}")
