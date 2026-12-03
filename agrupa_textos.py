"""Agrupa las transiciones de texto de textos.log por hash: cada hash distinto
= un render distinto de texto (mismo texto + misma posición)."""
from pathlib import Path
from collections import defaultdict

p = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\textos.log")
grupos = defaultdict(list)
total = 0
for linea in p.read_text(encoding="utf-8", errors="replace").splitlines():
    if not linea.startswith("frame="):
        continue
    total += 1
    partes = dict(x.split("=") for x in linea.split() if "=" in x)
    grupos[partes["hash"]].append(int(partes["frame"]))

print(f"transiciones totales: {total}; hashes distintos: {len(grupos)}")
for h, frames in sorted(grupos.items(), key=lambda kv: -len(kv[1])):
    print(f"  hash {h:>16} n={len(frames):3d} blancos?, primeros frames: {frames[:8]}")
