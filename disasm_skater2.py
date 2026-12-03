import sys, struct
sys.path.insert(0, r"R:\Documents\Proyecto predeterminado\romtools")
from snes import SNESRom
from disasm import disasm_one

ROM = r"R:\win\Smash Tennis (Europe).sfc"
rom = SNESRom(ROM)
data = rom.data

def trace_clean(start_snes, count, m=0, x=0):
    off = rom.to_offset(start_snes)
    print(f"=== ${start_snes:06X} (m={m} x={x}) ===")
    for _ in range(count):
        bank = off // 0x8000
        addr = ((bank + 0x80) << 16) | (0x8000 + (off % 0x8000))
        ins = disasm_one(data, off, addr, m, x)
        if ins is None:
            print(f"{addr:06X}  .DB ${data[off]:02X}")
            off += 1
            continue
        raw = data[off:off+ins.size].hex(' ')
        print(f"{addr:06X}  {raw:12s}  {ins.text}")
        if ins.op in (0xC2, 0xE2):
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size

# Check jump table and routine entry BEFORE $81:D2B0, plus $81:D250..$81:D3A5!
trace_clean(0x81D240, 120, m=1, x=1)
print()
trace_clean(0x81D260, 120, m=1, x=1)
print()
trace_clean(0x81D380, 40, m=1, x=1)

# Dump raw bytes of $81:D260..$81:D300 to see state machine jump table, etc.
# Wait: remember in disasm.py, m=1 means 16-bit in disasm.py (`BIT_M: if op==0xC2 REP -> m_after=1`, `SEP -> m_after=0`)!!
# WAIT LOOK AT DISASM.PY LINE 265:
# In disasm.py, m=1 IS 16-bit, m=0 IS 8-bit! Earlier I passed m=0 to disasm_skater.py so 16-bit immediates were decoded as 8-bit!
# Good catch! Let's re-run with m=1, x=1!
