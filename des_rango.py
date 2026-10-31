"""des_rango.py - Desensambla un rango del ROM desde una direccion SNES.

Uso:  python des_rango.py 02F380 130

El barrido es LINEAL y arrastra los flags M/X (REP/SEP), que es lo unico
que hace falta para leer una rutina que empieza en un limite conocido.  Las
direcciones de destino de saltos se marcan con '>' para poder seguirlas.
"""
from __future__ import annotations

import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"K:\Documents\Proyecto predeterminado\romtools")

from disasm import disasm_range
from snes import SNESRom

ROM = r"M:\win\Smash Tennis (Europe).sfc"


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return
    ini = int(sys.argv[1], 16)
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    rom = SNESRom(ROM)
    off = rom.to_offset(ini)
    ins = disasm_range(rom.data, rom.to_offset,
                       lambda o: ini + (o - off), off, n, m=1, x=1)
    for i in ins:
        marca = ""
        t = i.text
        if i.mnemo in ("JSR", "JSL", "JMP", "BRA", "BEQ", "BNE", "BCC", "BCS",
                       "BMI", "BPL", "BVC", "BVS", "BRL"):
            marca = " >"
        print(f"{i.addr:06X}  {t}{marca}")


if __name__ == "__main__":
    main()
