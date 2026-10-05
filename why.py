"""why.py - Por que el bucle de desensamblado no imprime NADA.

Sospecha: el while se sale por la primera iteracion. Hay que imprimir el
estado de entrada en vez de suponer.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import O, LEN, disasm_one, BIT_M, BIT_X  # noqa: E402

MIN_RUN = 12
r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data

filler = bytearray(len(d))
i = 0
while i < len(d):
    v = d[i]
    j = i
    while j < len(d) and d[j] == v:
        j += 1
    if (j - i) >= MIN_RUN:
        for k in range(i, j):
            filler[k] = 1
    i = j

RET = {0x60, 0x6B, 0x40, 0xDB, 0xFC}
SLOTS = {0x1D90, 0x1D92, 0x1D94, 0x1D96, 0x1D98, 0x1D9A, 0x1D9C, 0x1D9E}

# los 26 accesos a SLOT:(bytea, offset de fichero)
hits = []
for bnk in range(0x10):
    base = bnk * 0x8000
    o = base
    m, x = 1, 1
    while o < base + 0x8000:
        if filler[o]:
            o += 1
            continue
        op = d[o]
        if op not in O:
            o += 1
            continue
        modo = O[op][1]
        nn = LEN[modo]
        if nn == -1:
            nn = 2 if m else 1
        if modo in ('m', 'm.x', 'm.y') and nn == 2:
            v = d[o + 1] | (d[o + 2] << 8)
            if v in SLOTS:
                hits.append((bnk, o, v, d[o], d[o + 1], d[o + 2]))
        if op in (0xC2, 0xE2):
            mask = d[o + 1]
            if op == 0xC2:
                m = 0 if (mask & BIT_M) else m
                x = 0 if (mask & BIT_X) else x
            else:
                m = 1 if (mask & BIT_M) else m
                x = 1 if (mask & BIT_X) else x
        o += 1 + nn

print(f"{len(hits)} accesos a SLOT")
print()
print("banco  offset     addr       bytes      destino")
for bnk, o, v, b0, b1, b2 in hits:
    addr = (bnk << 16) | (0x8000 + (o - bnk * 0x8000))
    print(f"  {bnk:02X}   ${o:06X}  ${addr:06X}  {b0:02X} {b1:02X} {b2:02X}"
          f"   -> ${v:04X}")

print()
print("=" * 78)
print("DESENSAMBLAR DESDE CADA ACCESO (10 antes)")
print("=" * 78)
for bnk, o, v, *_ in hits[:4]:
    addr_o = (bnk << 16) | (0x8000 + (o - bnk * 0x8000))
    print(f"\n--- acceso a ${v:04X} en ${addr_o:06X} (offset ${o:06X}) ---")
    ini = o - 24
    if ini < bnk * 0x8000:
        ini = bnk * 0x8000
    m, x = 1, 1
    p = ini
    while p <= o:
        if filler[p]:
            print(f"    {p:06X}  <relleno>")
            p += 1
            continue
        log = (bnk << 16) | (0x8000 + (p - bnk * 0x8000))
        ins = disasm_one(d, p, log, m, x)
        if ins is None:
            print(f"    {log:06X}  opcode {d[p]:02X} ??")
            p += 1
            continue
        raw = d[p:p + ins.size].hex(' ')
        flag = '  <<<' if p == o else ''
        print(f"    {log:06X}  {raw:<9} {ins.text}{flag}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        p += ins.size