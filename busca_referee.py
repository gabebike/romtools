"""Busca en el ROM las instrucciones que leen la y de la pelota ($142F/$1430
y objeto $102F/$1030) para localizar la rutina del arbitro que decide IN/OUT."""
from pathlib import Path

data = Path(r"R:\win\Smash Tennis (Europe).sfc").read_bytes()


def lorom(addr):
    return (addr & 0x7F) * 0x8000 + (addr & 0x7FFF)


patrones = {
    "LDA $142F": bytes([0xAD, 0x2F, 0x14]),
    "LDA $1430": bytes([0xAD, 0x30, 0x14]),
    "CMP $142F": bytes([0xCD, 0x2F, 0x14]),
    "CMP $1430": bytes([0xCD, 0x30, 0x14]),
    "LDA $102F": bytes([0xAD, 0x2F, 0x10]),
    "LDA $1030": bytes([0xAD, 0x30, 0x10]),
    "CMP $102F": bytes([0xCD, 0x2F, 0x10]),
    "CMP $1030": bytes([0xCD, 0x30, 0x10]),
    "LDA long $7E142F": bytes([0xAF, 0x2F, 0x14, 0x7E]),
    "LDA long $7E1430": bytes([0xAF, 0x30, 0x14, 0x7E]),
    "LDA $142A(x)": bytes([0xBD, 0x2A, 0x14]),
    "LDA $142E": bytes([0xAD, 0x2E, 0x14]),
    "LDA $142B": bytes([0xAD, 0x2B, 0x14]),
    "LDA $142C": bytes([0xAD, 0x2C, 0x14]),
}

for nom, pat in patrones.items():
    hits = []
    ini = 0
    while True:
        i = data.find(pat, ini)
        if i < 0:
            break
        hits.append(i)
        ini = i + 1
    # convertir a direcciones SNES (solo bancos de codigo 00-3F/80-FF)
    snes = []
    for h in hits:
        bank = h // 0x8000
        if bank <= 0x3F or bank >= 0x80:
            addr = (bank << 16) | (0x8000 + (h & 0x7FFF))
            snes.append(addr)
    print(f"{nom}: {len(hits)} hits totales, {len(snes)} en bancos de codigo")
    for a in snes[:25]:
        print(f"   ${a:06X}")
