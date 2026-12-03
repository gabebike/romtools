rom_data = open(r"R:\win\Smash Tennis (Europe).sfc", "rb").read()

def pc_offset(bank, addr):
    return (bank * 0x8000) + (addr - 0x8000)

# Let's inspect the routine around 0x996A to 0x9AA0
import subprocess
# We can use python to print hex and inspect branches
start_pc = 0x996A
data = rom_data[start_pc:start_pc+300]

# Simple instruction mapper
# Let's trace addresses and bytes
addr = 0x996A
i = 0
while i < len(data):
    b = data[i]
    print(f"${addr:04X}: {b:02X} ", end="")
    # Check some common opcodes
    if b in (0xAD, 0xBD, 0x8D, 0x9D, 0x20, 0x4C, 0x22, 0x5C, 0xCD, 0xDD, 0xEC): # 3 bytes
        arg = data[i+1] | (data[i+2] << 8)
        print(f"{data[i+1]:02X} {data[i+2]:02X}  (arg=${arg:04X})")
        i += 3
        addr += 3
    elif b in (0xA2, 0xA0, 0xA9, 0xC9, 0xE0, 0xC0): # 2 or 3 bytes (immediate)
        # assuming 16-bit or 8-bit?
        # In this routine we saw 16-bit immediates: A2 CC 00 -> LDX #$00CC
        # Let's check next byte
        arg = data[i+1] | (data[i+2] << 8)
        print(f"{data[i+1]:02X} {data[i+2]:02X}  #${arg:04X}")
        i += 3
        addr += 3
    elif b in (0x90, 0xB0, 0xF0, 0xD0, 0x80, 0x10, 0x30): # branch (2 bytes)
        rel = data[i+1]
        target = addr + 2 + (rel if rel < 128 else rel - 256)
        print(f"{data[i+1]:02X}     branch -> ${target:04X}")
        i += 2
        addr += 2
    elif b in (0x85, 0x64, 0xA5, 0xC5, 0xE5, 0x05, 0x25, 0x45, 0x65): # DP (2 bytes)
        dp = data[i+1]
        print(f"{data[i+1]:02X}     DP ${dp:02X}")
        i += 2
        addr += 2
    elif b in (0x60, 0x6B, 0x18, 0x38, 0x7B, 0xAB, 0x5A, 0x7A, 0x48, 0x68, 0xDA, 0xFA, 0xAA, 0x8A, 0xBA, 0xCA, 0x88, 0xC8, 0xEA): # 1 byte
        print("        implied")
        i += 1
        addr += 1
    else:
        print(f"        unknown")
        i += 1
        addr += 1
