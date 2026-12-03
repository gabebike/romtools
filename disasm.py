"""
disasm.py - Desensamblador 65816 (SNES) con seguimiento de flags M/X.

Motor: barrido lineal que mantiene el estado de tamano de acumulador e indice,
necesario porque las longitudes de operando dependen de REP/SEP. Ejemplo real
encontrado en este ROM:

    C2 20        REP #$20      -> A/X pasan a 16 bits
    B9 96 10     LDA $1096     -> operando absoluto, 2 bytes
    A2 00 00     LDX #$0000    -> inmediato de 2 bytes (y no de 1)

Un desensamblador que no siga M/X se desalinea en cuanto aparece un SEP.

Modos: (nombre, numero de bytes de operando, depende_de)
"""
from __future__ import annotations

# --- tabla de opcodes 65816 -------------------------------------------------
# (mnemonico, modo)
O: dict[int, tuple[str, str]] = {
    0x00: ('BRK', 'sig'), 0x01: ('ORA', '(d,x)'), 0x02: ('COP', 'sig'),
    0x03: ('ORA', 'd,s'), 0x04: ('TSB', 'd'),    0x05: ('ORA', 'd'),
    0x06: ('ASL', 'd'),   0x07: ('ORA', '[d]'),  0x08: ('PHP', 'imp'),
    0x09: ('ORA', 'imm'), 0x0A: ('ASL', 'acc'), 0x0B: ('PHD', 'imp'),
    0x0C: ('TSB', 'm'),   0x0D: ('ORA', 'm'),   0x0E: ('ASL', 'm'),
    0x0F: ('ORA', 'l'),

    0x10: ('BPL', 'rel8'), 0x11: ('ORA', '(d),y'), 0x12: ('ORA', '(d)'),
    0x13: ('ORA', '(d,s),y'), 0x14: ('TRB', 'd'), 0x15: ('ORA', 'd,x'),
    0x16: ('ASL', 'd,x'), 0x17: ('ORA', '[d],y'), 0x18: ('CLC', 'imp'),
    0x19: ('ORA', 'm,y'), 0x1A: ('INC', 'acc'), 0x1B: ('TCS', 'imp'),
    0x1C: ('TRB', 'm'),   0x1D: ('ORA', 'm,x'), 0x1E: ('ASL', 'm,x'),
    0x1F: ('ORA', 'l,x'),

    0x20: ('JSR', 'm'),   0x21: ('AND', '(d,x)'), 0x22: ('JSL', 'l'),
    0x23: ('AND', 'd,s'), 0x24: ('BIT', 'd'),    0x25: ('AND', 'd'),
    0x26: ('ROL', 'd'),   0x27: ('AND', '[d]'),  0x28: ('PLP', 'imp'),
    0x29: ('AND', 'imm'), 0x2A: ('ROL', 'acc'), 0x2B: ('PLD', 'imp'),
    0x2C: ('BIT', 'm'),   0x2D: ('AND', 'm'),   0x2E: ('ROL', 'm'),
    0x2F: ('AND', 'l'),

    0x30: ('BMI', 'rel8'), 0x31: ('AND', '(d),y'), 0x32: ('AND', '(d)'),
    0x33: ('AND', '(d,s),y'), 0x34: ('BIT', 'd,x'), 0x35: ('AND', 'd,x'),
    0x36: ('ROL', 'd,x'), 0x37: ('AND', '[d],y'), 0x38: ('SEC', 'imp'),
    0x39: ('AND', 'm,y'), 0x3A: ('DEC', 'acc'), 0x3B: ('TSC', 'imp'),
    0x3C: ('BIT', 'm,x'), 0x3D: ('AND', 'm,x'), 0x3E: ('ROL', 'm,x'),
    0x3F: ('AND', 'l,x'),

    0x40: ('RTI', 'imp'), 0x41: ('EOR', '(d,x)'), 0x42: ('WDM', 'wdm'),
    0x43: ('EOR', 'd,s'), 0x44: ('MVP', 'blk'),  0x45: ('EOR', 'd'),
    0x46: ('LSR', 'd'),   0x47: ('EOR', '[d]'),  0x48: ('PHA', 'imp'),
    0x49: ('EOR', 'imm'), 0x4A: ('LSR', 'acc'), 0x4B: ('PHK', 'imp'),
    0x4C: ('JMP', 'm'),   0x4D: ('EOR', 'm'),   0x4E: ('LSR', 'm'),
    0x4F: ('EOR', 'l'),

    0x50: ('BVC', 'rel8'), 0x51: ('EOR', '(d),y'), 0x52: ('EOR', '(d)'),
    0x53: ('EOR', '(d,s),y'), 0x54: ('MVN', 'blk'), 0x55: ('EOR', 'd,x'),
    0x56: ('LSR', 'd,x'), 0x57: ('EOR', '[d],y'), 0x58: ('CLI', 'imp'),
    0x59: ('EOR', 'm,y'), 0x5A: ('PHY', 'imp'), 0x5B: ('TCD', 'imp'),
    0x5C: ('JML', 'l'),   0x5D: ('EOR', 'm,x'), 0x5E: ('LSR', 'm,x'),
    0x5F: ('EOR', 'l,x'),

    0x60: ('RTS', 'imp'), 0x61: ('ADC', '(d,x)'), 0x62: ('PER', 'rel16'),
    0x63: ('ADC', 'd,s'), 0x64: ('STZ', 'd'),    0x65: ('ADC', 'd'),
    0x66: ('ROR', 'd'),   0x67: ('ADC', '[d]'),  0x68: ('PLA', 'imp'),
    0x69: ('ADC', 'imm'), 0x6A: ('ROR', 'acc'), 0x6B: ('RTL', 'imp'),
    0x6C: ('JMP', '(m)'), 0x6D: ('ADC', 'm'),   0x6E: ('ROR', 'm'),
    0x6F: ('ADC', 'l'),

    0x70: ('BVS', 'rel8'), 0x71: ('ADC', '(d),y'), 0x72: ('ADC', '(d)'),
    0x73: ('ADC', '(d,s),y'), 0x74: ('STZ', 'd,x'), 0x75: ('ADC', 'd,x'),
    # OJO columna x6: 0x66/0x76 son ROR dp / ROR dp,X (no INC).
    # Y la columna x8 del 65816 conserva el layout clasico del 65C02:
    # 0x78 = SEI y el ADC abs,Y vive en 0x79, no al reves.
    0x76: ('ROR', 'd,x'), 0x77: ('ADC', '[d],y'), 0x78: ('SEI', 'imp'),
    0x79: ('ADC', 'm,y'), 0x7A: ('PLY', 'imp'), 0x7B: ('TDC', 'imp'),
    0x7C: ('JMP', '(m,x)'), 0x7D: ('ADC', 'm,x'), 0x7E: ('ROR', 'm,x'),
    0x7F: ('ADC', 'l,x'),

    0x80: ('BRA', 'rel8'), 0x81: ('STA', '(d,x)'), 0x82: ('BRL', 'rel16'),
    0x83: ('STA', 'd,s'), 0x84: ('STY', 'd'),    0x85: ('STA', 'd'),
    0x86: ('STX', 'd'),   0x87: ('STA', '[d]'),  0x88: ('DEY', 'imp'),
    0x89: ('BIT', 'imm'), 0x8A: ('TXA', 'imp'), 0x8B: ('PHB', 'imp'),
    0x8C: ('STY', 'm'),   0x8D: ('STA', 'm'),    0x8E: ('STX', 'm'),
    0x8F: ('STA', 'l'),

    0x90: ('BCC', 'rel8'), 0x91: ('STA', '(d),y'), 0x92: ('STA', '(d)'),
    0x93: ('STA', '(d,s),y'), 0x94: ('STY', 'd,x'), 0x95: ('STA', 'd,x'),
    0x96: ('STX', 'd,y'), 0x97: ('STA', '[d],y'), 0x98: ('TYA', 'imp'),
    0x99: ('STA', 'm,y'), 0x9A: ('TXS', 'imp'), 0x9B: ('TXY', 'imp'),
    0x9C: ('STZ', 'm'),   0x9D: ('STA', 'm,x'), 0x9E: ('STZ', 'm,x'),
    0x9F: ('STA', 'l,x'),

    0xA0: ('LDY', 'imm'), 0xA1: ('LDA', '(d,x)'), 0xA2: ('LDX', 'imm'),
    0xA3: ('LDA', 'd,s'), 0xA4: ('LDY', 'd'),    0xA5: ('LDA', 'd'),
    0xA6: ('LDX', 'd'),   0xA7: ('LDA', '[d]'),  0xA8: ('TAY', 'imp'),
    0xA9: ('LDA', 'imm'), 0xAA: ('TAX', 'imp'), 0xAB: ('PLB', 'imp'),
    0xAC: ('LDY', 'm'),   0xAD: ('LDA', 'm'),   0xAE: ('LDX', 'm'),
    0xAF: ('LDA', 'l'),

    0xB0: ('BCS', 'rel8'), 0xB1: ('LDA', '(d),y'), 0xB2: ('LDA', '(d)'),
    0xB3: ('LDA', '(d,s),y'), 0xB4: ('LDY', 'd,x'), 0xB5: ('LDA', 'd,x'),
    0xB6: ('LDX', 'd,y'), 0xB7: ('LDA', '[d],y'), 0xB8: ('CLV', 'imp'),
    0xB9: ('LDA', 'm,y'), 0xBA: ('TSX', 'imp'), 0xBB: ('TYX', 'imp'),
    0xBC: ('LDY', 'm,x'), 0xBD: ('LDA', 'm,x'), 0xBE: ('LDX', 'm,y'),
    0xBF: ('LDA', 'l,x'),

    0xC0: ('CPY', 'imm'), 0xC1: ('CMP', '(d,x)'), 0xC2: ('REP', 'imm8'),
    0xC3: ('CMP', 'd,s'), 0xC4: ('CPY', 'd'),    0xC5: ('CMP', 'd'),
    0xC6: ('DEC', 'd'),   0xC7: ('CMP', '[d]'),  0xC8: ('INY', 'imp'),
    0xC9: ('CMP', 'imm'), 0xCA: ('DEX', 'imp'), 0xCB: ('WAI', 'imp'),
    0xCC: ('CPY', 'm'),   0xCD: ('CMP', 'm'),   0xCE: ('DEC', 'm'),
    0xCF: ('CMP', 'l'),

    0xD0: ('BNE', 'rel8'), 0xD1: ('CMP', '(d),y'), 0xD2: ('CMP', '(d)'),
    0xD3: ('CMP', '(d,s),y'), 0xD4: ('PEI', 'd'), 0xD5: ('CMP', 'd,x'),
    0xD6: ('DEC', 'd,x'), 0xD7: ('CMP', '[d],y'), 0xD8: ('CLD', 'imp'),
    0xD9: ('CMP', 'm,y'), 0xDA: ('PHX', 'imp'), 0xDB: ('STP', 'imp'),
    0xDC: ('JML', '[m]'), 0xDD: ('CMP', 'm,x'), 0xDE: ('DEC', 'm,x'),
    0xDF: ('CMP', 'l,x'),

    0xE0: ('CPX', 'imm'), 0xE1: ('SBC', '(d,x)'), 0xE2: ('SEP', 'imm8'),
    0xE3: ('SBC', 'd,s'), 0xE4: ('CPX', 'd'),    0xE5: ('SBC', 'd'),
    0xE6: ('INC', 'd'),   0xE7: ('SBC', '[d]'),  0xE8: ('INX', 'imp'),
    0xE9: ('SBC', 'imm'), 0xEA: ('NOP', 'imp'), 0xEB: ('XBA', 'imp'),
    0xEC: ('CPX', 'm'),   0xED: ('SBC', 'm'),   0xEE: ('INC', 'm'),
    0xEF: ('SBC', 'l'),

    0xF0: ('BEQ', 'rel8'), 0xF1: ('SBC', '(d),y'), 0xF2: ('SBC', '(d)'),
    0xF3: ('SBC', '(d,s),y'), 0xF4: ('PEA', 'm'), 0xF5: ('SBC', 'd,x'),
    0xF6: ('INC', 'd,x'), 0xF7: ('SBC', '[d],y'), 0xF8: ('SED', 'imp'),
    0xF9: ('SBC', 'm,y'), 0xFA: ('PLX', 'imp'), 0xFB: ('XCE', 'imp'),
    0xFC: ('JSR', '(m,x)'), 0xFD: ('SBC', 'm,x'), 0xFE: ('INC', 'm,x'),
    0xFF: ('SBC', 'l,x'),
}

# bits de P que activan M (bit 5 = 0x20) e I (bit 4 = 0x10)
BIT_M, BIT_X = 0x20, 0x10

# numero de bytes de operando segun modo
LEN: dict[str, int] = {
    'imp': 0, 'acc': 0, 'wdm': 1, 'sig': 1, 'imm8': 1,
    'd': 1, 'd,x': 1, 'd,y': 1, '(d,x)': 1, '(d)': 1, '(d),y': 1,
    '[d]': 1, '[d],y': 1, 'd,s': 1,
    # (d,s),Y es de 2 bytes TOTALES (opcode + 1 byte de offset sr):
    #   B3 12  = LDA ($12,S),Y   <- 1 byte de operando, no 2.
    '(d,s),y': 1, 'm': 2, 'm,x': 2, 'm,y': 2, 'rel16': 2, 'blk': 2,
    'l': 3, 'l,x': 3, '(m)': 3, '(m,x)': 3, '[m]': 3, 'rel8': 1,
    'imm': -1,      # depende de M
}


class Insn:
    __slots__ = ('addr', 'size', 'op', 'mnemo', 'mode', 'operand', 'text',
                 'flags_before', 'flags_after', 'm_before', 'x_before')

    def __init__(self, addr, size, op, mnemo, mode, operand, text,
                 p_before, p_after, m_before, x_before):
        self.addr, self.size, self.op = addr, size, op
        self.mnemo, self.mode, self.operand = mnemo, mode, operand
        self.text = text
        self.flags_before, self.flags_after = p_before, p_after
        self.m_before, self.x_before = m_before, x_before

    def __repr__(self):
        return f"<{self.addr:06X} {self.text}>"


def _fmt(mnemo: str, mode: str, opnd: bytes, addr: int,
         m: int, x: int) -> str:
    """Formatea el operando en mnemonico ASM."""
    def u8(b, i=0):
        return b[i]
    def u16(b, i=0):
        return b[i] | (b[i + 1] << 8)
    def s8(b, i=0):
        v = b[i]
        return v - 256 if v & 0x80 else v
    def s16(b, i=0):
        v = u16(b, i)
        return v - 65536 if v & 0x8000 else v

    # Los inmediatos de INDICE (LDY/LDX/CPY/CPX #) dependen del flag X,
    # no de M.  Los de acumulador (LDA/ADC/CMP/...) dependen de M.
    IMM_X = {'LDY', 'LDX', 'CPY', 'CPX'}

    if mode in ('imp', 'acc'):
        return mnemo
    if mode == 'wdm':
        return f"{mnemo} ${u8(opnd):02X}"
    if mode == 'sig':
        return f"{mnemo} ${u8(opnd):02X}"
    if mode == 'imm8':
        return f"{mnemo} #$%02X" % u8(opnd)
    if mode == 'imm':
        w16 = x if mnemo in IMM_X else m
        if w16:
            return f"{mnemo} #$%04X" % u16(opnd)
        return f"{mnemo} #$%02X" % u8(opnd)
    if mode == 'd':
        return f"{mnemo} $%02X" % u8(opnd)
    if mode == 'd,x':
        return f"{mnemo} $%02X,X" % u8(opnd)
    if mode == 'd,y':
        return f"{mnemo} $%02X,Y" % u8(opnd)
    if mode == '(d,x)':
        return f"{mnemo} ($%02X,X)" % u8(opnd)
    if mode == '(d)':
        return f"{mnemo} ($%02X)" % u8(opnd)
    if mode == '(d),y':
        return f"{mnemo} ($%02X),Y" % u8(opnd)
    if mode == '[d]':
        return f"{mnemo} [$%02X]" % u8(opnd)
    if mode == '[d],y':
        return f"{mnemo} [$%02X],Y" % u8(opnd)
    if mode == 'd,s':
        return f"{mnemo} $%02X,S" % u8(opnd)
    if mode == '(d,s),y':
        return f"{mnemo} ($%02X,S),Y" % u8(opnd)
    if mode == 'm':
        return f"{mnemo} $%04X" % u16(opnd)
    if mode == 'm,x':
        return f"{mnemo} $%04X,X" % u16(opnd)
    if mode == 'm,y':
        return f"{mnemo} $%04X,Y" % u16(opnd)
    if mode == 'rel8':
        t = addr + 2 + s8(opnd)
        return f"{mnemo} ${t:06X}"
    if mode == 'rel16':
        t = addr + 3 + s16(opnd)
        return f"{mnemo} ${t:06X}"
    if mode == 'l':
        return f"{mnemo} $%02X%04X" % (u8(opnd, 2), u16(opnd))
    if mode == 'l,x':
        return f"{mnemo} $%02X%04X,X" % (u8(opnd, 2), u16(opnd))
    if mode == '[m]':
        return f"{mnemo} [$%04X]" % u16(opnd)
    if mode == '(m)':
        return f"{mnemo} ($%04X)" % u16(opnd)
    if mode == '(m,x)':
        return f"{mnemo} ($%04X,X)" % u16(opnd)
    if mode == 'blk':
        return f"{mnemo} ${u8(opnd):02X}"
    return f"{mnemo} ?"


def disasm_one(data: bytes, off: int, snes_addr: int,
               m: int = 1, x: int = 1) -> Insn | None:
    """Desensambla una instruccion. Devuelve None si el opcode no existe."""
    if off >= len(data):
        return None
    op = data[off]
    ent = O.get(op)
    if ent is None:
        return None
    mnemo, mode = ent
    n = LEN[mode]
    if n == -1:
        # inmediato: LDY/LDX/CPY/CPX # siguen el flag X; el resto, M
        if mnemo in ('LDY', 'LDX', 'CPY', 'CPX'):
            n = 2 if x else 1
        else:
            n = 2 if m else 1
    size = 1 + n
    if off + size > len(data):
        return None
    opnd = data[off + 1:off + size]
    text = _fmt(mnemo, mode, opnd, snes_addr, m, x)

    # P bit5 (0x20) = M -> activo = 8 bits.  P bit4 (0x10) = X -> activo = 8 bits.
    # REP #mask  BORRA los bits seleccionados  -> pasa a 16 bits
    # SEP #mask  PONE  los bits seleccionados  -> pasa a 8 bits
    # Ojo: invertir esto desalinea todo el banco en la primera REP/SEP.
    p_before = (m << 5) | (x << 4)
    m_after, x_after = m, x
    if op == 0xC2:      # REP
        mask = opnd[0]
        if mask & BIT_M:
            m_after = 1
        if mask & BIT_X:
            x_after = 1
    elif op == 0xE2:    # SEP
        mask = opnd[0]
        if mask & BIT_M:
            m_after = 0
        if mask & BIT_X:
            x_after = 0
    p_after = (m_after << 5) | (x_after << 4)
    return Insn(snes_addr, size, op, mnemo, mode, opnd, text,
                p_before, p_after, m, x)


def disasm_range(data: bytes, to_offset, offset_to_addr, start: int,
                 count: int, m: int = 1, x: int = 1) -> list[Insn]:
    """Barrido lineal desde 'start' (offset de fichero) durante 'count' instrucciones."""
    out = []
    off = start
    for _ in range(count):
        a = offset_to_addr(off)
        ins = disasm_one(data, off, a, m, x)
        if ins is None:
            off += 1
            continue
        out.append(ins)
        if ins.op == 0xC2 or ins.op == 0xE2:
            m = 1 if (ins.flags_after >> 5) & 1 else 0
            x = 1 if (ins.flags_after >> 4) & 1 else 0
        off += ins.size
        if off >= len(data):
            break
    return out
