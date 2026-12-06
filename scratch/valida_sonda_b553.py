"""Valida la formula exacta de $B553 contra la sonda real sonda_b553."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

LOG = Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_b553\b553.log")
txt = LOG.read_text(encoding="utf-8", errors="replace").splitlines()

entradas = {}
orden = []
for ln in txt:
    m = re.match(r"^(ENT|RET|POS|NEG) f=(\d+) .*?A=([0-9A-F]+) Vz=(-?\d+) z=(\d+)"
                 r" g1=(\d+) g2=(\d+) bx=(\d+) by=(\d+) tx0=(\d+) tx1=(\d+)"
                 r" p1x=(\d+) p1y=(\d+) p2x=(\d+) p2y=(\d+)", ln)
    if not m:
        continue
    tag, f, A, Vz, z, g1, g2, bx, by, tx0, tx1, p1x, p1y, p2x, p2y = m.groups()
    f = int(f)
    rec = dict(tag=tag, f=f, A=int(A, 16), Vz=int(Vz), z=int(z),
               g1=int(g1), g2=int(g2), bx=int(bx), by=int(by),
               tx0=int(tx0), tx1=int(tx1),
               p1x=int(p1x), p1y=int(p1y), p2x=int(p2x), p2y=int(p2y))
    if tag == "ENT":
        entradas[f] = rec
        orden.append(f)
    else:
        entradas.setdefault(f, {})[tag] = rec

print(f"entradas: {len(orden)}")


def div16x8_round(n, d):
    d &= 0xFF
    if d == 0:
        return 0
    q, r = divmod(n & 0xFFFF, d)
    return (q + (1 if r * 2 >= d else 0)) & 0xFFFF


def sqrt_odd(n):
    if n <= 0:
        return 1
    k = 0
    x = 1
    while x <= n:
        k += 1
        x += 2 * k + 1
    return k + 1


def b553(vz, g1, g2, z, mode):
    vz &= 0xFFFF
    g1 &= 0xFF
    g2 &= 0xFF
    z &= 0xFFFF
    if vz & 0x8000:
        # rama negativa: usa g1
        n = (z * ((g1 << 3) & 0xFFFF)) & 0xFFFFFFFF
        avz = (-vz) & 0xFFFF
        x = (avz * 2 + g1) & 0xFFFF
        n = (n + x * x) & 0xFFFFFFFF
        s = sqrt_odd((n >> 8) & 0xFFFF)
        v = (((s << 4) - x) & 0xFFFF) >> 1
        return div16x8_round(v, g1)
    t1 = div16x8_round(vz, g1)
    a = (t1 - 1) & 0xFF
    half = (vz >> 1) & 0xFFFF
    prod = a * (half & 0xFF)
    if mode == 'A_hi8x8':
        add = prod & 0xFF00
    elif mode == 'A_full':
        add = prod & 0xFFFF
    elif mode == 'A_mid':
        add = (prod >> 8) & 0xFFFF
    elif mode == 'A_full16':
        add = (a * half) & 0xFFFF
    else:
        add = 0
    w = (add + z) & 0xFFFF
    n = (w * ((g2 << 3) & 0xFFFF) + g2 * g2) & 0xFFFFFFFF
    s = sqrt_odd((n >> 8) & 0xFFFF)
    v = (((s << 4) - g2) & 0xFFFF) >> 1
    return (div16x8_round(v, g2) + t1) & 0xFFFF


modos = ['A_hi8x8', 'A_full', 'A_mid', 'A_full16']
score = {m: [0, 0] for m in modos}
score_neg = [0, 0]
detalle = []
for f in orden:
    e = entradas[f]
    r = e.get('RET')
    if not r:
        continue
    T = r['A']
    for m in modos:
        t = b553(e['Vz'], e['g1'], e['g2'], e['z'], m)
        if t == T:
            score[m][0] += 1
        else:
            score[m][1] += 1
        if m == 'A_hi8x8':
            detalle.append((f, e, T, t, m))
    if e['Vz'] < 0:
        t = b553(e['Vz'], e['g1'], e['g2'], e['z'], 'A_hi8x8')
        score_neg[0 if t == T else 1] += 1

print()
for m in modos:
    ok, bad = score[m]
    print(f"{m:>9}: {ok:3d}/{ok + bad:3d} = {100 * ok / max(1, ok + bad):5.1f}%")

print(f"rama negativa (Vz<0): {score_neg[0]}/{sum(score_neg)}")

print()
print("Primeros fallos A_hi8x8:")
n = 0
for f, e, T, t, m in detalle:
    if T != t:
        print(f"  f={f} Vz={e['Vz']:5d} z={e['z']:5d} g={e['g1']}/{e['g2']}"
              f" T_rom={T:5d} T_calc={t:5d}")
        n += 1
        if n >= 20:
            break
