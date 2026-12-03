"""tabla_personajes_golpes.py - Tabla final: por cada personaje (V=0..25),
los parametros REALES de golpe que el despacho $01:B046 resuelve en runtime.

Cadena (medida):
  char = $1070,Y -> V = WRAM[$0110 + 2*V] -> P = ROM[$01:8000 + 2*V]
  $1074,Y = P ; $1078/$107A/$107C/$107E/$1080 = (P+$2B..$2F)*4
  sen = P+$17/$1B/$1F/$23   (SENSYU por personaje)
Despacho: JMP ($B061,X) con X=$10B8,Y -> direccion de 4 bytes
  (leidos de WRAM $7E:0000+dir, espejo de ROM $01:8000..).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def reg(v: int) -> int:
    o = r.to_offset(0x018000 + 2 * v)
    return d[o] | (d[o + 1] << 8)


def blk(addr: int) -> tuple[int, int, int, int]:
    # addr = direccion $8xxx del banco 01 -> file = 0x8000 + (addr & 0x7FFF)
    fo = 0x8000 + (addr & 0x7FFF)
    return d[fo], d[fo + 1], d[fo + 2], d[fo + 3]


def hx(t) -> str:
    return " ".join(f"{b:02X}" for b in t)


print("=" * 100)
print("A) SENSYU POR PERSONAJE (despacho idx 0..3 -> P+$17/$1B/$1F/$23)")
print("   [Spd, Vz, G1, G2]  -  idx 20/21 usan P+$1B, idx 22/23 usan P+$23")
print("=" * 100)
print(f"{'V':>3} {'P':<7} {'0 $17':<12} {'1 $1B':<12} {'2 $1F':<12} {'3 $23':<12} "
      f"{'2B':>3}{'2C':>3}{'2D':>3}{'2E':>3}{'2F':>3}")
seen: dict[tuple, list[int]] = {}
for v in range(26):
    P = reg(v)
    s = [blk(P + k) for k in (0x17, 0x1B, 0x1F, 0x23)]
    f = [blk(P + 0x2B + k)[0] for k in range(5)]
    for i, t in enumerate(s):
        seen.setdefault(t, []).append(v)
    print(f"{v:>3} ${P:04X}  " + "  ".join(hx(t) for t in s) +
          "   " + "".join(f"{x:>3}" for x in f))

print()
print("  -> bloques SENSYU distintos:",
      len(seen), "de 104 (26 x 4);",
      "grupos repetidos:", {hx(k): val for k, val in seen.items() if len(val) > 1})

print()
print("=" * 100)
print("B) OFSETS DE FAMILIA -> DIRECCION RESUELTA POR EL DESPACHO")
print("   $1078=(P+$2B)*4  $107A=(P+$2C)*4  $107C=(P+$2D)*4")
print("   $107E=(P+$2E)*4  $1080=(P+$2F)*4  $1082=(P+$30)*4")
print("=" * 100)
print(f"{'V':>3} {'1078':>6}{'107A':>6}{'107C':>6}{'107E':>6}{'1080':>6}{'1082':>6}   "
      f"{'idx8/10/12.. $8631+':<22}{'idx9 $8611+':<14}{'idx11 $8621+':<14}"
      f"{'idx28 $8661+':<14}{'idx30 $8681+':<14}{'idx30 $86A1+'}")
rows = []
for v in range(26):
    P = reg(v)
    o2b, o2c, o2d, o2e, o2f, o30 = (blk(P + 0x2B + k)[0] * 4 for k in range(6))
    r1 = (0x8631 + o2c) & 0xFFFF
    r2 = (0x8611 + o2b) & 0xFFFF
    r3 = (0x8621 + o2b) & 0xFFFF
    r4 = (0x8661 + o2d) & 0xFFFF
    r5 = (0x8681 + o2e) & 0xFFFF
    r6 = (0x86A1 + o2f) & 0xFFFF
    rows.append((o2b, o2c, o2d, o2e, o2f, o30))
    print(f"{v:>3} {o2b:>6}{o2c:>6}{o2d:>6}{o2e:>6}{o2f:>6}{o30:>6}   "
          f"${r1:04X} {'':<16}${r2:04X}      ${r3:04X}      "
          f"${r4:04X}      ${r5:04X}      ${r6:04X}")

print()
uniq = len(set(rows))
print(f"  -> combinaciones de offsets distintas: {uniq} de 26")
print(f"  -> (2B,2C,2D,2E,2F,30) por personaje:")

print()
print("=" * 100)
print("C) PARAMETROS RESUELTOS (4 bytes) PARA CADA RAMA DEL DESPACHO")
print("=" * 100)
ramas = [
    ("idx 4  KYOUTUU FORE-A", 0x8601, None),
    ("idx 5  KYOUTUU FORE-B", 0x8605, None),
    ("idx 6  KYOUTUU BACK-A", 0x8609, None),
    ("idx 7  KYOUTUU BACK-B", 0x860D, None),
    ("idx 24 fija", 0x8659, None),
    ("idx 25 fija", 0x865D, None),
    ("idx 8/10/12/14/16/18  $8631+$107A", 0x8631, "2C"),
    ("idx 9/13/17 bajo $8611+$1078", 0x8611, "2B"),
    ("idx 11/15/19 bajo $8621+$1078", 0x8621, "2B"),
    ("idx 9/11/13/15/17/19 alto $8645+$107A", 0x8645, "2C"),
    ("idx 28  $8661+$107C", 0x8661, "2D"),
    ("idx 29  $8671+$107C", 0x8671, "2D"),
    ("idx 30  $8681+$107E", 0x8681, "2E"),
    ("idx 31  $8691+$107E", 0x8691, "2E"),
    ("idx 30 alt $86A1+$1080", 0x86A1, "2F"),
]
for nom, base, campo in ramas:
    vals = []
    for v in range(26):
        P = reg(v)
        # campo es '2B'..'2F' -> indice 0..4
        if campo:
            k = {"2B": 0, "2C": 1, "2D": 2, "2E": 3, "2F": 4}[campo]
            off = blk(P + 0x2B + k)[0] * 4
        else:
            off = 0
        t = blk((base + off) & 0xFFFF)
        vals.append((v, t))
    grupos: dict[tuple, list[int]] = {}
    for v, t in vals:
        grupos.setdefault(t, []).append(v)
    print(f"\n  {nom}  -> {len(grupos)} configuracion(es) distintas")
    for t, vs in grupos.items():
        print(f"      [{hx(t)}]  Spd={t[0]:>3} Vz={t[1]:>3} G1={t[2]:>3} G2={t[3]:>3}"
              f"   V={','.join(str(x) for x in vs)}")

print()
print("=" * 100)
print("D) UMBRALES Y RESTO DE ATRIBUTOS POR PERSONAJE (copiados en el init)")
print("   $10A2=P+$32  $10A4=P+$36  $10A6=P+$34  $10A8=P+$35  $10AA=P+$33")
print("   $100C=P+$0A  $10B6=P+$0B  $1010=P+$09  $1016=P+$08")
print("   $101E=(P+$0D)*16  $1022=(P+$0E)*16  $1082=(P+$30)*4")
print("=" * 100)
print(f"{'V':>3} {'08':>4}{'09':>4}{'0A':>4}{'0B':>4}{'0D':>4}{'0E':>4}"
      f"{'30':>4}{'31':>4}{'32':>4}{'33':>4}{'34':>4}{'35':>4}{'36':>4}")
for v in range(26):
    P = reg(v)
    f = [blk(P + k)[0] for k in (0x08, 0x09, 0x0A, 0x0B, 0x0D, 0x0E,
                                 0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x36)]
    print(f"{v:>3} " + "".join(f"{x:>4}" for x in f))

print()
print("=" * 100)
print("E) CUANTOS CAMPOS VARÍAN ENTRE LOS 26")
print("=" * 100)
for k in range(0x37):
    vals = set()
    for v in range(26):
        P = reg(v)
        vals.add(blk(P + k))
    if len(vals) > 1:
        print(f"  P+${k:02X}: {len(vals)} valores distintos -> "
              f"{sorted(hx(t) for t in vals)}")
