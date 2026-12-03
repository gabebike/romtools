"""verif_nmi.py - Bytes crudos $00:8354..$00:83D8 (bucle cola VRAM del NMI)
decodificados a mano con flags correctos + busca de escrituras long a los
slots $07F0..$07FC. Para §39.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

ini = 0x0354  # $00:8354
fin = 0x03D8
print("bytes $00:8354..$00:83D8:")
b = d[ini:fin]
for i in range(0, len(b), 16):
    print("  %04X: %s" % (ini + i, b[i:i + 16].hex(" ")))
print()

# desensambla con m/x correctos por tramos (el NMI: M=16 al entrar,
# luego SEP #$20 -> M=8; X segun contexto, asumimos x=1 tras REP #$20
# del epilogo... probamos x=1 y x=0 y comparamos coherencia de saltos)
for (m, x) in ((1, 1), (0, 1), (0, 0)):
    print("--- m=%d x=%d desde $8354 ---" % (m, x))
    try:
        for i in disasm_range(d, r.to_offset, r.offset_to_addr, ini, 90, m=m, x=x):
            o = r.to_offset(i.addr)
            bb = d[o:o + i.size]
            print("  %06X  %-12s  %s" % (i.addr, bb.hex(" "), i.text))
            if i.addr >= 0x0083D8:
                break
    except Exception as e:
        print("  EXC:", e)
    print()

# escrituras long a slots de la cola
print("=== escrituras LONG $7E07F0..$7E07FC ===")
for lo in (0xF0, 0xF2, 0xF4, 0xF6, 0xF8, 0xFA, 0xFC):
    pat = bytes([0x8F, lo, 0x07, 0x7E])   # STA $7E07xx
    i = d.find(pat)
    n = 0
    hits = []
    while i >= 0:
        hits.append(r.offset_to_addr(i))
        n += 1
        i = d.find(pat, i + 1)
    if n:
        print("  STA $7E%04X: %d %s" % (0x0700 + lo, n,
                                        ["$%06X" % h for h in hits[:8]]))
print("(fin)")
