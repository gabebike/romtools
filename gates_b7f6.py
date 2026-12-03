"""gates_b7f6.py - Escritores de los gates de $01B7F6 que match.gd podria
estar omitiendo: $1402 (CMP #$0008), $014E (BNE), $1470 (CMP $1470).

Tambien vuelca el contexto de cada escritor para saber cuando valen8/0.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
out = Path(r"C:\Users\gab3\AppData\Local\Temp\gates_b7f6.txt")

OBJ = {
    b"\x8d\x02\x14": "STA $1402",
    b"\x8d\x4e\x01": "STA $014E",
    b"\x8d\x70\x14": "STA $1470",
    b"\x8d\x2b\x14": "STA $142B",
    b"\x8d\x2f\x14": "STA $142F",
}

with out.open("w", encoding="utf-8") as f:
    for pat, nom in OBJ.items():
        f.write("\n=== %s (%s) ===\n" % (nom, pat.hex(" ")))
        i = 0
        hits = []
        while True:
            i = d.find(pat, i)
            if i < 0:
                break
            hits.append(i)
            i += 1
        f.write("  %d escrituras\n" % len(hits))
        for i in hits[:14]:
            addr = r.offset_to_addr(i)
            f.write("\n  --- en $%06X ---\n" % addr)
            # contexto: 6 instrucciones antes y 8 despues
            try:
                pre = r.to_offset(addr) - 24
                for ins in disasm_range(d, r.to_offset, r.offset_to_addr,
                                        pre, 22, m=1, x=1):
                    if addr - 10 <= ins.addr <= addr + 26:
                        o = r.to_offset(ins.addr)
                        bb = d[o:o + ins.size]
                        marca = ">>" if ins.addr == addr else "  "
                        f.write("   %s %06X  %-14s  %s\n"
                                % (marca, ins.addr, bb.hex(" "), ins.text))
            except Exception as e:      # noqa: BLE001
                f.write("   (contexto no disponible: %s)\n" % e)

print("OK ->", out)
