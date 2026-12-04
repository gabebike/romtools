"""Comprueba la estructura del despacho $B061 contra los 98 impactos vivos.

No necesita $1074/$1078..: comprueba que el puntero devuelto cae en la base
correcta mas un offset multiple de 4 (los offsets por jugador son 0/4/8/12).
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RAIZ / "romtools"))
from snes import SNESRom  # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# bases de los 26 bloques de personaje
o = r.to_offset(0x018000)
BASES = {d[o + 2 * i] | (d[o + 2 * i + 1] << 8) for i in range(26)}

pat = re.compile(
    r"^ENT f=(\d+) A=([0-9A-F]+) Y=([0-9A-F]+) spd=(\d+) b1=(\d+)"
    r" g1=(\d+) g2=(\d+) id=(\d+) char=([0-9A-F]+) px=(\d+) py=(\d+)"
    r" pz=(\d+) bx=(\d+) by=(\d+) bz=(\d+) tx=(\d+) d2=(\d+)")

filas = []
for ln in Path(r"R:\Documents\Mesen2\LuaScriptData\sonda_tabla_golpes\golpes.log").read_text(
        encoding="utf-8", errors="replace").splitlines():
    m = pat.match(ln)
    if not m:
        continue
    g = m.groups()
    filas.append(dict(f=int(g[0]), A=int(g[1], 16), Y=int(g[2], 16),
                      id=int(g[7]), py=int(g[10]), bz=int(g[14])))

print(f"impactos: {len(filas)}")


def en_bloque(a: int) -> bool:
    return a in BASES


def off4(a: int, base: int) -> bool:
    return 0 <= a - base <= 12 and (a - base) % 4 == 0


ok = mal = 0
por_tipo = Counter()
for h in filas:
    # $10B8,Y = X = 2*id; la tabla $B061 se indexa por bytes, luego el
    # indice de tabla es X/2.
    idx, A, py, bz = h["id"] // 2, h["A"], h["py"], h["bz"]
    tipo = ""
    bien = False
    if 0 <= idx <= 3:
        tipo = "SENSYU bloque personaje"
        off = (0x17, 0x1B, 0x1F, 0x23)[idx]
        bien = en_bloque(A - off)
    elif 4 <= idx <= 7:
        tipo = "fijo $8601.."
        bien = A == 0x8601 + 4 * (idx - 4)
    elif 8 <= idx <= 19:
        r4 = (idx - 8) % 4
        if r4 in (0, 2):
            tipo = "volley $8631"
            bien = off4(A, 0x8631)
        else:
            base_baja = 0x8611 if r4 == 1 else 0x8621
            if bz >= 0x0E:
                tipo = "volley alta $8645"
                bien = off4(A, 0x8645)
            else:
                tipo = "volley baja $%04X" % base_baja
                bien = off4(A, base_baja)
    elif idx in (20, 21):
        if 0xCC <= py < 0x12C:
            tipo = "smash ventana $8605"
            bien = A == 0x8605
        else:
            tipo = "smash bloque personaje"
            bien = en_bloque(A - 0x1B)
    elif idx in (22, 23):
        if 0xCC <= py < 0x12C:
            tipo = "service ventana $860D"
            bien = A == 0x860D
        else:
            tipo = "service bloque personaje"
            bien = en_bloque(A - 0x23)
    elif idx in (24, 26):
        tipo = "fijo $8659"
        bien = A == 0x8659
    elif idx in (25, 27):
        tipo = "fijo $865D"
        bien = A == 0x865D
    elif idx == 28:
        tipo = "fijo $8661 + $107C"
        bien = off4(A, 0x8661)
    elif idx == 29:
        tipo = "fijo $8671 + $107C"
        bien = off4(A, 0x8671)
    elif idx == 30:
        if 4 <= py - 8 < 8:  # $1088 en [8,12)
            tipo = "$86A1 + $1080"
            bien = off4(A, 0x86A1)
        else:
            tipo = "$8681 + $107E"
            bien = off4(A, 0x8681)
    elif idx == 31:
        tipo = "$8691 + $107E"
        bien = off4(A, 0x8691)
    elif idx == 32:
        tipo = "bloque personaje + $0F"
        bien = en_bloque(A - 0x0F)
    elif idx == 33:
        tipo = "bloque personaje + $13"
        bien = en_bloque(A - 0x13)
    else:
        tipo = "fuera de tabla"
        bien = False
    if bien:
        ok += 1
    else:
        mal += 1
        print(f"  FALLA f={h['f']} id={idx} py={py} bz={bz} A=${A:04X} ({tipo})")
    por_tipo[tipo] += 1

print(f"estructura: {ok}/{len(filas)} explicados")
print()
for t, n in por_tipo.most_common():
    print(f"  {n:3d}  {t}")
