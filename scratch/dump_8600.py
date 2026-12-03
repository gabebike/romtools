rom_data = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

def pc_offset(bank, addr):
    return (bank * 0x8000) + (addr - 0x8000)

base = pc_offset(1, 0x8600)
slice_bytes = rom_data[base:base+0xD0]

print("Dump de $01:8600..$01:86D0 en ROM:")
for i in range(0, len(slice_bytes), 4):
    addr = 0x8600 + i
    b0, b1, b2, b3 = slice_bytes[i:i+4]
    # b1 is signed if Vz
    vz = b1 if b1 < 128 else b1 - 256
    print(f"${addr:04X}: [0x{b0:02X}, 0x{b1:02X}, 0x{b2:02X}, 0x{b3:02X}] -> Spd={b0:>3}, Vz*16={vz*16:>5}, G1={b2:>3}, G2={b3:>3}")
