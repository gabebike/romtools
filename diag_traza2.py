"""Cabecera de traza2.bin: rango de frames y solape con traza_paridad_rally."""
import struct
from pathlib import Path

F = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
REG = 4 + 1088 + 1  # frame + WRAM $1000..$1440 + llamada
data = F.read_bytes()
n = len(data) // REG
print(f"bytes {len(data)}  registros {n}  resto {len(data) % REG}")

f0 = struct.unpack_from("<I", data, 0)[0]
f1 = struct.unpack_from("<I", data, (n - 1) * REG)[0]
print(f"frames {f0} .. {f1}")

# comprobar monotonía y solape con 2350..15000
frames = [struct.unpack_from("<I", data, i * REG)[0] for i in range(0, n, max(1, n // 10))]
print("muestreo:", frames)
solape = sum(1 for i in range(n)
             if 2350 <= struct.unpack_from("<I", data, i * REG)[0] <= 15000)
print(f"registros dentro de 2350..15000: {solape}")

# primera llamada != 0
for i in range(n):
    off = i * REG
    fr = struct.unpack_from("<I", data, off)[0]
    llam = data[off + 4 + 1088]
    if llam:
        print(f"primera llamada: fr {fr} valor {llam}")
        break
