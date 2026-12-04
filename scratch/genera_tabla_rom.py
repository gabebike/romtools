"""Genera la tabla ROM $01:806B..$01:86B0 y valida los 98 registros vivos."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RAIZ / "romtools"))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
o0 = r.to_offset(0x01806B)
o1 = r.to_offset(0x0186B1)
trozo = d[o0:o1]
print(f"longitud: {len(trozo)} bytes (${len(trozo):X})")

# comprobacion de los 26 punteros y sus bases
o = r.to_offset(0x018000)
for i in range(26):
    base = d[o + 2 * i] | (d[o + 2 * i + 1] << 8)
    if base != 0x806B + 0x37 * i:
        print(f"  FALLA bloque {i}: ${base:04X}")
print("26 punteros verificados")

# los 98 registros vivos, leidos por su direccion real
pat = re.compile(
    r"^ENT f=(\d+) A=([0-9A-F]+) Y=([0-9A-F]+) spd=(\d+) b1=(\d+)"
    r" g1=(\d+) g2=(\d+)")
ok = mal = 0
for ln in Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log").read_text(
        encoding="utf-8", errors="replace").splitlines():
    m = pat.match(ln)
    if not m:
        continue
    f, A, Y, spd, b1, g1, g2 = m.groups()
    A = int(A, 16)
    real = tuple(d[r.to_offset(0x010000 + A) + k] for k in range(4))
    if real == (int(spd), int(b1), int(g1), int(g2)):
        ok += 1
    else:
        mal += 1
        print(f"  FALLA f={f} A=${A:04X}: tabla {real}")
print(f"registros vivos: {ok}/{ok + mal}")

lineas = []
for i in range(0, len(trozo), 32):
    lineas.append("    \"" + trozo[i:i + 32].hex() + "\"")
print()
print("HEX = (")
for l in lineas:
    print(l)
print(")")
