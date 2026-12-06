"""Busca llamadas a $B35F y alrededor, y vuelca $7E:86xx vs $7E:0Cxx en la traza."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

print("=" * 88)
print("BUSQUEDA DE JSR/JSL A $B35F (y $B3A0/$B423)")
print("=" * 88)
for target in (0xB35F, 0xB423, 0xB438):
    pats = [(0x20, 'JSR'), (0x22, 'JSL')]
    for op, nom in pats:
        pat = bytes([op, target & 0xFF, target >> 8])
        hits = []
        i = 0
        while True:
            j = d.find(pat, i)
            if j < 0:
                break
            hits.append(j)
            i = j + 1
        if hits:
            for j in hits:
                a = r.offset_to_addr(j)
                print(f"  {nom} ${target:04X} en ${a >> 16:02X}:{a & 0xFFFF:04X}")
        else:
            print(f"  {nom} ${target:04X}: 0")

print()
print("=" * 88)
print("CONTEXTO ALREDEDOR DE CADA LLAMADA")
print("=" * 88)
for target in (0xB35F,):
    for op, nom in ((0x20, 'JSR'), (0x22, 'JSL')):
        pat = bytes([op, target & 0xFF, target >> 8])
        i = 0
        while True:
            j = d.find(pat, i)
            if j < 0:
                break
            i = j + 1
            a = r.offset_to_addr(j)
            ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(a - 40), 14)
            print(f"--- {nom} en ${a >> 16:02X}:{a & 0xFFFF:04X} ---")
            for k in ins:
                o = r.to_offset(k.addr)
                marca = " <<<" if k.addr == a else ""
                print(f"  {k.addr:06X}  {d[o:o + k.size].hex(' '):<12}  {k.text}{marca}")
            print()

print()
print("=" * 88)
print("TRAZA: VALORES DE $1074..$1082 EN EL PRIMER REGISTRO")
print("=" * 88)
T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
raw = T2.read_bytes()
REC = 1093
for idx in (0, 5000, 20000):
    o = idx * REC + 4
    fr = struct.unpack_from("<I", raw, idx * REC)[0]
    print(f"frame {fr}")
    for reg in range(0x1074, 0x1084, 2):
        off = reg - 0x1000
        v1 = raw[o + off] | (raw[o + off + 1] << 8)
        v2 = raw[o + off + 0x30] | (raw[o + off + 1 + 0x30] << 8)
        print(f"  ${reg:04X}: p1={v1:5d} (0x{v1:04X})  p2={v2:5d} (0x{v2:04X})")
