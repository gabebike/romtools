"""Mapea cada golpe capturado a su bloque ROM (base + id) y resume."""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log")
txt = LOG.read_text(encoding="utf-8", errors="replace").splitlines()

pat = re.compile(
    r"^ENT f=(\d+) A=([0-9A-F]+) Y=([0-9A-F]+) spd=(\d+) b1=(\d+)"
    r" g1=(\d+) g2=(\d+) id=(\d+) char=([0-9A-F]+)")

OFF = (0x17, 0x1B, 0x1F, 0x23)
hits = []
for ln in txt:
    m = pat.match(ln)
    if not m:
        continue
    f, A, Y, spd, b1, g1, g2, idx, char = m.groups()
    A = int(A, 16)
    idx = int(idx)
    slot = idx // 2
    if slot <= 3:
        base = A - OFF[slot]
        o = r.to_offset(0x010000 + base)
        block_id = d[o + 12] if 0 <= o < len(d) else -1
    else:
        base = -1
        block_id = -1
    hits.append(dict(f=int(f), ptr=A, base=base, block=block_id,
                     idx=idx, slot=slot, y=int(Y, 16), char=int(char, 16),
                     spd=int(spd), b1=int(b1), g1=int(g1), g2=int(g2)))

print(f"golpes: {len(hits)}")
print("por Y y bloque:", Counter((h["y"], h["block"]) for h in hits))
print("por bloque:", Counter(h["block"] for h in hits))
print()

grupos = defaultdict(list)
for h in hits:
    grupos[(h["y"], h["block"], h["idx"])].append(h)

print(f"{'Y':>3} {'blk':>3} {'X':>3} {'id':>2} {'n':>3}  spd  Vz  G1  G2")
for k in sorted(grupos):
    y, blk, idx = k
    hs = grupos[k]
    h = hs[0]
    vz = (h["b1"] << 4) & 0xFFF
    if vz & 0x800:
        vz -= 0x1000
    print(f"{y:03X} {blk:3d} {idx:3d} {idx // 2:2d} {len(hs):3d}"
          f"  {h['spd']:3d} {vz:4d} {h['g1']:3d} {h['g2']:3d}")

print()
print("slots >= 4 (punteros fijos):")
for k in sorted(set((h["y"], h["idx"]) for h in hits if h["slot"] > 3)):
    hs = [h for h in hits if (h["y"], h["idx"]) == k]
    h = hs[0]
    vz = (h["b1"] << 4) & 0xFFF
    if vz & 0x800:
        vz -= 0x1000
    print(f"  Y={k[0]:03X} X={k[1]:3d} id={k[1]//2:2d} n={len(hs):2d}"
          f" ptr=${h['ptr']:04X} spd={h['spd']:3d} Vz={vz:4d} g1={h['g1']:3d} g2={h['g2']:3d}")

print()
print("bloques usados y cabecera:")
for blk in sorted(set(h["block"] for h in hits if h["block"] >= 0)):
    o = r.to_offset(0x018000)
    bases = [d[o + 2 * i] | (d[o + 2 * i + 1] << 8) for i in range(26)]
    base = bases[blk]
    ob = r.to_offset(0x010000 + base)
    cab = d[ob:ob + 13]
    print(f"  bloque {blk:2d} base ${base:04X} cab={cab.hex(' ')}")
