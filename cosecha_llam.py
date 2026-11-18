# cosecha_llam.py - Decodifica las cadenas de llamada de los dumps FL13
# (mapa 0xD000 filas 22-24) para ampliar el mapa glifo->tile.
from pathlib import Path
import numpy as np

d = Path(r"R:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("vram_*.bin"))

prev = None
vistos = {}
for f in frames:
    V = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    # filas 22-24 del mapa 0xD000 (32 celdas/fila, entradas de 2 B)
    estado = bytes(V[0xD000 + 22 * 64: 0xD000 + 25 * 64])
    if estado != prev:
        # decodifica entradas: tile = t|((a&3)<<8), attr
        entradas = []
        for fila in range(3):
            off = 0xD000 + (22 + fila) * 64
            for c in range(32):
                t, a = V[off + c * 2], V[off + c * 2 + 1]
                tile = t | ((a & 3) << 8)
                entradas.append((tile, a))
        # solo filas 22-23 (texto) y 24 (subrayado)
        f22 = entradas[0:32]
        f23 = entradas[32:64]
        f24 = entradas[64:96]
        activos22 = [(i, t, a) for i, (t, a) in enumerate(f22) if t or a]
        activos23 = [(i, t, a) for i, (t, a) in enumerate(f23) if t or a]
        activos24 = [(i, t, a) for i, (t, a) in enumerate(f24) if t or a]
        clave = (tuple(activos22), tuple(activos23))
        if activos22 or activos23:
            if clave not in vistos:
                vistos[clave] = f
                print(f"f{f}:")
                print("  fila22: " + " ".join(f"{i}:{t}/{a:02X}" for i, t, a in activos22))
                print("  fila23: " + " ".join(f"{i}:{t}/{a:02X}" for i, t, a in activos23))
                if activos24:
                    print("  fila24: " + " ".join(f"{i}:{t}/{a:02X}" for i, t, a in activos24))
        prev = estado

print(f"\n{len(vistos)} estados de texto distintos")
