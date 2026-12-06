"""Barrido exhaustivo de variantes de $B553 contra los T medidos."""
from __future__ import annotations

import itertools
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


def div_round_cdf(n, d, ge=True):
    """$808CDF: cociente + 1 si resto >= d>>1 (ge) o > (gt)."""
    d &= 0xFF
    if d == 0:
        return 0
    q, r = divmod(n & 0xFFFF, d)
    half = d >> 1
    if (r >= half) if ge else (r > half):
        q += 1
    return q & 0xFFFF


def raiz(n, mas1):
    if n <= 0:
        return 1 if mas1 else 0
    k = int(math.isqrt(n))
    return (k + 1) if mas1 else k


def suma_P(P, modo):
    """Que valor devuelve $808B65 y se suma a z."""
    if modo == "cero":
        return 0
    if modo == "byte2":
        return (P >> 16) & 0xFF
    if modo == "byte1":
        return (P >> 8) & 0xFF
    if modo == "byte1x256":
        return ((P >> 8) & 0xFF) << 8
    if modo == "byte2x256":
        return ((P >> 16) & 0xFF) << 8
    if modo == "P16":
        return P & 0xFFFF
    if modo == "P24":
        return P & 0xFFFFFF
    if modo == "P_and_FF00":
        return P & 0xFF00
    if modo == "P_and_00FF":
        return P & 0x00FF
    raise ValueError(modo)


def b553(vz, g1, g2, z, modo, mas1, ge_final, ge_t1):
    vz &= 0xFFFF
    g1 &= 0xFF
    g2 &= 0xFF
    z &= 0xFFFF
    if not (vz & 0x8000):
        t1 = div_round_cdf(vz, g1, ge_t1)
        a = (t1 - 1) & 0xFF
        half = (vz >> 1) & 0xFFFF
        P = (a * half) & 0xFFFFFF
        w = (z + suma_P(P, modo)) & 0xFFFF
        n = (w * ((g2 << 3) & 0xFFFF) + g2 * g2) & 0xFFFFFFFF
        s = raiz((n >> 8) & 0xFFFF, mas1)
        v = (((((s << 4) & 0xFFFF) - g2) & 0xFFFF) >> 1)
        q = div_round_cdf(v, g2, ge_final)
        return (t1 + q) & 0xFFFF
    # rama negativa $B5C5
    prod = (z * ((g1 << 3) & 0xFFFF)) & 0xFFFFFFFF
    avz = (-vz) & 0xFFFF
    x = (avz * 2 + g1) & 0xFFFF
    n = (prod + x * x) & 0xFFFFFFFF
    s = raiz((n >> 8) & 0xFFFF, mas1)
    v = (((((s << 4) & 0xFFFF) - x) & 0xFFFF) >> 1)
    q = div_round_cdf(v, g1, ge_final)
    return q & 0xFFFF


modos = ["cero", "byte2", "byte1", "byte1x256", "byte2x256", "P16", "P24",
         "P_and_FF00", "P_and_00FF"]
mejor = []
for modo, mas1, ge_final, ge_t1 in itertools.product(
        modos, (True, False), (True, False), (True, False)):
    ok = 0
    total = 0
    pos_ok = pos_tot = 0
    for f in orden:
        e = entradas[f]
        if "T" not in e:
            continue
        total += 1
        t = b553(e["Vz"], e["g1"], e["g2"], e["z"], modo, mas1, ge_final, ge_t1)
        acierto = t == e["T"]
        ok += acierto
        if not (e["Vz"] & 0x8000):
            pos_tot += 1
            pos_ok += acierto
    mejor.append((ok, total, pos_ok, pos_tot, modo, mas1, ge_final, ge_t1))

mejor.sort(reverse=True)
print(f"{'ok':>4} {'tot':>4} {'pos':>8}  modo         sqrt+1  >=fin  >=T1")
for ok, total, pos_ok, pos_tot, modo, mas1, ge_final, ge_t1 in mejor[:15]:
    print(f"{ok:4d} {total:4d} {pos_ok:3d}/{pos_tot:3d}  {modo:12s} {str(mas1):5s}"
          f"  {str(ge_final):5s}  {str(ge_t1):5s}")

# Detalle del mejor
ok, total, _, _, modo, mas1, ge_final, ge_t1 = mejor[0]
print()
print("Mejor:", modo, "sqrt+1=", mas1, "ge_final=", ge_final, "ge_t1=", ge_t1)
n = 0
for f in orden:
    e = entradas[f]
    if "T" not in e:
        continue
    t = b553(e["Vz"], e["g1"], e["g2"], e["z"], modo, mas1, ge_final, ge_t1)
    if t != e["T"]:
        print(f"  f={f:6d} Vz={e['Vz']:5d} z={e['z']:5d} g={e['g1']}/{e['g2']}"
              f" T_rom={e['T']:5d} T_calc={t:5d}")
        n += 1
        if n >= 25:
            break
