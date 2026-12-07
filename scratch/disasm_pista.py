# -*- coding: utf-8 -*-
"""Desensambla los puntos de $012E y la tabla de handlers $02:C3A2."""
from __future__ import annotations
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from snes import SNESRom
from disasm import disasm_range

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

def disasm(addr, n, titulo):
    print()
    print("=" * 92)
    print(f"{titulo}   (${addr >> 16:02X}:{addr & 0xFFFF:04X})")
    print("=" * 92)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, r.to_offset(addr), n)
    for i in ins:
        o = r.to_offset(i.addr)
        print(f"  {i.addr:06X}  {d[o:o + i.size].hex(' '):<12}  {i.text}")

disasm(0x02C340, 45, "dispatch $02:C340 (tabla $C3A2)")
disasm(0x02DD40, 40, "ciclo $02:DD40")
disasm(0x02C140, 40, "init/copia $02:C140")
disasm(0x00EF00, 35, "menu/rand $00:EF00")
disasm(0x02BE20, 30, "store $02:BE20")
disasm(0x02C920, 35, "handler? $02:C920")
disasm(0x02CA90, 45, "handler? $02:CA90")
disasm(0x02CD00, 50, "handler? $02:CD00")
disasm(0x02D0C0, 45, "handler? $02:D0C0")
disasm(0x02D2C0, 35, "handler? $02:D2C0")
disasm(0x02D3C0, 35, "handler? $02:D3C0")
disasm(0x02E140, 30, "handler? $02:E140")
disasm(0x02E320, 60, "handler? $02:E320")
disasm(0x02F140, 30, "handler? $02:F140")