# comprueba_precarga.py - Comprueba si los tiles grandes de las llamadas
# NET/OUT (513-522, 261-277, 213-218) ya existen en VRAM tras la carga de
# escena (dumps FL12 f1160..) o si aparecen despues (compuestos bajo
# demanda). Determina si la fuente grande se precarga completa en escena.
from pathlib import Path
import numpy as np

fl12 = Path(r"K:\Documents\Mesen2\LuaScriptData\fl12_antes")
fl13 = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
llam = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9")

NET_OUT = [122, 175, 213, 214, 217, 218, 261, 262, 276, 277,
           513, 514, 521, 522]

Vref = np.frombuffer((fl13 / "vram_4848.bin").read_bytes(), dtype=np.uint8)


def tile(V, i):
    off = 0xA000 + i * 16
    return bytes(V[off:off + 16])


ref = {i: tile(Vref, i) for i in NET_OUT}

# ¿el tile esta "vacio" (todo ceros)?
def vacio(tb):
    return tb == b"\x00" * 16


dumps = []
for f in (1160, 1164, 1168, 1172, 1200, 1416):
    p = fl12 / f"vram_{f:04d}.bin"
    if p.exists():
        dumps.append(("fl12", f, np.frombuffer(p.read_bytes(), dtype=np.uint8)))
for f in (1952, 3000, 4840, 4848, 5600):
    p = fl13 / f"vram_{f:04d}.bin"
    if p.exists():
        dumps.append(("fl13", f, np.frombuffer(p.read_bytes(), dtype=np.uint8)))

print(f"{'orig':5} {'frame':>6}  " + " ".join(f"{i:3d}" for i in NET_OUT))
for orig, f, V in dumps:
    fila = []
    for i in NET_OUT:
        tb = tile(V, i)
        if tb == ref[i]:
            fila.append(" ig")
        elif vacio(tb):
            fila.append(" . ")
        else:
            fila.append(" ? ")
    print(f"{orig:5} {f:6d}  " + " ".join(fila))
