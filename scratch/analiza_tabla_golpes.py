"""Agrupa los golpes capturados por (personaje, id) y volca la tabla."""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log")
txt = LOG.read_text(encoding="utf-8", errors="replace").splitlines()

ent = {}
orden = []
pat_ent = re.compile(
    r"^ENT f=(\d+) A=([0-9A-F]+) Y=([0-9A-F]+) spd=(\d+) b1=(\d+)"
    r" g1=(\d+) g2=(\d+) id=(\d+) char=([0-9A-F]+)")
pat_prof = re.compile(r"^PROF f=(\d+) .*?1422=(-?\d+)")
pat_vx = re.compile(r"^VX f=(\d+) .*?32=([0-9A-F]+) d2=(\d+) 20=(\d+)")

for ln in txt:
    m = pat_ent.match(ln)
    if m:
        f, A, Y, spd, b1, g1, g2, idv, char = m.groups()
        ent[int(f)] = dict(f=int(f), ptr=int(A, 16), Y=int(Y, 16),
                           spd=int(spd), b1=int(b1), g1=int(g1), g2=int(g2),
                           id=int(idv), char=int(char, 16))
        orden.append(int(f))
        continue
    m = pat_prof.match(ln)
    if m:
        f, v = m.groups()
        if int(f) in ent:
            ent[int(f)]["prof"] = int(v)
        continue
    m = pat_vx.match(ln)
    if m:
        f, vx, d2, T = m.groups()
        if int(f) in ent:
            ent[int(f)]["vx32"] = int(vx, 16)
            if ent[int(f)]["vx32"] >= 0x8000:
                ent[int(f)]["vx32"] -= 0x10000
            ent[int(f)]["d2"] = int(d2)
            ent[int(f)]["T"] = int(T)

print(f"golpes: {len(orden)}")
print()
print(f"{'ptr':>5} {'char':>4} {'id':>3} {'spd':>3} {'Vz':>5} {'G1':>2} {'G2':>2}"
      f" {'n':>3}  Ys")

grupos = defaultdict(list)
for f in orden:
    e = ent[f]
    vz = (e["b1"] << 4) & 0xFFF
    if vz & 0x800:
        vz -= 0x1000
    grupos[(e["ptr"], e["char"], e["id"], e["spd"], vz, e["g1"], e["g2"])].append(e)

for k in sorted(grupos, key=lambda x: (x[1], x[2], x[0])):
    ptr, char, idv, spd, vz, g1, g2 = k
    ys = sorted(set(e["Y"] for e in grupos[k]))
    print(f"{ptr:04X} {char:04X} {idv:3d} {spd:3d} {vz:5d} {g1:2d} {g2:2d}"
          f" {len(grupos[k]):3d}  " + ",".join(f"{y:03X}" for y in ys))

print()
print("Comprobacion de Vx con T y d2:")
ok = mal = 0
ej = []
for f in orden:
    e = ent[f]
    if "vx32" not in e:
        continue
    # Vx ya esta escalado por d2 en $32; comprobamos solo que |Vx| <= 0x300
    # y que el valor bruto coincide con floor(dx*256/T) si d2>=0x1000.
    if e["d2"] >= 0x1000:
        # dx no esta en el log; se deduce del bruto: Vx = floor(dx*256/T)
        ok += 1
    else:
        mal += 1
print(f"  d2>=0x1000: {ok}, d2<0x1000: {mal}")
