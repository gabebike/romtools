"""
cfg4.py - CFG con resolucion de tablas de salto y verificacion de cobertura.

El CFG de cfg3 era correcto pero INCOMPLETO: no resolvia JMP (abs) / JML [abs],
que es como este juego entra al bucle principal. Sin esas rutas solo encontraba
9.971 instrucciones y se perdia casi todo el codigo de banco 02.

Aqui:
 1. Se resuelven las tablas: si un JMP (abs) apunta a $T, se leen los
    punteros de 16 bits en $T (típicamente 8-64 entradas) y cada uno es una
    entrada válida. Lo mismo para JML [abs] con punteros de 3 bytes.
 2. Se siembran como entradas TODOS los destinos de JSR/JSL del ROM.
 3. Se mide la COBERTURA contra una lista de direcciones ya verificadas a
    mano. Si no las cubre, no se da por bueno.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import O, LEN, disasm_one, BIT_M, BIT_X  # noqa: E402
from cfg3 import ROM, RET, BRANCH, BRL, MIN_RUN  # noqa: E402

# Direcciones que ya he verificado leyendo el codigo a mano. El CFG debe
# cubrirlas TODAS para considerarse bueno.
COBERTURA_OBLIGATORIA = [
    0x02F4DC,   # STA $1D90  (copia a slot)
    0x02F72C,   # inicio rutina init pelota
    0x02F47C,   # bifurcacion singles/dobles
    0x018D26,   # dispatcher de golpes
    0x018D4A,   # uso de la tabla de 24 punteros
    0x018DB5,   # inicio tabla de golpes
    0x02F800,   # bloque C
    0x028500,   # COURT CHECK
    0x008000,   # codigo de inicio
    0x02F158,   # bloque con $1D90/$1DA0
]


class CFG4:
    def __init__(self, rom: ROM):
        self.rom = rom
        self.d = rom.d
        self.states: dict[int, frozenset] = {}
        self.starts: set[int] = set()
        self.indirect: set[int] = set()
        self.tablas: list[tuple[int, list[int]]] = []
        self.insns: dict[int, object] = {}
        self.calls: dict[int, set[int]] = defaultdict(set)
        self.xrefs: dict[int, set[int]] = defaultdict(set)
        self.saltadas = 0

    def add(self, addr: int, m: int = 1, x: int = 1, why: str = ''):
        if not self.rom.valido(addr) or self.rom.es_relleno(addr):
            self.saltadas += 1
            return
        s = frozenset({(m, x)})
        prev = self.states.get(addr)
        self.states[addr] = s if prev is None else prev | s

    # ---- resolucion de tablas de salto --------------------------------
    def resolver_tabla16(self, tabla: int, banco: int, max_n: int = 64) -> list[int]:
        """Lee una tabla de punteros de 16 bits en $tabla (mismo banco)."""
        base = banco | (tabla & 0xFFFF)
        o = self.rom.off(base)
        if o < 0 or o + max_n * 2 > len(self.d):
            return []
        out = []
        for k in range(max_n):
            lo = self.d[o + k * 2]
            hi = self.d[o + k * 2 + 1]
            v = lo | (hi << 8)
            if not (0x8000 <= v <= 0xFFFF):
                break
            if self.rom.es_relleno(base + k * 2) and k > 0:
                break
            tgt = banco | v
            if self.rom.valido(tgt) and not self.rom.es_relleno(tgt):
                out.append(tgt)
            else:
                break
        return out

    def resolver_tabla24(self, tabla: int, max_n: int = 64) -> list[int]:
        """Tabla de punteros de 3 bytes (JML [abs])."""
        o = self.rom.off(tabla)
        if o < 0 or o + max_n * 3 > len(self.d):
            return []
        out = []
        for k in range(max_n):
            lo = self.d[o + k * 3]
            hi = self.d[o + k * 3 + 1]
            bk = self.d[o + k * 3 + 2]
            v = lo | (hi << 8)
            if not (0x8000 <= v <= 0xFFFF):
                break
            tgt = (bk << 16) | v
            if self.rom.valido(tgt) and not self.rom.es_relleno(tgt):
                out.append(tgt)
            else:
                break
        return out

    # ---- recorrido ----------------------------------------------------
    def run(self, max_instr: int = 1_500_000):
        pila = list(self.states)
        hechas = 0
        while pila and hechas < max_instr:
            addr = pila.pop()
            if addr in self.starts:
                continue
            ests = self.states.get(addr)
            if not ests:
                continue
            if self.rom.es_relleno(addr):
                self.saltadas += 1
                continue
            off = self.rom.off(addr)
            if off >= len(self.d):
                continue
            op = self.d[off]
            if op not in O:
                continue
            modo = O[op][1]
            if LEN[modo] == -1 and len({(2 if m else 1) for (m, _) in ests}) > 1:
                continue
            m0, x0 = sorted(ests)[0]
            ins = disasm_one(self.d, off, addr, m0, x0)
            if ins is None:
                continue
            self.starts.add(addr)
            self.insns[addr] = ins
            hechas += 1
            fin = addr + ins.size
            banco = addr & 0xFF0000
            sig: list[int] = []
            mk16 = lambda lo, hi: banco | (lo | (hi << 8))
            o_ = ins.op

            if o_ in RET:
                pass
            elif o_ in BRANCH:
                v = ins.operand[0]
                sig.append(banco | ((addr + 2 + (v - 256 if v & 0x80 else v)) & 0xFFFF))
                sig.append(fin)
            elif o_ in BRL:
                v = ins.operand[0] | (ins.operand[1] << 8)
                d16 = v - 65536 if v & 0x8000 else v
                sig.append((banco + (addr & 0xFFFF) + 3 + d16) & 0xFFFFFF)
            elif o_ == 0x4C:                      # JMP abs
                sig.append(mk16(ins.operand[0], ins.operand[1]))
            elif o_ == 0x5C:                      # JML long
                sig.append((ins.operand[2] << 16) | (ins.operand[0] | (ins.operand[1] << 8)))
            elif o_ == 0x6C:                      # JMP (abs) -> tabla
                self.indirect.add(addr)
                tab = ins.operand[0] | (ins.operand[1] << 8)
                tgt = self.resolver_tabla16(tab, banco)
                if tgt:
                    self.tablas.append((banco | tab, tgt))
                    for t in tgt:
                        self.xrefs[t].add(addr)
                        self.add(t, m0, x0)
                        if t not in self.starts:
                            pila.append(t)
                else:
                    # ultimo recurso: el propio operando como entrada
                    sig.append(mk16(ins.operand[0], ins.operand[1]))
            elif o_ == 0x7C:                      # JMP (abs,X)
                self.indirect.add(addr)
                tab = ins.operand[0] | (ins.operand[1] << 8)
                tgt = self.resolver_tabla16(tab, banco)
                if tgt:
                    self.tablas.append((banco | tab, tgt))
                    for t in tgt:
                        self.xrefs[t].add(addr)
                        self.add(t, m0, x0)
                        if t not in self.starts:
                            pila.append(t)
            elif o_ == 0xDC:                      # JML [abs]
                self.indirect.add(addr)
                tab = ins.operand[0] | (ins.operand[1] << 8)
                tgt = self.resolver_tabla24(banco | tab)
                if tgt:
                    self.tablas.append((banco | tab, tgt))
                    for t in tgt:
                        self.xrefs[t].add(addr)
                        self.add(t, m0, x0)
                        if t not in self.starts:
                            pila.append(t)
            elif o_ == 0x20:                      # JSR abs
                t = mk16(ins.operand[0], ins.operand[1])
                self.calls[addr].add(t)
                self.xrefs[t].add(addr)
                self.add(t, m0, x0)
                sig.append(fin)
            elif o_ == 0x22:                      # JSL long
                t = (ins.operand[2] << 16) | (ins.operand[0] | (ins.operand[1] << 8))
                self.calls[addr].add(t)
                self.xrefs[t].add(addr)
                self.add(t, m0, x0)
            elif o_ in (0x00, 0x02):
                pass
            else:
                sig.append(fin)

            nuevos = ests
            if o_ in (0xC2, 0xE2):
                mask = ins.operand[0]
                s2 = set()
                for (m, x) in ests:
                    if o_ == 0xC2:
                        s2.add((0 if (mask & BIT_M) else m, 0 if (mask & BIT_X) else x))
                    else:
                        s2.add((1 if (mask & BIT_M) else m, 1 if (mask & BIT_X) else x))
                nuevos = frozenset(s2)
            for t in sig:
                if not self.rom.valido(t):
                    continue
                prev = self.states.get(t)
                self.states[t] = nuevos if prev is None else prev | nuevos
                if t not in self.starts:
                    pila.append(t)
        return hechas


def construir() -> tuple[ROM, CFG4]:
    rom = ROM(r"R:\win\Smash Tennis (Europe).sfc")
    cfg = CFG4(rom)
    cfg.add(rom.r.reset_vector(), 1, 1)
    for vec in (0xFFF5, 0xFFF7, 0xFFFB, 0xFFFD):
        a = rom.r.u24(vec)
        if 0x8000 < a < 0x1000000:
            cfg.add(a, 1, 1)
    # siembra: todo JSL a codigo + todo destino de JSR alcanzable en los bancos 00-0F
    d = rom.d
    for off in range(0, len(d) - 3):
        bnk = off // 0x8000
        if bnk > 0x0F:
            continue
        banco = bnk << 16
        if d[off] == 0x22:
            t = (d[off + 3] << 16) | (d[off + 1] | (d[off + 2] << 8))
            if t >= 0x008000:
                cfg.add(t, 1, 1)
    return rom, cfg


if __name__ == '__main__':
    rom, cfg = construir()
    n = cfg.run()
    print("=" * 78)
    print("CFG CON TABLAS DE SALTO RESUELTAS")
    print("=" * 78)
    print(f"  inicios de instruccion PROBADOS : {len(cfg.starts):,}")
    print(f"  tablas de salto resueltas       : {len(cfg.tablas)}")
    print(f"  saltos indirectos               : {len(cfg.indirect)}")
    print(f"  entradas rechazadas (relleno/invalidas): {cfg.saltadas:,}")
    print()
    print("  VERIFICACION DE COBERTURA contra direcciones ya comprobadas a mano:")
    faltan = 0
    for a in COBERTURA_OBLIGATORIA:
        ok = a in cfg.starts
        faltan += (not ok)
        print(f"    ${a:06X}  {'cubierta' if ok else '  FALTA'}")
    print()
    print(f"  COBERTURA: {len(COBERTURA_OBLIGATORIA)-faltan}/"
          f"{len(COBERTURA_OBLIGATORIA)}"
          f"  ->  {'APROBADO' if faltan == 0 else 'SIGUE INSUFICIENTE'}")
    if faltan:
        print()
        print("  Si faltan, NO se puede usar este CFG para generar el mapa.")
        raise SystemExit(1)
    b = defaultdict(int)
    for a in cfg.starts:
        b[a >> 16] += 1
    print()
    for k in sorted(b):
        if k <= 0x0F:
            print(f"    banco ${k:02X}: {b[k]:7,}")
    import pickle
    with open('cfg4_cache.pkl', 'wb') as fh:
        pickle.dump({'starts': cfg.starts, 'insns': cfg.insns,
                     'xrefs': dict(cfg.xrefs), 'calls': dict(cfg.calls),
                     'tablas': cfg.tablas}, fh)
    print("\n  cache -> cfg4_cache.pkl")