"""Analiza Y, target y dx del log de la sonda $B553."""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_b553\b553.log")
txt = LOG.read_text(encoding="utf-8", errors="replace").splitlines()

pat_ent = re.compile(
    r"^ENT f=(\d+) y=([0-9A-F]+) A=([0-9A-F]+) Vz=(-?\d+) z=(\d+)"
    r" g1=(\d+) g2=(\d+) bx=(\d+) by=(\d+) tx0=(\d+) tx1=(\d+)")
pat_div = re.compile(
    r"^(POS|NEG) f=(\d+) y=([0-9A-F]+) .*?T=(\d+) dx=(\d+) Vxabs=(\d+)")

ents = {}
for ln in txt:
    m = pat_ent.match(ln)
    if m:
        (f, y, A, Vz, z, g1, g2, bx, by, tx0, tx1) = m.groups()
        ents[int(f)] = dict(f=int(f), y=int(y, 16), Vz=int(Vz), z=int(z),
                            g1=int(g1), g2=int(g2), bx=int(bx), by=int(by),
                            tx0=int(tx0), tx1=int(tx1))
    m = pat_div.match(ln)
    if m:
        tag, f, y, T, dx, Vx = m.groups()
        e = ents.get(int(f))
        if e:
            e["tag"] = tag
            e["T"] = int(T)
            e["dx"] = int(dx)
            e["Vx"] = int(Vx)

print("Y:", Counter(e["y"] for e in ents.values()))

ok = mal = sin = 0
ejemplos = []
for f, e in sorted(ents.items()):
    if "dx" not in e:
        continue
    if e["y"] == 0:
        tx = e["tx0"]
    elif e["y"] == 0x100:
        tx = e["tx1"]
    else:
        sin += 1
        continue
    esperado = tx - e["bx"]
    if esperado == e["dx"]:
        ok += 1
    else:
        mal += 1
        if len(ejemplos) < 15:
            ejemplos.append((f, e, tx, esperado))

print(f"dx = target - pelota: ok={ok} mal={mal} sin_target={sin}")
for f, e, tx, esperado in ejemplos:
    print(f"  f={f} y={e['y']:03X} bx={e['bx']} tx={tx} esperado={esperado}"
          f" probe_dx={e['dx']} T={e['T']} Vx={e['Vx']}")

print()
print("Vx = floor(|dx|*256/T):")
ok = mal = 0
ej = []
for f, e in sorted(ents.items()):
    if "dx" not in e:
        continue
    calc = (abs(e["dx"]) * 256) // max(1, e["T"])
    if calc == abs(e["Vx"]):
        ok += 1
    else:
        mal += 1
        if len(ej) < 10:
            ej.append((f, e, calc))
print(f"  ok={ok} mal={mal}")
for f, e, calc in ej:
    print(f"  f={f} dx={e['dx']} T={e['T']} Vx={e['Vx']} calc={calc}")
