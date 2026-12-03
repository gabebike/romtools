"""Busca escrituras/lecturas de las variables vistas en $01:9775:
$0106, $143C, $14C6, $14C8, y compares contra ellas."""
from pathlib import Path

data = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()

patrones = {
    "STA $143C": bytes([0x8D, 0x3C, 0x14]),
    "STA $0106": bytes([0x8D, 0x06, 0x01]),
    "LDA $0106": bytes([0xAD, 0x06, 0x01]),
    "STA $14C6": bytes([0x8D, 0xC6, 0x14]),
    "STA $14C8": bytes([0x8D, 0xC8, 0x14]),
    "LDA $14C6": bytes([0xAD, 0xC6, 0x14]),
    "LDA $14C8": bytes([0xAD, 0xC8, 0x14]),
    "CMP $14C6": bytes([0xCD, 0xC6, 0x14]),
    "CMP $14C8": bytes([0xCD, 0xC8, 0x14]),
    "CMP $143C": bytes([0xCD, 0x3C, 0x14]),
    "LDA $143C": bytes([0xAD, 0x3C, 0x14]),
    "LDA $14C4": bytes([0xAD, 0xC4, 0x14]),
    "STA $14C4": bytes([0x8D, 0xC4, 0x14]),
    "CMP $142B": bytes([0xCD, 0x2B, 0x14]),
}

for nom, pat in patrones.items():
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
    print(f"{nom}: {len(hits)}")
    for a in hits[:30]:
        print(f"   ${a:06X}")
