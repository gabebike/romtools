import sys
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

def show(start, end, m=1, x=1):
    off = rom.to_offset(start)
    eoff = rom.to_offset(end)
    bank = (start >> 16) & 0xFF
    print(f"=== ${start:06X}..${end:06X} ===")
    while off < eoff:
        addr = (bank << 16) | (0x8000 + (off % 0x8000))
        ins = disasm_one(data, off, addr, m, x)
        if ins is None:
            off += 1; continue
        print(f"{addr:06X}  {data[off:off+ins.size].hex(' '):12s}  {ins.text}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

# Where is $E99B called/branched from? Check $82:E8E0..$82:E9C0, plus search references to E99B / E950 / E900 in bank 82
show(0x82E8D0, 0x82E940)
print("\n=== Searching JSR/JMP into $E8D0..$E9C0 inside Bank $82 ===")
b82 = data[rom.to_offset(0x828000):rom.to_offset(0x82FFFF)+1]
for i in range(len(b82)-2):
    if b82[i] in (0x20, 0x4C):
        tgt = b82[i+1] | (b82[i+2] << 8)
        if 0xE8D0 <= tgt <= 0xE9BB:
            print(f"  ${0x828000+i:06X}: {'JSR' if b82[i]==0x20 else 'JMP'} ${tgt:04X}")
# Also check $81:D595..D600 and where $81:D2CE / $81:D35A state machine resets or stops
print("\n=== Waiter/Skater State 8 stop condition ($81:D35B..D375) ===")
# Notice earlier in $81:D357..D36E: why CMP #$D000 / BPL?
# Wait: what is 0xFFD0 vs 0xD000? Let's trace with Python integer wrap!
# 16-bit signed: starting $182B around +200..+300: decrement by 3:
# Wait: 0x0000 - 0xD000 = 0x3000 (bit 15 = 0 -> BPL!)
# When $182B becomes negative: e.g. -1 ($FFFF): $FFFF - $D000 = $2FFF (BPL!).
# -64 ($FFC0): $FFC0 - $D000 = $2FC0 (BPL!).
# What if $182B reaches 0xCFFF (-12289)? Wait why would it reach 0xD000? NO! Wait: $0000-$D000 = $3000 (N=0, BPL). Wait: what is `0x00E0 - 0xD000` = `0x30E0` (N=0)! What gives N=1 for CMP #$D000?! ONLY `0x5000..0xCFFF`!
# WAIT A SECOND! Why didn't f=24060 clear $1800, OR did it keep going offscreen left past -64 ($FFC0) invisibly clipped by $81:88A1 (`x < -63`), OR wait — let's check anim_jug/oam.bin around frame 24060 AND 13247 AND 17770!!
