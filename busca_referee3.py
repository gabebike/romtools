"""Busca llamadas al dispatcher de mensajes ($8089A0) y a la rutina $01:9775,
mas escrituras a $0106/$143C, para trazar la cadena IN/OUT."""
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
    "JSR $8089A0 (dispatcher)": bytes([0x20, 0xA0, 0x89]),
    "JSR $9775": bytes([0x20, 0x75, 0x97]),
    "JSR $9740": bytes([0x20, 0x40, 0x97]),
    "JMP $9775": bytes([0x4C, 0x75, 0x97]),
    "LDA #$0008 (msg 8 OUT D)": bytes([0xA9, 0x08, 0x00]),
    "LDA #$0009 (msg 9 OUT MIZU)": bytes([0xA9, 0x09, 0x00]),
    "LDA #$0019 (msg 25 LINE IN)": bytes([0xA9, 0x19, 0x00]),
    "LDA #$001A (msg 26 LINE OUT)": bytes([0xA9, 0x1A, 0x00]),
    "LDA #$0005/6 SINGLES/DOUBLES": bytes([0xA9, 0x05, 0x00]),
}

for nom, pat in patrones.items():
    hs = snes_hits(pat)
    print(f"{nom}: {len(hs)}")
    for a in hs[:30]:
        print(f"   ${a:06X}")

# JSL largo al dispatcher (22 A0 89 80)
hs = snes_hits(bytes([0x22, 0xA0, 0x89, 0x80]))
print(f"JSL $8089A0: {len(hs)}")
for a in hs[:30]:
    print(f"   ${a:06X}")
