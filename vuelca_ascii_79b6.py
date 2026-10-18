# vuelca_ascii_79b6.py - Vuelca los bytes ASCII crudos desde 0x79B6 para
# leer el vocabulario de llamadas del juego (SERVICE ZONE, IN, OUT...).
from pathlib import Path

rom = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc").read_bytes()

for base in (0x7980, 0x79B6):
    print(f"== ROM {base:05X} ==")
    chunk = rom[base:base + 320]
    filas = [chunk[i:i + 32] for i in range(0, len(chunk), 32)]
    for j, fr in enumerate(filas):
        txt = "".join(chr(b) if 32 <= b < 127 else "." for b in fr)
        print(f"  {base + j*32:05X}: {txt}")
    print()
