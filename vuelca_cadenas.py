# vuelca_cadenas.py - Vuelca la tabla de cadenas ASCII del ROM (0x79B6,
# 29 registros de punteros) para conocer el vocabulario de llamadas que el
# juego puede mostrar (NET, OUT, FAULT, ...). Los punteros son de LoROM
# $bank:addr; resolvemos a offset de fichero con la misma ley del proyecto:
# offset = (bank & 0x7F) * 0x8000 + (addr & 0x7FFF).
from pathlib import Path

rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()


def lorom(bank, addr):
    return (bank & 0x7F) * 0x8000 + (addr & 0x7FFF)


def lee_cadena(off):
    out = []
    while off < len(rom):
        b = rom[off]
        if b == 0:
            break
        out.append(chr(b) if 32 <= b < 127 else f"\\x{b:02x}")
        off += 1
        if len(out) > 40:
            break
    return "".join(out)


print("== tabla en 0x79B6 (29 registros de 3 B: banco, addr hi, addr lo) ==")
base = 0x79B6
for i in range(32):
    off = base + i * 3
    bank, hi, lo = rom[off], rom[off + 1], rom[off + 2]
    addr = (hi << 8) | lo
    if bank == 0 or addr == 0:
        print(f"  [{i:2d}] fin (bank={bank:02X} addr={addr:04X})")
        break
    fo = lorom(bank, addr)
    if not (0 <= fo < len(rom)):
        print(f"  [{i:2d}] ${bank:02X}:{addr:04X} -> fuera de ROM")
        continue
    s = lee_cadena(fo)
    print(f"  [{i:2d}] ${bank:02X}:{addr:04X} -> {fo:05X}: {s!r}")
