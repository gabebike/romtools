"""t1_test.py - Validacion del desensamblador contra bytes conocidos.

Conocemos de forma independiente el contenido de $028500 (lo leimos en crudo
en f7/f8): debe salir

    LDY #$0654 / JSR $8C31 / LDA $1D34 / LDY #$0632 / JSR $8C31 / LDA $1D35 ...

Si esto no cuadra, el motor no sirve.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import disasm_range  # noqa: E402

ROM = r"R:\win\Smash Tennis (Europe).sfc"
r = SNESRom(ROM)
d = r.data

EXPECT = ['LDY #$0654', 'JSR $8C31', 'LDA $1D34', 'LDY #$0632', 'JSR $8C31',
          'LDA $1D35', 'LDY #$0672', 'JSR $8C31', 'LDA $1D33']

# offset de fichero del banco 02, direccion $028500
base = 0x10000 + (0x8500 - 0x8000)

print("=" * 78)
print("TEST 1: $028500 - rutina COURT CHECK (16 bits, m=1 x=1)")
print("=" * 78)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, base, len(EXPECT))
ok = True
cur = base
for i, x in enumerate(ins):
    exp = EXPECT[i] if i < len(EXPECT) else '?'
    raw = d[cur:cur + x.size].hex(' ')
    cur += x.size
    good = x.text == exp
    ok &= good
    marca = 'ok' if good else '  <-- esperaba ' + exp
    print(f"  {x.addr:06X}  {raw:<9}  {x.text:<16} {marca}")

print()
print(f"  RESULTADO: {'COINCIDE' if ok else 'FALLO'}")

print()
print("=" * 78)
print("TEST 2: la misma rutina en 8 bits debe desalinearse (prueba de M/X)")
print("=" * 78)
ins8 = disasm_range(d, r.to_offset, r.offset_to_addr, base, 8, m=0, x=0)
for x in ins8:
    print(f"  {x.addr:06X}  {x.text}")
print("  (si 'LDY #$0654' aparece como 'LDY #$54' aqui, el motor SI usa M)")

print()
print("=" * 78)
print("TEST 3: longitud de operando inmediato sensible a M")
print("=" * 78)
# A2 00 00 00  -> LDX #$0000 con M=16 ; LDX #$00 (y 0x00 de relleno) con M=8
for mm in (1, 0):
    off = base
    sub = d[base:base + 0x60]
    # localizar la secuencia A2 00 00 dentro de la rutina
    j = sub.find(bytes([0xA2, 0x00, 0x00]))
    if j < 0:
        print("  (A2 00 00 no esta en esta rutina)")
        break
    a = base + j
    from disasm import disasm_one
    i1 = disasm_one(d, a, r.offset_to_addr(a), m=mm, x=mm)
    print(f"  M={mm}: {d[a:a+4].hex(' ')}  ->  {i1.text}  ({i1.size} bytes)")

print()
print("=" * 78)
print("TEST 4: barrido lineal de codigo de inicio $008000 (30 instrucciones)")
print("=" * 78)
ins = disasm_range(d, r.to_offset, r.offset_to_addr, 0x0000, 30, m=1, x=1)
for x in ins:
    print(f"  {x.addr:06X}  {x.text}")
