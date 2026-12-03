rom_data = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

def pc_offset(bank, addr):
    return (bank * 0x8000) + (addr - 0x8000)

start = pc_offset(1, 0xB430)
data = rom_data[start:start+100]

print(f"Bytes at $01:B430: {data.hex(' ')}")

# Let's inspect instructions
# We know 65816 opcodes
addr = 0xB430
i = 0
while i < len(data):
    b = data[i]
    print(f"${addr:04X}: {b:02X} ", end="")
    if b in (0xAD, 0xBD, 0x8D, 0x9D, 0x20, 0x4C, 0x22, 0x5C, 0xCD, 0xDD, 0x9C):
        arg = data[i+1] | (data[i+2] << 8)
        print(f"{data[i+1]:02X} {data[i+2]:02X}  arg=${arg:04X}")
        i += 3; addr += 3
    elif b in (0xA2, 0xA0, 0xA9, 0xC9):
        arg = data[i+1] | (data[i+2] << 8)
        print(f"{data[i+1]:02X} {data[i+2]:02X}  #${arg:04X}")
        i += 3; addr += 3
    elif b in (0x85, 0x64, 0xA5, 0xC5, 0xE5, 0x05, 0x25, 0x45, 0x65, 0xB5, 0xD5):
        dp = data[i+1]
        print(f"{data[i+1]:02X}     DP ${dp:02X}")
        i += 2; addr += 2
    elif b in (0x90, 0xB0, 0xF0, 0xD0, 0x80, 0x10, 0x30):
        rel = data[i+1]
        target = addr + 2 + (rel if rel < 128 else rel - 256)
        print(f"{data[i+1]:02X}     branch -> ${target:04X}")
        i += 2; addr += 2
    elif b in (0xC2, 0xE2):
        print(f"{data[i+1]:02X}     flag ${data[i+1]:02X}")
        i += 2; addr += 2
    else:
        print("        single")
        i += 1; addr += 1
