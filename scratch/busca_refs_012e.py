# -*- coding: utf-8 -*-
"""Busca referencias directas a $012E en la ROM LoROM (16 MB de espacio)."""
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
rom = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()
print(f"ROM: {len(rom)} bytes")

def pc_to_snes(pc):
    bank = pc // 0x8000
    addr = 0x8000 + (pc % 0x8000)
    return bank, addr

# opcodes absolutos que pueden llevar $012E como operando
opcodes = {
    0xAD: "LDA", 0x8D: "STA", 0xAE: "LDX", 0x8E: "STX",
    0xCD: "CMP", 0xEC: "CPX", 0xEE: "INC", 0xCE: "DEC",
    0x0D: "ORA", 0x2D: "AND", 0x4D: "EOR", 0x6D: "ADC",
    0xED: "SBC", 0xAC: "LDY", 0x8C: "STY", 0xCC: "CPY",
    0xBD: "LDA", 0x9D: "STA", 0xDD: "CMP", 0xFD: "SBC",
    0xBC: "LDY", 0xB9: "LDA", 0x99: "STA", 0xBE: "LDX",
    0x1D: "ORA", 0x3D: "AND", 0x5D: "EOR", 0x7D: "ADC",
}
hits = []
for i in range(len(rom) - 3):
    if rom[i] in opcodes and rom[i+1] == 0x2E and rom[i+2] == 0x01:
        bank, addr = pc_to_snes(i)
        hits.append((i, bank, addr, opcodes[rom[i]]))
print(f"referencias absolutas a $012E: {len(hits)}")
for pc, bank, addr, mn in hits:
    print(f"  PC ${pc:06X}  ${bank:02X}:{addr:04X}  {mn} $012E")