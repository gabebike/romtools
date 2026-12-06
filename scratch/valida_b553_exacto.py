"""Valida la formula EXACTA de $B553 (con B preservado y SBC con acarreo 0)."""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_b553\b553.log")
txt = LOG.read_text(encoding="utf-8", errors="replace").splitlines()

entradas = {}
orden = []
pat = re.compile(
    r"^(ENT|RET|POS|NEG) f=(\d+) .*?A=([0-9A-F]+) Vz=(-?\d+) z=(\d+)"
    r" g1=(\d+) g2=(\d+)")
for ln in txt:
    m = pat.match(ln)
    if not m:
        continue
    tag, f, A, Vz, z, g1, g2 = m.groups()
    f = int(f)
    if tag == "ENT":
        entradas[f] = dict(f=f, Vz=int(Vz), z=int(z), g1=int(g1), g2=int(g2))
        orden.append(f)
    elif tag == "RET":
        entradas[f]["T"] = int(A, 16)


def rnd(n, d):
    """$808CDF: q + 1 si resto >= d>>1."""
    d &= 0xFF
    if d == 0:
        return 0
    q, r = divmod(n & 0xFFFF, d)
    return (q + (1 if r >= (d >> 1) else 0)) & 0xFFFF


def raiz(n):
    """$808D73: floor(sqrt(n)) + 1."""
    return math.isqrt(n & 0xFFFF) + 1


def b553(vz, g1, g2, z):
    vz &= 0xFFFF
    g1 &= 0xFF
    g2 &= 0xFF
    z &= 0xFFFF
    if not (vz & 0x8000):
        t1 = rnd(vz, g1)
        a = (t1 - 1) & 0xFF
        half = (vz >> 1) & 0xFFFF
        # $808B65: primer producto parcial a * (byte bajo de half) -> B
        P1 = (a * (half & 0xFF)) & 0xFFFF
        A = P1 & 0xFF00             # B preservado (0x1A00, 0x0100, ...)
        w = (z + A) & 0xFFFF
        n = (w * ((g2 << 3) & 0xFFFF) + g2 * g2) & 0xFFFFFFFF
        s = raiz((n >> 8) & 0xFFFF)
        v = ((((s << 4) & 0xFFFF) - g2 - 1) & 0xFFFF) >> 1
        q = rnd(v, g2)
        return (t1 + q) & 0xFFFF
    prod = (z * ((g1 << 3) & 0xFFFF)) & 0xFFFFFFFF
    avz = (-vz) & 0xFFFF
    x = (avz * 2 + g1) & 0xFFFF
    n = (prod + x * x) & 0xFFFFFFFF
    s = raiz((n >> 8) & 0xFFFF)
    v = ((((s << 4) & 0xFFFF) - x - 1) & 0xFFFF) >> 1
    return rnd(v, g1)


ok = 0
total = 0
pos_ok = pos_tot = 0
neg_ok = neg_tot = 0
fallos = []
for f in orden:
    e = entradas[f]
    if "T" not in e:
        continue
    total += 1
    t = b553(e["Vz"], e["g1"], e["g2"], e["z"])
    acierto = t == e["T"]
    ok += acierto
    if e["Vz"] & 0x8000:
        neg_tot += 1
        neg_ok += acierto
    else:
        pos_tot += 1
        pos_ok += acierto
    if not acierto:
        fallos.append((f, e, t))

print(f"TOTAL {ok}/{total} = {100 * ok / total:.2f}%")
print(f"positiva {pos_ok}/{pos_tot}   negativa {neg_ok}/{neg_tot}")
print()
for f, e, t in fallos[:20]:
    print(f"  f={f:6d} Vz={e['Vz']:5d} z={e['z']:5d} g={e['g1']}/{e['g2']}"
          f" T_rom={e['T']:5d} T_calc={t:5d}")
