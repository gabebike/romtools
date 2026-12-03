"""golpes_variantes.py - Variaciones de los golpes: todos los slots de la
tabla de parametros, el despacho, quien escribe el indice, y si el ROM
variacion los golpes con el PRNG.

Preguntas (medir, no suponer):
 1. $01:8601..$01:86B0 son 176 bytes = 44 slots de 4 bytes.  La tabla
    documentada (HALLAZGOS 26.5) usa 24 direcciones CON HUECOS ($8619,
    $8629, $8665...).  Â¿Que hay en los slots no documentados?
 2. La tabla de salto $81:B061: cuantas entradas de verdad tiene y a que
    rutinas lleva.
 3. Quien escribe $10B8,Y (indice de golpe): como se calcula el indice
    (Â¿0..23 fijo, o hay variante por personaje?).
 4. Â¿Se toca el PRNG ($00:8B0B) en el impacto ($01:B400..)?  Si si, hay
    variacion aleatoria golpe a golpe.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom          # noqa: E402
from disasm import disasm_range   # noqa: E402

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data


def off(addr: int) -> int:
    return r.to_offset(addr)


def disasm(addr, n, titulo):
    print()
    print("=" * 84)
    print(titulo)
    print("=" * 84)
    ins = disasm_range(d, r.to_offset, r.offset_to_addr, off(addr), n)
    for i in ins:
        o = off(i.addr)
        print(f"  {i.addr:06X}  {d[o:o+i.size].hex(' '):<12}  {i.text}")


# --- IDs documentados en HALLAZGOS 26.5 -----------------------------------
DOC = {0: 0x018601, 1: 0x018605, 2: 0x018609, 3: 0x01860D, 4: 0x018611, 5: 0x018615,
       6: 0x018621, 7: 0x018625, 8: 0x018631, 9: 0x018635, 10: 0x018639, 11: 0x01863D,
       12: 0x018641, 13: 0x018645, 14: 0x018649, 15: 0x018655, 16: 0x018659,
       17: 0x01865D, 18: 0x018661, 19: 0x018679, 20: 0x018685, 21: 0x01868D,
       22: 0x0186A5, 23: 0x0186AD}
DOC_INV = {v: k for k, v in DOC.items()}
FAM = ['SENSYU', 'SENSYU', 'SENSYU', 'SENSYU',
       'KYOUTUU', 'KYOUTUU', 'KYOUTUU', 'KYOUTUU',
       'VOLLEY(L)', 'VOLLEY(L)', 'VOLLEY(L)', 'VOLLEY(L)',
       'L-VOLLEY', 'L-VOLLEY', 'L-VOLLEY', 'L-VOLLEY',
       'H-VOLLEY', 'H-VOLLEY', 'H-VOLLEY', 'H-VOLLEY',
       'SMASH', 'SMASH', 'SERVICE', 'SERVICE']

print("=" * 84)
print("1) SLOTS CRUDOS de $01:8601..$01:86B0 (44 slots x 4 bytes)")
print("=" * 84)
print(f"  {'slot':>4}  {'addr':<8} {'Spd':>4} {'Vz':>5} {'G1':>4} {'G2':>4}"
      f"  {'ID doc':<7} nota")
base = 0x018601
for k in range(44):
    a = base + 4 * k
    if a > 0x0186B0:
        break
    o = off(a)
    spd, vz, g1, g2 = d[o], d[o + 1], d[o + 2], d[o + 3]
    idoc = DOC_INV.get(a)
    nota = ''
    if idoc is not None:
        nota = FAM[idoc]
    elif (spd, vz, g1, g2) == (0, 0, 0, 0):
        nota = '(vacio)'
    elif spd == 0xFF:
        nota = '(relleno?)'
    else:
        nota = '*** NO DOCUMENTADO'
    print(f"  {k:>4}  ${a:06X} {spd:>4} {vz:>5} {g1:>4} {g2:>4}  "
          f"{('-' if idoc is None else str(idoc)):<7} {nota}")

# comprobacion: la direccion documentada de cada ID esta alineada con 4*k?
print()
print("  Â¿las direcciones documentadas son $8601+4*k?")
for i, a in sorted(DOC.items()):
    k = (a - base) // 4
    ok = (a - base) % 4 == 0
    print(f"    ID {i:2d} -> slot {k:2d}  {'OK' if ok else 'FUERA DE PASO'}")

disasm(0x01B030, 24,
       "2) CODIGO DEL DESPACHO $01:B030 (X = indice de golpe)")
# la tabla JMP ($B061,X): volcado crudo de palabras
print()
print("=" * 84)
print("3) TABLA DE SALTO $01:B061 (palabras LE), 32 entradas")
print("=" * 84)
t = off(0x01B061)
for i in range(32):
    v = d[t + 2 * i] | (d[t + 2 * i + 1] << 8)
    doc = ''
    if i < 24:
        doc = FAM[i]
    print(f"    [{i:2d}]  ${v:04X}   {doc}")

# --- quien escribe $10B8,Y -------------------------------------------------
print()
print("=" * 84)
print("4) ESCRITURAS a $10B8 (indice de golpe)")
print("=" * 84)
patrones = [(b'\x99\xb8\x10', 'STA $10B8,Y'),
            (b'\x8d\xb8\x10', 'STA $10B8'),
            (b'\x99\xb4\x10', 'STA $10B4,Y')]
for pat, nom in patrones:
    hits = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        hits.append(i)
        i += 1
    print(f"  {nom}: {len(hits)} hits")
    for h in hits[:8]:
        a = r.offset_to_addr(h)
        print(f"    ${a:06X} (bank {h // 0x8000:02X})")

# desensamblar alrededor de cada STA $10B8,Y en bancos de codigo
print()
print("  -- contexto de cada STA $10B8,Y --")
i = 0
while True:
    i = d.find(b'\x99\xb8\x10', i)
    if i < 0:
        break
    if i // 0x8000 in (0x00, 0x01, 0x02, 0x03, 0x06, 0x07):
        a = r.offset_to_addr(i)
        ins = disasm_range(d, r.to_offset, r.offset_to_addr, i - 24, 18)
        print()
        print(f"  --- ${a:06X} ---")
        for x in ins:
            o2 = off(x.addr)
            mark = '>>' if x.addr == a else '  '
            print(f"  {mark} {x.addr:06X}  {d[o2:o2+x.size].hex(' '):<12}"
                  f"  {x.text}")
    i += 1

# --- Â¿PRNG en el impacto? --------------------------------------------------
print()
print("=" * 84)
print("5) PRNG $00:8B0B cerca del impacto ($01:B000..$01:B700)")
print("=" * 84)
rango = range(off(0x01B000), off(0x01B700))
encontrados = []
for o in rango:
    if d[o] == 0x20 and d[o + 1] == 0x0B and d[o + 2] == 0x8B:
        encontrados.append(r.offset_to_addr(o))
    if d[o] == 0x22 and d[o + 1] == 0x0B and d[o + 2] == 0x8B:
        encontrados.append(r.offset_to_addr(o))
print(f"  JSR/JSL $8B0B en $01:B000..B700: "
      f"{[f'${a:06X}' for a in encontrados] or 'NINGUNO'}")

# barrido global: cuantas llamadas al PRNG hay en cada banco de codigo
from collections import Counter
c = Counter()
for o in range(0, len(d) - 2):
    if d[o] == 0x20 and d[o + 1] == 0x0B and d[o + 2] == 0x8B:
        c[o // 0x8000] += 1
print(f"  JSR $8B0B por banco: {dict(sorted(c.items()))}")
