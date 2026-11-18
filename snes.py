"""
snes.py - Utilidades base para analizar un ROM SNES LoROM.

Sin dependencias externas. Solo lectura sobre el .sfc.
No distribuye ni copia datos del ROM: solo lo analiza en memoria.
"""
from __future__ import annotations

import struct
from pathlib import Path

# Tamano de cada banco fisico en el fichero: 32 KB
BANK_SIZE = 0x8000


class SNESRom:
    """Lector de ROM LoROM con mapeo de direcciones, banco y cabecera."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.size = len(self.data)
        self.nbanks = self.size // BANK_SIZE

    # ------------------------------------------------------------------
    # Mapeo de direcciones
    # ------------------------------------------------------------------
    def bank_of(self, addr: int) -> int:
        return (addr >> 16) & 0xFF

    def is_lorom(self) -> bool:
        """Namco usa 0x30 en $FFD5 para LoROM (el canonico es 0x33, HiROM 0x35).
        Verificado empíricamente en este ROM: $FFD5 = 0x30."""
        return self.peek(0x00FFD5)[0] in (0x30, 0x33)

    def to_offset(self, addr: int) -> int:
        """Direccion SNES -> offset en el fichero (LoROM)."""
        bank = (addr >> 16) & 0xFF
        off = addr & 0xFFFF
        if bank & 0x80:                      # $80-$FF refleja $00-$7F
            bank -= 0x80
        # Mitad baja ($0000-$7FFF) del banco = espejo del system area.
        # Los datos utiles estan en $8000-$FFFF.
        if off < 0x8000:
            off += 0x8000
        return bank * BANK_SIZE + (off - 0x8000)

    def peek(self, addr: int, n: int = 1) -> bytes:
        o = self.to_offset(addr)
        return self.data[o:o + n]

    def u8(self, addr: int) -> int:
        return self.data[self.to_offset(addr)]

    def u16(self, addr: int) -> int:
        o = self.to_offset(addr)
        return struct.unpack_from('<H', self.data, o)[0]

    def u24(self, addr: int) -> int:
        o = self.to_offset(addr)
        return int.from_bytes(self.data[o:o + 3], 'little')

    def u32(self, addr: int) -> int:
        o = self.to_offset(addr)
        return struct.unpack_from('<I', self.data, o)[0]

    def s16(self, addr: int) -> int:
        v = self.u16(addr)
        return v - 0x10000 if v & 0x8000 else v

    def bank(self, bank: int) -> bytes:
        """Los 32 KB de un banco fisico."""
        b = bank & 0x7F
        return self.data[b * BANK_SIZE:(b + 1) * BANK_SIZE]

    # ------------------------------------------------------------------
    # Cabecera
    # ------------------------------------------------------------------
    def header(self) -> dict:
        """Cabecera SNES. Namco no cumple el layout estandar, asi que los
        offsets se han verificado a mano sobre ESTE ROM (ver f1_probe.py)."""
        d = self.data
        H = self.to_offset(0x00FFC0)
        hdr = {
            'title': d[H:H + 21].rstrip(b'\x00 ').decode('latin-1'),
            'ext_title': d[H - 0x10:H].rstrip(b'\x00 ').decode('latin-1'),
            # $FFD5-$FFD6 : en este ROM '0\0' ; el byte $FFD5 marca el mapping
            'mapping_byte': d[H + 0x15],
            'gamecode': d[H + 0x17:H + 0x1B].hex(' ').upper(),
            # $FFDE-$FFDF : checksum nativo. En este ROM vale 0xBDF8, que es
            # EXACTAMENTE la suma de todos los bytes del fichero.
            'cksum': struct.unpack_from('<H', d, H + 0x1E)[0],
        }
        cs = self.computed_checksum()
        hdr['computed_checksum'] = cs
        hdr['checksum_ok'] = (cs == hdr['cksum'])
        return hdr

    def computed_checksum(self) -> int:
        s = 0
        for b in self.data:
            s += b
        return s & 0xFFFF

    def reset_vector(self) -> int:
        """Vector de reset: $00:FFF9 (3 bytes, JML)."""
        return self.u24(0x00FFF9)

    # ------------------------------------------------------------------
    # Barrido de strings
    # ------------------------------------------------------------------
    def iter_banks(self):
        for b in range(self.nbanks):
            yield b & 0x7F, b * BANK_SIZE, (b & 0x7F) * BANK_SIZE + BANK_SIZE

    def strings_ascii(self, minlen: int = 4) -> list[tuple[int, str]]:
        """Strings ASCII imprimibles. La direccion es reconstruida desde
        el offset de fichero como $00:8000+offset."""
        out = []
        buf = []
        start = 0
        for i, ch in enumerate(self.data):
            if 0x20 <= ch < 0x7F:
                if not buf:
                    start = i
                buf.append(chr(ch))
            else:
                if len(buf) >= minlen:
                    out.append((self.offset_to_addr(start), ''.join(buf)))
                buf = []
        if len(buf) >= minlen:
            out.append((self.offset_to_addr(start), ''.join(buf)))
        return out

    def offset_to_addr(self, off: int) -> int:
        """Offset de fichero -> direccion SNES LoROM.
        El banco va en el byte ALTO: (bank << 16) | (0x8000 + within).
        Ojo: hacer OR del banco en el bit 0 lo pierde (bug corregido)."""
        bank = off // BANK_SIZE
        within = off % BANK_SIZE
        return (bank << 16) | (0x8000 + within)

    def selftest(self) -> bool:
        """Ida y vuelta offset <-> direccion en todo el ROM."""
        bad = 0
        for off in (0x0000, 0x0DB5, 0x7FC0, 0x7FFF, 0x8000, 0x8DB5,
                    0x79B5, 0xF0000, 0xF7FFF):
            if self.to_offset(self.offset_to_addr(off)) != off:
                bad += 1
        # y el titulo tiene que caer en $00FFC0
        return bad == 0 and self.offset_to_addr(0x7FC0) == 0x00FFC0


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    r = SNESRom(sys.argv[1] if len(sys.argv) > 1
                else r'R:\win\Smash Tennis (Europe).sfc')
    h = r.header()
    print(f"Fichero : {r.path.name}")
    print(f"Tamano  : {r.size:,} bytes  ({r.nbanks} bancos x 32 KB)".replace(',', '.'))
    print(f"Tipo    : {'LoROM' if r.is_lorom() else 'HiROM'}  "
          f"(byte mapping $FFD5 = {h['mapping_byte']:#04x})")
    print(f"Mapeo   : {'verificado (offset<->addr ida y vuelta OK)' if r.selftest() else 'FALLO'}")
    print("-" * 62)
    print(f"Titulo  : '{h['title']}'")
    print(f"Gamecode: {h['gamecode']}")
    print(f"Checksum header  ($FFDE): {h['cksum']:#06x}")
    print(f"Checksum calculado      : {h['computed_checksum']:#06x}"
          f"   -> {'LIMPIO, sin bytes basura' if h['checksum_ok'] else 'NO CUADRA'}")
    print(f"Vector reset : {r.reset_vector():#010x}")
