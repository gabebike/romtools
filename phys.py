"""
phys.py - Volcado de las rutinas candidatas a la fisica de la pelota.

Los candidatos salen de ball.py: los bloques densos en $02F4xx-$02F8xx leen
$1D90-$1DA2 de forma consecutiva, que es la firma de un bloque de estado.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_range  # noqa: E402

r = SNESRom(r"M:\win\Smash Tennis (Europe).sfc")
d = r.data


def dump(addr: int, n: int, label: str, m: int = 1, x: int = 1):
    print()
    print("=" * 78)
    print(f"{label}   [{addr:06X} .. ]")
    print("=" * 78)
    off = r.to_offset(addr)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, off, n, m, x)
    for i in ins:
        o = r.to_offset(i.addr)
        raw = d[o:o + i.size].hex(' ')
        # marcar los accesos al bloque de estado
        tgt = ''
        if i.mode in ('d', 'm') and len(i.operand) == 2:
            v = i.operand[0] | (i.operand[1] << 8)
            if 0x1D00 <= v < 0x1E00:
                tgt = f'   << $1D{v - 0x1D00:02X}'
        print(f"  {i.addr:06X}  {raw:<9}  {i.text}{tgt}")


# Bloque 1: $02F4xx - lee $1D04..$1D92 en serie
dump(0x02F470, 60, "BLOQUE A  $02F470  (accede $1D04 $1D06 $1D08 $1D0A $1D0C $1D0E $1D90 $1D92)")

# Bloque 2: $02F7xx - lee $1D94..$1DA0 en serie -> parametros por superficie
dump(0x02F750, 60, "BLOQUE B  $02F750  (accede $1D94 $1D96 $1D98 $1D9A $1D9C $1D9E)")

# Bloque 3: $02F8xx - mezcla $1D9C $1D9E $1DA0
dump(0x02F800, 55, "BLOQUE C  $02F800  (accede $1D9C $1D9E $1DA0)")

# Bloque 4: $028500 - court check, el patron mas denso
dump(0x028500, 40, "BLOQUE D  $028500  COURT CHECK (26 accesos a $1D0D..$1D35)")
