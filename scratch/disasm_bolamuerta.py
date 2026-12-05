import sys
sys.path.insert(0, ".")
from snes import SNESRom
from disasm import disasm_range

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

RANGOS = [
    (0x02CF20, 0x02CF60, "02:CF40 marcador"),
    (0x02CFE0, 0x02D030, "02:D007 marcador"),
    (0x02DEE0, 0x02DF30, "02:DF0B marcador"),
    (0x02C2D0, 0x02C330, "02:C2F3 reset"),
    (0x02E040, 0x02E080, "02:E063 reset display"),
    (0x019590, 0x019620, "01:95E3/95FA DEC 014E"),
    (0x0197A0, 0x0197F0, "01:97D1 0148=1"),
    (0x0198B0, 0x019960, "01:98D4/9938/9948"),
    (0x01B040, 0x01B070, "01:B05E 0148=0"),
]

for a, b, tit in RANGOS:
    print(f"\n=== ${a:06X}..${b:06X} {tit} ===")
    ini = a - 0x20 if a >= 0x20 else a
    for ins in disasm_range(d, r.to_offset, r.offset_to_addr,
                            r.to_offset(ini), (b - ini) * 2, m=1, x=1):
        if ins.addr >= b:
            break
        if ins.addr < a:
            continue
        o = r.to_offset(ins.addr)
        bb = d[o:o + ins.size]
        marca = " <<" if ins.addr in (0x02CF40, 0x02D007, 0x02DF0B,
                                      0x02C2F3, 0x02C2F6, 0x02C30B, 0x02C30E,
                                      0x02E063, 0x02E066, 0x0195E3, 0x0195FA,
                                      0x0197D1, 0x0198D4, 0x019938, 0x019948,
                                      0x01B05E) else ""
        print(f"  {ins.addr:06X}  {bb.hex(' '):14s}  {ins.text}{marca}")
