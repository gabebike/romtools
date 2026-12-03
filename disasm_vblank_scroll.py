opcodes = {
    0x8D: ("STA", "abs", 3),
    0xAD: ("LDA", "abs", 3),
    0xBD: ("LDA", "abs_x", 3),
    0xB9: ("LDA", "abs_y", 3),
    0x9D: ("STA", "abs_x", 3),
    0x99: ("STA", "abs_y", 3),
    0xA9: ("LDA", "imm16", 3),
    0xA2: ("LDX", "imm16", 3),
    0xA0: ("LDY", "imm16", 3),
    0x85: ("STA", "dp", 2),
    0xA5: ("LDA", "dp", 2),
    0x64: ("STZ", "dp", 2),
    0x9C: ("STZ", "abs", 3),
    0x20: ("JSR", "abs", 3),
    0x4C: ("JMP", "abs", 3),
    0x60: ("RTS", "impl", 1),
    0x6B: ("RTL", "impl", 1),
    0xEB: ("XBA", "impl", 1),
    0x48: ("PHA", "impl", 1),
    0x68: ("PLA", "impl", 1),
}

with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

offset = 0x300
addr = 0x8300
bank = 0

while addr < 0x8360:
    b = rom[offset]
    op, mode, length = opcodes.get(b, (f"DB ${b:02X}", "raw", 1))
    if mode == "impl":
        print(f"${bank:02X}:${addr:04X}  {b:02X}           {op}")
    elif mode == "dp":
        arg = rom[offset+1]
        print(f"${bank:02X}:${addr:04X}  {b:02X} {arg:02X}        {op} ${arg:02X}")
    elif mode in ["abs", "imm16", "abs_x", "abs_y"]:
        arg = rom[offset+1] | (rom[offset+2] << 8)
        if mode == "imm16":
            print(f"${bank:02X}:${addr:04X}  {b:02X} {rom[offset+1]:02X} {rom[offset+2]:02X}     {op} #${arg:04X}")
        elif mode == "abs":
            print(f"${bank:02X}:${addr:04X}  {b:02X} {rom[offset+1]:02X} {rom[offset+2]:02X}     {op} ${arg:04X}")
        elif mode == "abs_x":
            print(f"${bank:02X}:${addr:04X}  {b:02X} {rom[offset+1]:02X} {rom[offset+2]:02X}     {op} ${arg:04X},X")
        else:
            print(f"${bank:02X}:${addr:04X}  {b:02X} {rom[offset+1]:02X} {rom[offset+2]:02X}     {op} ${arg:04X},Y")
    else:
        print(f"${bank:02X}:${addr:04X}  {b:02X}           {op}")
    offset += length
    addr += length
