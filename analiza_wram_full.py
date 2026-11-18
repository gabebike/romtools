"""Busca el estado de la pelota en la WRAM completa comparando frames.

Idea: entre 2746 y 2747 la pelota NO se mueve; entre 2747 y 2748 baja 10 px.
Las palabras que cambian solo en el segundo intervalo son candidatas.
"""
from pathlib import Path

import numpy as np

CARP = Path(r"R:\Documents\Mesen2\LuaScriptData\wram_full")
FR = [2746, 2747, 2748, 2749, 2750]
W = {f: np.frombuffer((CARP / f"wram_f{f:05d}.bin").read_bytes(), dtype=np.uint8) for f in FR}


def palabra(f, off):
    return int(W[f][off]) | (int(W[f][off + 1]) << 8)


def palabras(a, b):
    return {i for i in range(0, 131070, 2)
            if W[a][i] != W[b][i] or W[a][i + 1] != W[b][i + 1]}


p1 = palabras(2746, 2747)
p2 = palabras(2747, 2748)
p3 = palabras(2748, 2749)

print(f"palabras cambiadas: 2746->2747={len(p1)} 2747->2748={len(p2)} 2748->2749={len(p3)}")

solo2 = sorted(p2 - p1)
print(f"\nsolo en 2747->2748 ({len(solo2)}):")
for off in solo2:
    vals = [palabra(f, off) for f in FR]
    print(f"  ${off:04X}: {vals}")

comunes = sorted(p1 & p2)
print(f"\nen ambos ({len(comunes)}), primeros 40:")
for off in comunes[:40]:
    vals = [palabra(f, off) for f in FR]
    print(f"  ${off:04X}: {vals}")
