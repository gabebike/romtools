"""
find.py - Localizar la rutina que ESCRIBE los parametros de la pelota.

Sin CFG, sin emulador. El objetivo es preciso: quien escribe $1D94/$1D96/
$1D98/$1D9A (los 4 slots origen que lei en $02F72C).

Metodo: buscar los byteas de codigo que accedan a esas direcciones, en el
rango real de codigo (fuera de relleno), y comprobar que estén alineados
como inicio de instruccion valida siguiendo hacia atras.

Ventaja frente al CFG fallido: no necesito grafo de llamadas. Solo necesito
las INSTRUCCIONES que tocan esas 4 direcciones, y hay pocas.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import O, LEN, disasm_one, BIT_M, BIT_X  # noqa: E402

MIN_RUN = 12
SLOTS = {0x1D90, 0x1D92, 0x1D94, 0x1D96, 0x1D98, 0x1D9A, 0x1D9C, 0x1D9E}
WORK = {0x0110, 0x0112, 0x0114, 0x0116}

r = SNESRom(r"R:\win\Smash Tennis (Europe).sfc")
d = r.data

# ------------------------------------------------------- filtro de relleno
print("detectando relleno...", flush=True)
filler = bytearray(len(d))
i = 0
while i < len(d):
    v = d[i]
    j = i
    while j < len(d) and d[j] == v:
        j += 1
    if (j - i) >= MIN_RUN:
        for k in range(i, j):
            filler[k] = 1
    i = j
nfill = sum(filler)
print(f"  {nfill:,} bytes de relleno ({nfill/len(d)*100:.1f}%)")


def off(log: int) -> int:
    b = (log >> 16) & 0x7F
    a = log & 0xFFFF
    if a < 0x8000:
        a += 0x8000
    return b * 0x8000 + (a - 0x8000)


def es_relleno(off_: int) -> bool:
    return 0 <= off_ < len(filler) and filler[off_] == 1


# --------------------------------------------- barrido de los bancos 0-15
print("\nbarrendo bancos 00-0F...", flush=True)
acc = []          # (log, insn, target, clase)
for bnk in range(0x10):
    base = bnk * 0x8000
    fin = base + 0x8000
    o = base
    m, x = 1, 1
    while o < fin:
        if filler[o]:
            o += 1
            continue
        op = d[o]
        if op not in O:
            o += 1
            continue
        modo = O[op][1]
        if LEN[modo] == -1:
            n = 2 if m else 1
        else:
            n = LEN[modo]
        if o + 1 + n > fin:
            o += 1
            continue
        # objetivo?
        tgt, clase = None, None
        if modo in ('m', 'm.x', 'm.y') and n == 2:
            v = d[o + 1] | (d[o + 2] << 8)
            if v in SLOTS:
                tgt, clase = v, 'SLOT'
            elif v in WORK:
                tgt, clase = v, 'WORK'
        if tgt is not None:
            log = (bnk << 16) | (0x8000 + (o - base))
            ins = disasm_one(d, o, log, m, x)
            if ins is not None:
                acc.append((log, ins, tgt, clase, o))
        if op in (0xC2, 0xE2):
            mask = d[o + 1] if o + 1 < fin else 0
            if op == 0xC2:
                m = 0 if (mask & BIT_M) else m
                x = 0 if (mask & BIT_X) else x
            else:
                m = 1 if (mask & BIT_M) else m
                x = 1 if (mask & BIT_X) else x
        o += 1 + n

print(f"  {len(acc)} accesos a los slots de la pelota")
for clase in ('SLOT', 'WORK'):
    lst = [a for a in acc if a[3] == clase]
    print(f"    {clase}: {len(lst)}")

# ------------------------------------------------- agrupar por rutina
print()
print("=" * 78)
print("AGRUPACION POR RUTINA (buscando un RET previo en el mismo banco)")
print("=" * 78)
RET = {0x60, 0x6B, 0x40, 0xDB, 0xFC}

slots_acc = sorted([a for a in acc if a[3] == 'SLOT'], key=lambda a: a[4])


def limite_inferior(off_: int) -> int:
    """Inicio probable de la rutina: justo despues del RET anterior.

    OJO: buscar un byte de RET hacia atras NO garantiza un limite de
    instruccion, porque 0x60/0x6B/0x40/0xFC son opcodes validos que pueden
    aparecer como operando. Solo aceptamos el RET si, al desensamblar hacia
    atras desde ahi, la cadena de instrucciones es consistente y no cae en
    relleno.
    """
    banco = (off_ // 0x8000) * 0x8000
    lim = banco
    for k in range(off_ - 1, banco, -1):
        if filler[k] or d[k] not in RET:
            continue
        cand = k + 1
        if cand >= banco + 0x8000 or filler[cand]:
            continue
        # verificar alineacion: desensamblar desde cand debe llegar a off_
        o = cand
        m, x = 1, 1
        ok = False
        for _ in range(200):
            if o == off_:
                ok = True
                break
            if o >= off_ or filler[o] or o >= banco + 0x8000:
                break
            op = d[o]
            if op not in O:
                break
            modo = O[op][1]
            nn = LEN[modo]
            if nn == -1:
                nn = 2 if m else 1
            if op in (0xC2, 0xE2):
                mask = d[o + 1] if o + 1 < len(d) else 0
                if op == 0xC2:
                    m = 0 if (mask & BIT_M) else m
                    x = 0 if (mask & BIT_X) else x
                else:
                    m = 1 if (mask & BIT_M) else m
                    x = 1 if (mask & BIT_X) else x
            o += 1 + nn
        if ok:
            lim = cand
            break
    return lim


# limite_inferior devuelve un OFFSET DE FICHERO. El bucle de desensamblado
# trabaja tambien en offsets de fichero, asi que no hay que convertir.
grupos = {}
for log, ins, tgt, clase, o in slots_acc:
    ini = limite_inferior(o)
    grupos.setdefault(ini, []).append((log, ins, tgt, o))

for ini, lst in sorted(grupos.items(), key=lambda kv: -len(kv[1])):
    if len(lst) < 2:
        continue
    banco = ini // 0x8000
    print()
    print(f"  === rutina @ banco {banco:02X}, offset fichero ${ini:06X}"
          f" = direccion ${(banco<<16)|(0x8000+(ini-banco)):06X}"
          f" ({len(lst)} accesos a slots) ===")
    # desensamblar la rutina completa (todo en offsets de fichero)
    o = ini
    m, x = 1, 1
    n = 0
    vistos = set()
    fin_banco = banco + 0x8000
    while n < 120 and o < fin_banco:
        if filler[o]:
            break
        op = d[o]
        if op not in O:
            o += 1
            continue
        modo = O[op][1]
        nn = LEN[modo]
        if nn == -1:
            nn = 2 if m else 1
        log = (banco << 16) | (0x8000 + (o - banco))
        ins = disasm_one(d, o, log, m, x)
        if ins is None:
            o += 1
            continue
        raw = d[o:o + ins.size].hex(' ')
        mar = ''
        if modo in ('m', 'm.x', 'm.y') and nn == 2:
            v = d[o + 1] | (d[o + 2] << 8)
            if v in SLOTS:
                mar = f'   <<< SLOT ${v:04X}'
            elif v in WORK:
                mar = f'   <<< WORK ${v:04X}'
            elif 0x0100 <= v < 0x0130:
                mar = f'   << $01{v-0x100:02X}'
        elif modo == 'l' and nn == 3:
            v = (d[o + 3] << 16) | (d[o + 1] | (d[o + 2] << 8))
            if 0x008000 <= v:
                mar = f'   >>> ptr ${v:06X}'
        print(f"    {log:06X}  {raw:<9} {ins.text}{mar}")
        vistos.add(o)
        if op in RET:
            break
        if op in (0xC2, 0xE2):
            mask = d[o + 1]
            if op == 0xC2:
                m = 0 if (mask & BIT_M) else m
                x = 0 if (mask & BIT_X) else x
            else:
                m = 1 if (mask & BIT_M) else m
                x = 1 if (mask & BIT_X) else x
        o += ins.size
        n += 1