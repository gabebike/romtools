opcodes = {
    0x64: ("STZ", "dp", 2),
    0x85: ("STA", "dp", 2),
    0xA5: ("LDA", "dp", 2),
    0xC5: ("CMP", "dp", 2),
    0x05: ("ORA", "dp", 2),
    0x25: ("AND", "dp", 2),
    0x45: ("EOR", "dp", 2),
    0x65: ("ADC", "dp", 2),
    0xE5: ("SBC", "dp", 2),

    0x18: ("CLC", "impl", 1),
    0x38: ("SEC", "impl", 1),
    0x60: ("RTS", "impl", 1),
    0x6B: ("RTL", "impl", 1),

    0x90: ("BCC", "rel", 2),
    0xB0: ("BCS", "rel", 2),
    0xF0: ("BEQ", "rel", 2),
    0xD0: ("BNE", "rel", 2),
    0x10: ("BPL", "rel", 2),
    0x30: ("BMI", "rel", 2),
    0x80: ("BRA", "rel", 2),

    0xA9: ("LDA", "imm16", 3),
    0xC9: ("CMP", "imm16", 3),
    0x29: ("AND", "imm16", 3),
    0x09: ("ORA", "imm16", 3),

    0xB9: ("LDA", "abs_y", 3),
    0x99: ("STA", "abs_y", 3),
    0xD9: ("CMP", "abs_y", 3),
    0xF9: ("SBC", "abs_y", 3),
    0x79: ("ADC", "abs_y", 3),
    0x20: ("JSR", "abs", 3),
    0xA2: ("LDX", "imm16", 3),
    0x86: ("STX", "dp", 2),
}

with open("R:/win/smash.sfc", "rb") as f:
    rom = f.read()

offset = 0xC44C
bank = 0x01
addr = 0xC44C

while addr < 0xC4B0:
    b = rom[offset]
    op, mode, length = opcodes.get(b, (f"DB ${b:02X}", "raw", 1))
    if mode == "impl":
        print(f"${bank:02X}:${addr:04X}  {b:02X}           {op}")
    elif mode == "dp":
        arg = rom[offset+1]
        print(f"${bank:02X}:${addr:04X}  {b:02X} {arg:02X}        {op} ${arg:02X}")
    elif mode == "rel":
        arg = rom[offset+1]
        target = addr + 2 + (arg if arg < 0x80 else arg - 256)
        print(f"${bank:02X}:${addr:04X}  {b:02X} {arg:02X}        {op} ${target:04X}")
    elif mode in ["imm16", "abs_y", "abs"]:
        arg = rom[offset+1] | (rom[offset+2] << 8)
        if mode == "imm16":
            print(f"${bank:02X}:${addr:04X}  {b:02X} {rom[offset+1]:02X} {rom[offset+2]:02X}     {op} #${arg:04X}")
        elif mode == "abs_y":
            print(f"${bank:02X}:${addr:04X}  {b:02X} {rom[offset+1]:02X} {rom[offset+2]:02X}     {op} ${arg:04X},Y")
        else:
            print(f"${bank:02X}:${addr:04X}  {b:02X} {rom[offset+1]:02X} {rom[offset+2]:02X}     {op} ${arg:04X}")
    else:
        print(f"${bank:02X}:${addr:04X}  {b:02X}           {op}")
    offset += length
    addr += length
