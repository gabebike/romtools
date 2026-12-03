import sys, struct
from pathlib import Path

sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_range

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)

off_pack = rom.to_offset(0x8188A1)
print("=== $81:88A1 Sprite Packer ===")
for ins in disasm_range(rom.data, rom.to_offset, lambda o: 0x8188A1 + (o - off_pack), off_pack, 85, m=0, x=0):
    print(f"{ins.addr:06X}  op={ins.op:02X} {ins.operand.hex(' '):9s}  {ins.text}")
    if ins.mnemo == "RTL":
        break

print("\n=== Callers of JSL $8188A1 (22 A1 88 81) ===")
data = rom.data
idx = 0
while True:
    idx = data.find(b"\x22\xA1\x88\x81", idx)
    if idx < 0:
        break
    bank = idx // 0x8000
    lo = 0x8000 + (idx % 0x8000)
    snes_addr = ((bank + 0x80) << 16) | lo
    print(f"  file_off=0x{idx:06X}  snes=${snes_addr:06X} (bank0=${(bank<<16)|lo:06X})")
    idx += 1
