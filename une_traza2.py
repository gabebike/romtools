"""Une traza2.bin (WRAM completa $1000..$1440, traza_outs2) con la traza de
paridad y comprueba:

  1. que ambas trazas son la misma ejecucion (byte a byte en y/z/vz);
  2. que $1430 es el byte alto de y (y16 = $1430:$142F) por continuidad;
  3. que sprite_y = y16 - z - 128 cuadra con oam_sy en frames visibles.

Si cuadra, y16 da la fila de suelo (sombra) = y16 - 128 sin unwrap.
"""
import csv
import struct
from pathlib import Path

TRAZA2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
PARIDAD = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")
REG = 4 + 1088 + 1
W0 = 0x1000

# offsets dentro del bloque WRAM
O_Y = 0x142F - W0        # y baja (byte bajo del entero de pantalla)
O_YH = 0x1430 - W0       # y alta (byte ALTO: el que falta en la traza de paridad)
O_Z = 0x1433 - W0        # z entero
O_VZ = 0x1426 - W0       # vz s16

# --- cargar traza de paridad ---
par = {}
with PARIDAD.open(newline="") as f:
    for d in csv.DictReader(f):
        par[int(d["frame"])] = d
print(f"paridad: {len(par)} filas {min(par)}..{max(par)}")

# --- escanear traza2 en el rango de la paridad ---
data = TRAZA2.read_bytes()
n = len(data) // REG
iguales = 0
malos = 0
distintos = []
y16_frames = {}
llam = {}
for i in range(n):
    off = i * REG
    fr = struct.unpack_from("<I", data, off)[0]
    if fr < 2350 or fr > 15000:
        continue
    w = data[off + 4: off + 4 + 1088]
    llam[fr] = data[off + 4 + 1088]
    y16_frames[fr] = (w[O_YH] << 8) | w[O_Y]
    p = par.get(fr)
    if p is None:
        continue
    # comparar byte bajo de y, z, vz con la traza de paridad
    if (int(p["ball_y_int"]) == w[O_Y] and int(p["ball_z_int"]) == w[O_Z]
            and int(p["vz"]) == struct.unpack_from("<h", w, O_VZ)[0]):
        iguales += 1
    else:
        malos += 1
        if len(distintos) < 10:
            distintos.append((fr, p["ball_y_int"], w[O_Y], p["ball_z_int"], w[O_Z],
                              p["vz"], struct.unpack_from("<h", w, O_VZ)[0]))

print(f"frames coincidentes byte a byte: {iguales}  distintos: {malos}")
for d in distintos[:10]:
    print("  dif", d)

# --- continuidad de y16 ---
frs = sorted(y16_frames)
saltos = [(frs[i], y16_frames[frs[i]], y16_frames[frs[i + 1]])
          for i in range(len(frs) - 1)
          if abs(y16_frames[frs[i + 1]] - y16_frames[frs[i]]) > 16]
print(f"y16: rangos {min(y16_frames.values())}..{max(y16_frames.values())}  "
      f"saltos >16 px: {len(saltos)}")
for s in saltos[:8]:
    print("  salto fr", s)

# --- validacion sprite_y vs oam_sy (usando traza de paridad para el oam) ---
ok = bad = oculto = 0
ejemplo = []
for fr, y16 in y16_frames.items():
    p = par.get(fr)
    if p is None:
        continue
    oam = int(p["oam_sy"])
    z = int(p["ball_z_int"])
    spr = y16 - z - 128
    if 0 <= spr <= 223:
        if oam == spr or abs(oam - spr) <= 2:
            ok += 1
        else:
            bad += 1
            if len(ejemplo) < 8:
                ejemplo.append((fr, y16, z, spr, oam))
    else:
        oculto += 1
print(f"sprite en pantalla: {ok} cuadra / {bad} no cuadra / {oculto} fuera de pantalla")
for e in ejemplo:
    print("  fr %d y16=%d z=%d spr=%d oam=%d" % e)

# --- llamadas (referee) por frame ---
trans = []
prev = 0
for fr in sorted(llam):
    v = llam[fr]
    if v and not prev:
        trans.append(fr)
    prev = v
print(f"transiciones de llamada en el rango: {len(trans)}  primeras: {trans[:15]}")
