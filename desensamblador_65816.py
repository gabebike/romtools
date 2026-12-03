"""
desensamblador_65816.py - Desensamblador y extractor de datos 65816 para Smash Tennis (SNES)
Integrado como motor de ingeniería inversa local (REA) para el clon en Godot 4.7.2.
"""

import struct
import json
import os
import sys

ROM_PATH = r"R:\win\Smash Tennis (Europe).sfc"

# Modos de direccionamiento 65816
# Mapeo de opcodes 65816 standard
OPCODES_65816 = {
    0x00: ("BRK", "imm"), 0x01: ("ORA", "dp_x_ind"), 0x02: ("COP", "imm"), 0x03: ("ORA", "sr_ind_y"),
    0x04: ("TSB", "dp"),  0x05: ("ORA", "dp"),       0x06: ("ASL", "dp"),   0x07: ("ORA", "dp_ind_long"),
    0x08: ("PHP", "imp"), 0x09: ("ORA", "imm"),      0x0A: ("ASL", "acc"),  0x0B: ("PHD", "imp"),
    0x0C: ("TSB", "abs"), 0x0D: ("ORA", "abs"),      0x0E: ("ASL", "abs"),  0x0F: ("ORA", "long"),
    0x10: ("BPL", "rel"), 0x11: ("ORA", "dp_ind_y"), 0x12: ("ORA", "dp_ind"),0x13: ("ORA", "sr_ind_y"),
    0x14: ("TRB", "dp"),  0x15: ("ORA", "dp_x"),     0x16: ("ASL", "dp_x"), 0x17: ("ORA", "dp_ind_long_y"),
    0x18: ("CLC", "imp"), 0x19: ("ORA", "abs_y"),    0x1A: ("INC", "acc"),  0x1B: ("TCS", "imp"),
    0x1C: ("TRB", "abs"), 0x1D: ("ORA", "abs_x"),    0x1E: ("ASL", "abs_x"),0x1F: ("ORA", "long_x"),
    0x20: ("JSR", "abs"), 0x21: ("AND", "dp_x_ind"), 0x22: ("JSL", "long"), 0x23: ("AND", "sr_ind_y"),
    0x24: ("BIT", "dp"),  0x25: ("AND", "dp"),       0x26: ("ROL", "dp"),   0x27: ("AND", "dp_ind_long"),
    0x28: ("PLP", "imp"), 0x29: ("AND", "imm"),      0x2A: ("ROL", "acc"),  0x2B: ("PLD", "imp"),
    0x2C: ("BIT", "abs"), 0x2D: ("AND", "abs"),      0x2E: ("ROL", "abs"),  0x2F: ("AND", "long"),
    0x30: ("BMI", "rel"), 0x31: ("AND", "dp_ind_y"), 0x32: ("AND", "dp_ind"),0x33: ("AND", "sr_ind_y"),
    0x34: ("BIT", "dp_x"),0x35: ("AND", "dp_x"),     0x36: ("ROL", "dp_x"), 0x37: ("AND", "dp_ind_long_y"),
    0x38: ("SEC", "imp"), 0x39: ("AND", "abs_y"),    0x3A: ("DEC", "acc"),  0x3B: ("TSC", "imp"),
    0x3C: ("BIT", "abs_x"),0x3D:("AND", "abs_x"),    0x3E: ("ROL", "abs_x"),0x3F: ("AND", "long_x"),
    0x40: ("RTI", "imp"), 0x41: ("EOR", "dp_x_ind"), 0x42: ("WDM", "imm"),  0x43: ("EOR", "sr_ind_y"),
    0x44: ("MVP", "block"),0x45:("EOR", "dp"),       0x46: ("LSR", "dp"),   0x47: ("EOR", "dp_ind_long"),
    0x48: ("PHA", "imp"), 0x49: ("EOR", "imm"),      0x4A: ("LSR", "acc"),  0x4B: ("PHK", "imp"),
    0x4C: ("JMP", "abs"), 0x4D: ("EOR", "abs"),      0x4E: ("LSR", "abs"),  0x4F: ("EOR", "long"),
    0x50: ("BVC", "rel"), 0x51: ("EOR", "dp_ind_y"), 0x52: ("EOR", "dp_ind"),0x53: ("EOR", "sr_ind_y"),
    0x54: ("MVN", "block"),0x55:("EOR", "dp_x"),     0x56: ("LSR", "dp_x"), 0x57: ("EOR", "dp_ind_long_y"),
    0x58: ("CLI", "imp"), 0x59: ("EOR", "abs_y"),    0x5A: ("PHY", "imp"),  0x5B: ("TCD", "imp"),
    0x5C: ("JML", "long"), 0x5D:("EOR", "abs_x"),    0x5E: ("LSR", "abs_x"),0x5F: ("EOR", "long_x"),
    0x60: ("RTS", "imp"), 0x61: ("ADC", "dp_x_ind"), 0x62: ("PER", "rel16"),0x63: ("ADC", "sr_ind_y"),
    0x64: ("STZ", "dp"),  0x65: ("ADC", "dp"),       0x66: ("ROR", "dp"),   0x67: ("ADC", "dp_ind_long"),
    0x68: ("PLA", "imp"), 0x69: ("ADC", "imm"),      0x6A: ("ROR", "acc"),  0x6B: ("RTL", "imp"),
    0x6C: ("JMP", "ind"), 0x6D: ("ADC", "abs"),      0x6E: ("ROR", "abs"),  0x6F: ("ADC", "long"),
    0x70: ("BVS", "rel"), 0x71: ("ADC", "dp_ind_y"), 0x72: ("ADC", "dp_ind"),0x73: ("ADC", "sr_ind_y"),
    0x74: ("STZ", "dp_x"),0x75: ("ADC", "dp_x"),     0x76: ("ROR", "dp_x"), 0x77: ("ADC", "dp_ind_long_y"),
    0x78: ("SEI", "imp"), 0x79: ("ADC", "abs_y"),    0x7A: ("PLY", "imp"),  0x7B: ("TDC", "imp"),
    0x7C: ("JMP", "ind_x"),0x7D:("ADC", "abs_x"),    0x7E: ("ROR", "abs_x"),0x7F: ("ADC", "long_x"),
    0x80: ("BRA", "rel"), 0x81: ("STA", "dp_x_ind"), 0x82: ("BRL", "rel16"),0x83: ("STA", "sr_ind_y"),
    0x84: ("STY", "dp"),  0x85: ("STA", "dp"),       0x86: ("STX", "dp"),   0x87: ("STA", "dp_ind_long"),
    0x88: ("DEY", "imp"), 0x89: ("BIT", "imm"),      0x8A: ("TXA", "imp"),  0x8B: ("PHB", "imp"),
    0x8C: ("STY", "abs"), 0x8D: ("STA", "abs"),      0x8E: ("STX", "abs"),  0x8F: ("STA", "long"),
    0x90: ("BCC", "rel"), 0x91: ("STA", "dp_ind_y"), 0x92: ("STA", "dp_ind"),0x93: ("STA", "sr_ind_y"),
    0x94: ("STY", "dp_x"),0x95: ("STA", "dp_x"),     0x96: ("STX", "dp_y"), 0x97: ("STA", "dp_ind_long_y"),
    0x98: ("TYA", "imp"), 0x99: ("STA", "abs_y"),    0x9A: ("TXS", "imp"),  0x9B: ("TXY", "imp"),
    0x9C: ("STZ", "abs"), 0x9D: ("STA", "abs_x"),    0x9E: ("STZ", "abs_x"),0x9F: ("STA", "long_x"),
    0xA0: ("LDY", "imm"), 0xA1: ("LDA", "dp_x_ind"), 0xA2: ("LDX", "imm"),  0xA3: ("LDA", "sr_ind_y"),
    0xA4: ("LDY", "dp"),  0xA5: ("LDA", "dp"),       0xA6: ("LDX", "dp"),   0xA7: ("LDA", "dp_ind_long"),
    0xA8: ("TAY", "imp"), 0xA9: ("LDA", "imm"),      0xAA: ("TAX", "imp"),  0xAB: ("PLB", "imp"),
    0xAC: ("LDY", "abs"), 0xAD: ("LDA", "abs"),      0xAE: ("LDX", "abs"),  0xAF: ("LDA", "long"),
    0xB0: ("BCS", "rel"), 0xB1: ("LDA", "dp_ind_y"), 0xB2: ("LDA", "dp_ind"),0xB3: ("LDA", "sr_ind_y"),
    0xB4: ("LDY", "dp_x"),0xB5: ("LDA", "dp_x"),     0xB6: ("LDX", "dp_y"), 0xB7: ("LDA", "dp_ind_long_y"),
    0xB8: ("CLV", "imp"), 0xB9: ("LDA", "abs_y"),    0xBA: ("TSX", "imp"),  0xBB: ("TYX", "imp"),
    0xBC: ("LDY", "abs_x"),0xBD:("LDA", "abs_x"),    0xBE: ("LDX", "abs_y"),0xBF: ("LDA", "long_x"),
    0xC0: ("CPY", "imm"), 0xC1: ("CMP", "dp_x_ind"), 0xC2: ("REP", "imm"),  0xC3: ("CMP", "sr_ind_y"),
    0xC4: ("CPY", "dp"),  0xC5: ("CMP", "dp"),       0xC6: ("DEC", "dp"),   0xC7: ("CMP", "dp_ind_long"),
    0xC8: ("INY", "imp"), 0xC9: ("CMP", "imm"),      0xCA: ("DEX", "imp"),  0xCB: ("WAI", "imp"),
    0xCC: ("CPY", "abs"), 0xCD: ("CMP", "abs"),      0xCE: ("DEC", "abs"),  0xCF: ("CMP", "long"),
    0xD0: ("BNE", "rel"), 0xD1: ("CMP", "dp_ind_y"), 0xD2: ("CMP", "dp_ind"),0xD3: ("CMP", "sr_ind_y"),
    0xD4: ("PEI", "dp_ind"),0xD5:("CMP", "dp_x"),    0xD6: ("DEC", "dp_x"), 0xD7: ("CMP", "dp_ind_long_y"),
    0xD8: ("CLD", "imp"), 0xD9: ("CMP", "abs_y"),    0xDA: ("PHX", "imp"),  0xDB: ("STP", "imp"),
    0xDC: ("JML", "ind_long"),0xDD:("CMP", "abs_x"), 0xDE: ("DEC", "abs_x"),0xDF: ("CMP", "long_x"),
    0xE0: ("CPX", "imm"), 0xE1: ("SBC", "dp_x_ind"), 0xE2: ("SEP", "imm"),  0xE3: ("SBC", "sr_ind_y"),
    0xE4: ("CPX", "dp"),  0xE5: ("SBC", "dp"),       0xE6: ("INC", "dp"),   0xE7: ("SBC", "dp_ind_long"),
    0xE8: ("INX", "imp"), 0xE9: ("SBC", "imm"),      0xEA: ("NOP", "imp"),  0xEB: ("XBA", "imp"),
    0xEC: ("CPX", "abs"), 0xED: ("SBC", "abs"),      0xEE: ("INC", "abs"),  0xEF: ("SBC", "long"),
    0xF0: ("BEQ", "rel"), 0xF1: ("SBC", "dp_ind_y"), 0xF2: ("SBC", "dp_ind"),0xF3: ("SBC", "sr_ind_y"),
    0xF4: ("PEA", "abs"), 0xF5: ("SBC", "dp_x"),     0xF6: ("INC", "dp_x"), 0xF7: ("SBC", "dp_ind_long_y"),
    0xF8: ("SED", "imp"), 0xF9: ("SBC", "abs_y"),    0xFA: ("PLX", "imp"),  0xFB: ("XCE", "imp"),
    0xFC: ("JSR", "ind_x"),0xFD:("SBC", "abs_x"),    0xFE: ("INC", "abs_x"),0xFF: ("SBC", "long_x"),
}


class SNESRom:
    def __init__(self, path=ROM_PATH):
        self.path = path
        with open(path, "rb") as f:
            self.data = f.read()
        self.size = len(self.data)

    def snes_to_pc(self, bank: int, addr: int) -> int:
        """Convierte dirección SNES LoROM ($BB:AAAA) a offset de fichero PC."""
        if addr < 0x8000:
            addr += 0x8000
        return (bank * 0x8000) + (addr - 0x8000)

    def pc_to_snes(self, pc: int) -> tuple[int, int]:
        """Convierte offset de fichero PC a dirección SNES LoROM ($BB:AAAA)."""
        bank = pc // 0x8000
        addr = 0x8000 + (pc % 0x8000)
        return bank, addr

    def leer_bytes(self, bank: int, addr: int, n: int) -> bytes:
        pc = self.snes_to_pc(bank, addr)
        return self.data[pc:pc+n]

    def leer_u8(self, bank: int, addr: int) -> int:
        return self.data[self.snes_to_pc(bank, addr)]

    def leer_u16(self, bank: int, addr: int) -> int:
        pc = self.snes_to_pc(bank, addr)
        return struct.unpack_from("<H", self.data, pc)[0]

    def leer_u24(self, bank: int, addr: int) -> int:
        pc = self.snes_to_pc(bank, addr)
        b = self.data[pc:pc+3]
        return b[0] | (b[1] << 8) | (b[2] << 16)


def desensamblar_bloque(rom: SNESRom, bank: int, start_addr: int, count_inst: int = 50, m_16: bool = False, x_16: bool = False):
    """Desensambla instrucciones 65816 en el banco y dirección especificados."""
    lineas = []
    pc_snes = start_addr
    inst_count = 0

    while inst_count < count_inst and pc_snes < 0x10000:
        file_pc = rom.snes_to_pc(bank, pc_snes)
        if file_pc >= rom.size:
            break

        op = rom.data[file_pc]
        mnemonic, mode = OPCODES_65816.get(op, ("???", "imp"))

        size = 1
        operand_str = ""

        # M y X flags para tamaño inmediato
        imm_size = 2 if (m_16 and mnemonic in ("LDA", "STA", "CMP", "ADC", "SBC", "AND", "ORA", "EOR", "BIT")) else 1
        if x_16 and mnemonic in ("LDX", "LDY", "CPX", "CPY"):
            imm_size = 2

        if mode == "imp" or mode == "acc":
            size = 1
            operand_str = "A" if mode == "acc" else ""
        elif mode == "imm":
            if op in (0xC2, 0xE2):  # REP / SEP siempre 1 byte
                imm_size = 1
            size = 1 + imm_size
            if imm_size == 1:
                val = rom.data[file_pc + 1]
                operand_str = f"#${val:02X}"
                if op == 0xC2:  # REP
                    if val & 0x20: m_16 = True
                    if val & 0x10: x_16 = True
                elif op == 0xE2:  # SEP
                    if val & 0x20: m_16 = False
                    if val & 0x10: x_16 = False
            else:
                val = struct.unpack_from("<H", rom.data, file_pc + 1)[0]
                operand_str = f"#${val:04X}"
        elif mode in ("dp", "dp_x", "dp_y", "dp_ind", "dp_x_ind", "dp_ind_y", "dp_ind_long", "dp_ind_long_y"):
            size = 2
            val = rom.data[file_pc + 1]
            if mode == "dp": operand_str = f"${val:02X}"
            elif mode == "dp_x": operand_str = f"${val:02X},X"
            elif mode == "dp_y": operand_str = f"${val:02X},Y"
            elif mode == "dp_ind": operand_str = f"(${val:02X})"
            elif mode == "dp_x_ind": operand_str = f"(${val:02X},X)"
            elif mode == "dp_ind_y": operand_str = f"(${val:02X}),Y"
            elif mode == "dp_ind_long": operand_str = f"[${val:02X}]"
            elif mode == "dp_ind_long_y": operand_str = f"[${val:02X}],Y"
        elif mode == "rel":
            size = 2
            val = struct.unpack_from("<b", rom.data, file_pc + 1)[0]
            dest = pc_snes + 2 + val
            operand_str = f"${dest:04X}"
        elif mode == "rel16":
            size = 3
            val = struct.unpack_from("<h", rom.data, file_pc + 1)[0]
            dest = pc_snes + 3 + val
            operand_str = f"${dest:04X}"
        elif mode in ("abs", "abs_x", "abs_y", "ind", "ind_x"):
            size = 3
            val = struct.unpack_from("<H", rom.data, file_pc + 1)[0]
            if mode == "abs": operand_str = f"${val:04X}"
            elif mode == "abs_x": operand_str = f"${val:04X},X"
            elif mode == "abs_y": operand_str = f"${val:04X},Y"
            elif mode == "ind": operand_str = f"(${val:04X})"
            elif mode == "ind_x": operand_str = f"(${val:04X},X)"
        elif mode in ("long", "long_x", "ind_long"):
            size = 4
            b = rom.data[file_pc+1:file_pc+4]
            val = b[0] | (b[1] << 8) | (b[2] << 16)
            if mode == "long": operand_str = f"${val:06X}"
            elif mode == "long_x": operand_str = f"${val:06X},X"
            elif mode == "ind_long": operand_str = f"[${val:06X}]"
        elif mode == "block":
            size = 3
            src_b = rom.data[file_pc + 1]
            dst_b = rom.data[file_pc + 2]
            operand_str = f"${src_b:02X}, ${dst_b:02X}"

        raw_bytes = " ".join(f"{b:02X}" for b in rom.data[file_pc:file_pc+size])
        lineas.append(f"${bank:02X}:{pc_snes:04X}  {raw_bytes:<11}  {mnemonic:<4} {operand_str}")

        pc_snes += size
        inst_count += 1
        if mnemonic in ("RTS", "RTL", "RTI", "STP"):
            break

    return "\n".join(lineas)


def extraer_tabla_golpes(rom: SNESRom):
    """Extrae las 24 entradas de la tabla de golpes desde Bank 01 $018DB5."""
    start_pc = rom.snes_to_pc(1, 0x8DB5)
    golpes = []
    for i in range(24):
        offset = start_pc + (i * 32)
        raw = rom.data[offset:offset+32]
        # Formato de nombre: 16 glifos (2 bytes por glifo)
        nombre_raw = raw[:32]
        glifos = [nombre_raw[j] for j in range(0, 32, 2) if nombre_raw[j] != 0x20 and nombre_raw[j] != 0x00]
        nombre_str = "".join(chr(c) if 32 <= c <= 126 else f"[{c:02X}]" for c in glifos)
        golpes.append({
            "indice": i,
            "nombre": nombre_str.strip(),
            "hex": raw.hex()
        })
    return golpes


def extraer_header(rom: SNESRom):
    """Extrae la metadata del header LoROM."""
    pc = 0x007FC0
    header_data = rom.data[pc:pc+64]
    titulo = header_data[:21].decode("latin1", errors="replace").strip()
    map_mode = header_data[0x15]
    rom_type = header_data[0x16]
    rom_size = header_data[0x17]
    sram_size = header_data[0x18]
    checksum = struct.unpack_from("<H", header_data, 0x1E)[0]
    reset_vector = struct.unpack_from("<H", header_data, 0x3C)[0]
    return {
        "titulo": titulo,
        "map_mode": f"0x{map_mode:02X}",
        "rom_size_code": f"0x{rom_size:02X} (1 MB)",
        "checksum": f"0x{checksum:04X}",
        "reset_vector": f"$00:{reset_vector:04X}"
    }


if __name__ == "__main__":
    if not os.path.exists(ROM_PATH):
        print(f"ERROR: ROM no encontrado en {ROM_PATH}")
        sys.exit(1)

    rom = SNESRom()
    hdr = extraer_header(rom)
    print("=== HEADER DEL ROM ===")
    print(json.dumps(hdr, indent=2))

    print("\n=== PRIMERAS 15 INSTRUCCIONES DEL RESET VECTOR ===")
    reset_bank = 0x00
    reset_addr = int(hdr["reset_vector"].split(":")[1], 16)
    print(desensamblar_bloque(rom, reset_bank, reset_addr, count_inst=15))

    print("\n=== TABLA DE GOLPES (PRIMEROS 8 DE 24) ===")
    golpes = extraer_tabla_golpes(rom)
    for g in golpes[:8]:
        print(f"Golpe {g['indice']:02d}: {g['nombre']}")
