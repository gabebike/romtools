"""Busca quien escribe la rejilla $7E9000 (STA $9000,x / STA $9000 / long $7E9000)."""
from pathlib import Path

data = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()


def snes_hits(pat, maxhits=40):
    hits = []
    ini = 0
    while True:
        i = data.find(pat, ini)
        if i < 0:
            break
        bank = i // 0x8000
        if bank <= 0x3F or bank >= 0x80:
            hits.append((bank << 16) | (0x8000 + (i & 0x7FFF)))
        ini = i + 1
        if len(hits) >= maxhits:
            break
    return hits


patrones = {
    "STA $9000,x": bytes([0x9D, 0x00, 0x90]),
    "STA $9000,y": bytes([0x99, 0x00, 0x90]),
    "STA $9000": bytes([0x8D, 0x00, 0x90]),
    "LDA $9000,x": bytes([0xBD, 0x00, 0x90]),
    "LDA long $7E9000,x": bytes([0xBF, 0x00, 0x90, 0x7E]),
    "STA long $7E9000,x": bytes([0x9F, 0x00, 0x90, 0x7E]),
    "REP/SEP around: LDA #$9000": bytes([0xA9, 0x00, 0x90]),
}

for nom, pat in patrones.items():
    hs = snes_hits(pat)
    print(f"{nom}: {len(hs)}")
    for a in hs[:30]:
        print(f"   ${a:06X}")
