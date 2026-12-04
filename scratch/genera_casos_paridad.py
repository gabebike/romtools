"""Genera casos deterministas para comparar rom_t/rom_vx/rom_puntero en GD."""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RAIZ / "smash-tennis-py"))
from src.sim import shots  # noqa: E402

rng = random.Random(20261204)
lineas = []

# T: 500 casos, incluidos los bordes de Vz y gravedades pequenas
for _ in range(500):
    vz = rng.choice([0, 1, 2, 255, 256, 511, 512, 0x7FFF,
                     rng.randint(-2048, 2047)])
    g1 = rng.choice([1, 2, 3, 20, 43, 64, 255, rng.randint(1, 255)])
    g2 = rng.choice([1, 2, 3, 20, 43, 64, 255, rng.randint(1, 255)])
    z = rng.choice([0, 1, 255, 256, 2644, 13190, rng.randint(0, 65535)])
    lineas.append(f"T {vz} {g1} {g2} {z} {shots.rom_t(vz, g1, g2, z)}")

# Vx: 500 casos con y sin clamp/escala
for _ in range(500):
    dx = rng.choice([-32768, -300, -1, 0, 1, 300, 32767,
                     rng.randint(-32768, 32767)])
    t = rng.choice([1, 2, 19, 58, 255, 5000, rng.randint(1, 5000)])
    slot = rng.choice([-1, 0, 6, 0x10, 0x12, 0x27, 0x28, 0x2E])
    d2 = rng.choice([0, 0x800, 0xFF0, 0x1000, 0x1600, 0x2000])
    lineas.append(f"X {dx} {t} {slot} {d2} {shots.rom_vx(dx, t, slot, d2)}")

# Puntero: 500 casos con bloques y offsets reales
BASES = [0x806B + 0x37 * i for i in range(26)]
for _ in range(500):
    idx = rng.randint(0, 33)
    altura = rng.choice([0, 1, 0x0D, 0x0E, 0x0F, 0x30])
    py = rng.choice([0, 0xCB, 0xCC, 0x12B, 0x12C, 0x200, 0x3FF])
    bloque = rng.choice(BASES)
    offs = [rng.choice([0, 4, 8, 12]) for _ in range(5)]
    flag = rng.choice([0, 7, 8, 9, 10, 11, 12, 20])
    p = shots.rom_puntero(idx, altura, py, bloque, *offs, flag)
    lineas.append(f"P {idx} {altura} {py} {bloque} "
                  + " ".join(str(x) for x in offs) + f" {flag} {p}")

# Bloques de personaje: 100 personajes 0..19 y fuera de rango
for _ in range(100):
    char = rng.randint(-3, 24)
    lineas.append(f"B {char} {shots.rom_bloque_para_personaje(char)}")

# Registros: 300 direcciones reales del volcado
for _ in range(300):
    addr = rng.choice([0x8601 + 4 * k for k in range(44)]
                      + [0x806B + 0x37 * i + off for i in range(26)
                         for off in (0x17, 0x1B, 0x1F, 0x23)])
    reg = shots.rom_registro(addr)
    lineas.append(f"R {addr} " + " ".join(str(x) for x in reg))

salida = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\rom_casos.txt")
salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
print(f"{len(lineas)} casos -> {salida}")
