"""fuente_tiles.py - Busca la fuente de tiles (bitmap de letras) en la ROM.
El render de nombre usa tile = glifo + $0240, asi que la fuente es lineal
por codigo.  Barre TODOS los bancos con tres tamanos de tile (1bpp 8B,
2bpp 16B, 4bpp 32B) e imprime las rachas con mas aspecto de texto.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data
print("tamano ROM: %d bytes (%d bancos LoROM)" % (len(d), len(d) // 0x8000))


def dec1(b: bytes) -> list[str]:
    return ["".join("#" if (b[y] >> (7 - x)) & 1 else "." for x in range(8))
            for y in range(8)]


def dec2(b: bytes) -> list[str]:
    out = []
    for y in range(8):
        p0, p1 = b[y * 2], b[y * 2 + 1]
        out.append("".join(
            "#" if ((p0 >> (7 - x)) & 1) or ((p1 >> (7 - x)) & 1) else "."
            for x in range(8)))
    return out


def dec4(b: bytes) -> list[str]:
    out = []
    for y in range(8):
        v = 0
        for p in range(4):
            v |= b[y * 4 + p] << (p * 8)
        out.append("".join("#" if (v >> (7 - x + p * 8)) & 1 else "."
                           for x in range(8) for p in [0] if False) or "")
        fil = ""
        for x in range(8):
            bit = 0
            for p in range(4):
                bit |= ((b[y * 4 + p] >> (7 - x)) & 1) << p
            fil += "#" if bit else "."
        out[-1] = fil
    return out


MODOS = ((8, dec1, "1bpp"), (16, dec2, "2bpp"), (32, dec4, "4bpp"))
candidatos = []

for banco in range(len(d) // 0x8000):
    base = banco * 0x8000
    zona = d[base:base + 0x8000]
    for tsz, _, _ in MODOS:
        n = len(zona) // tsz
        ok = []
        for i in range(n):
            t = zona[i * tsz:(i + 1) * tsz]
            dd = sum(1 for x in t if x) / tsz
            ok.append(0.03 <= dd <= 0.50)
        i = 0
        while i < n:
            if ok[i]:
                j = i
                while j < n and ok[j]:
                    j += 1
                if j - i >= 8:
                    candidatos.append((j - i, banco, tsz, i))
                i = j
            else:
                i += 1

candidatos.sort(reverse=True)
print("rachas candidatas (largo, banco, bytes/tile, tile inicial):")
for largo, banco, tsz, i in candidatos[:30]:
    print("  largo=%3d banco=$%02X tsz=%d tile=$%04X off=$%06X"
          % (largo, banco, tsz, i, banco * 0x8000 + i * tsz))

print()
for largo, banco, tsz, i in candidatos[:8]:
    fn = dict((m[0], m[1]) for m in MODOS)[tsz]
    base = banco * 0x8000 + i * tsz
    print("=" * 92)
    print("banco $%02X  tile inicial $%04X  tsz=%d  largo=%d  off=$%06X"
          % (banco, i, tsz, largo, base))
    print("=" * 92)
    mostrar = min(largo, 56)
    for k in range(0, mostrar, 8):
        grupo = [fn(d[base + (k + c) * tsz: base + (k + c + 1) * tsz])
                 for c in range(min(8, mostrar - k))]
        for y in range(8):
            print("   " + "  ".join(g[y] for g in grupo))
        print("   " + "  ".join("$%02X" % (i + k + c)
                                for c in range(len(grupo))))
        print()
