"""Busca el sprite de la pelota: el que se mueve mas rapido y aparece/desaparece."""
import struct
from pathlib import Path

import numpy as np

CARP = Path(r"K:\Documents\Mesen2\LuaScriptData\fisica")
datos = (CARP / "oam.bin").read_bytes()
paso = 4 + 544
n = len(datos) // paso
frames = np.zeros(n, dtype=np.int64)
oam = np.zeros((n, 544), dtype=np.uint8)
for i in range(n):
    off = i * paso
    frames[i] = struct.unpack_from("<I", datos, off)[0]
    oam[i] = np.frombuffer(datos, dtype=np.uint8, count=544, offset=off + 4)

# sprite -> (x,y) por frame, -1 si apagado
X = np.full((n, 128), -1, dtype=np.int32)
Y = np.full((n, 128), -1, dtype=np.int32)
T = np.full((n, 128), -1, dtype=np.int32)
for i in range(n):
    o = oam[i]
    alta = o[512:544]
    for s in range(128):
        g, k = s // 4, s % 4
        x = int(o[s * 4]) | ((int(alta[g]) >> k) & 1) << 8
        y = int(o[s * 4 + 1])
        if y < 224 and x < 256:
            X[i, s] = x
            Y[i, s] = y
            T[i, s] = int(o[s * 4 + 2])

# velocidad por sprite
vel = np.zeros(128)
saltos = np.zeros(128, dtype=int)
for s in range(128):
    dx = np.diff(X[:, s])
    dy = np.diff(Y[:, s])
    m = (X[1:, s] >= 0) & (X[:-1, s] >= 0)
    if m.any():
        vel[s] = np.max(np.hypot(dx[m], dy[m]))
        saltos[s] = int((np.hypot(dx[m], dy[m]) > 6).sum())
    else:
        vel[s] = 0

orden = np.argsort(-vel)
print("sprites por velocidad maxima (solo con >=2 frames vivos):")
for s in orden[:20]:
    vivos = int((X[:, s] >= 0).sum())
    if vivos < 2:
        continue
    print(f"  slot {s:3d} vivos={vivos:4d} vmax={vel[s]:5.1f} saltos>6px={saltos[s]:3d} "
          f"tiles={sorted(set(T[T[:, s] >= 0, s]))[:6]}")

# el candidato mas rapido: serie
s = int(orden[0])
print(f"\nserie del slot {s}:")
for i in range(0, n, 1):
    if X[i, s] >= 0:
        print(f"  F{frames[i]} x={X[i,s]:3d} y={Y[i,s]:3d} t={T[i,s]:3d}")
