"""
cfg3.py - CFG sin falsos positivos + mapa de WRAM sobre inicios probados.

CORRECCION DEL BUG: en cfg2 metia todos los JSL del ROM como entradas,
incluidos los que apuntan a bancos de datos. Un relleno 0xFF decodifica como
"SBC $FFFFFF" (opcode 0xEF, existe) -> el CFG lo aceptaba como instruccion y
declaraba 65.536 inicios en bancos que solo contienen relleno.

Aqui:
 1. Se detectan ZONAS DE RELLENO (runs de un mismo byte, o de 0x00/0xFF).
 2. Se rechazan como inicios de instruccion los que caen dentro de relleno.
 3. El mapa de WRAM se construye SOLO sobre inicios que sobreviven el filtro.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, str(Path(__file__).parent))
from snes import SNESRom  # noqa: E402
from disasm import O, LEN, disasm_one, BIT_M, BIT_X  # noqa: E402

RET = {0x60, 0x6B, 0x40, 0xDB, 0xFC}
BRANCH = {0x10, 0x30, 0x50, 0x70, 0x80, 0x90, 0xB0, 0xD0, 0xF0}
BRL = {0x82}
MIN_RUN = 12          # un run de >=12 bytes iguales se considera relleno


class ROM:
    def __init__(self, path: str):
        self.r = SNESRom(path)
        self.d = self.r.data
        self.nbanks = self.r.nbanks
        self.filler = self._detectar_relleno()

    def _detectar_relleno(self) -> set[int]:
        """Offsets del fichero que son relleno."""
        d, n = self.d, len(self.d)
        marcas = bytearray(n)
        i = 0
        while i < n:
            v = d[i]
            j = i
            while j < n and d[j] == v:
                j += 1
            if (j - i) >= MIN_RUN:
                for k in range(i, j):
                    marcas[k] = 1
            i = j
        return {k for k in range(n) if marcas[k]}

    def off(self, log_addr: int) -> int:
        b = (log_addr >> 16) & 0x7F
        a = log_addr & 0xFFFF
        if a < 0x8000:
            a += 0x8000
        return b * 0x8000 + (a - 0x8000)

    def es_relleno(self, log_addr: int) -> bool:
        o = self.off(log_addr)
        return o in self.filler

    def valido(self, log_addr: int) -> bool:
        b = (log_addr >> 16) & 0x7F
        return 0 <= b < self.nbanks and log_addr >= 0x8000


class CFG:
    def __init__(self, rom: ROM):
        self.rom = rom
        self.d = rom.d
        self.states: dict[int, frozenset] = {}
        self.starts: set[int] = set()
        self.rechazados_filler = 0
        self.indirect: set[int] = set()
        self.insns: dict[int, object] = {}
        self.calls: dict[int, set[int]] = defaultdict(set)
        self.xrefs: dict[int, set[int]] = defaultdict(set)

    def add(self, addr: int, m: int = 1, x: int = 1):
        if not self.rom.valido(addr) or self.rom.es_relleno(addr):
            self.rechazados_filler += 1
            return
        s = frozenset({(m, x)})
        prev = self.states.get(addr)
        self.states[addr] = s if prev is None else prev | s

    def run(self, max_instr: int = 2_000_000):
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
                self.rechazados_filler += 1
                continue
            off = self.rom.off(addr)
            if off >= len(self.d):
                continue
            op = self.d[off]
            if op not in O:
                continue
            modo = O[op][1]
            largo = LEN[modo]
            if largo == -1 and len({(2 if m else 1) for (m, _) in ests}) > 1:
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
            elif o_ == 0x4C:
                sig.append(mk16(ins.operand[0], ins.operand[1]))
            elif o_ == 0x5C:
                sig.append((ins.operand[2] << 16)
                           | (ins.operand[0] | (ins.operand[1] << 8)))
            elif o_ in (0x6C, 0x7C, 0xDC):
                self.indirect.add(addr)
            elif o_ == 0x20:
                tgt = mk16(ins.operand[0], ins.operand[1])
                self.calls[addr].add(tgt)
                self.xrefs[tgt].add(addr)
                self.add(tgt, m0, x0)
                sig.append(fin)
            elif o_ == 0x22:
                tgt = ((ins.operand[2] << 16)
                       | (ins.operand[0] | (ins.operand[1] << 8)))
                self.calls[addr].add(tgt)
                self.xrefs[tgt].add(addr)
                self.add(tgt, m0, x0)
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
                        s2.add((0 if (mask & BIT_M) else m,
                                0 if (mask & BIT_X) else x))
                    else:
                        s2.add((1 if (mask & BIT_M) else m,
                                1 if (mask & BIT_X) else x))
                nuevos = frozenset(s2)
            for t in sig:
                if not self.rom.valido(t):
                    continue
                prev = self.states.get(t)
                self.states[t] = nuevos if prev is None else prev | nuevos
                if t not in self.starts:
                    pila.append(t)
        return hechas


def construir() -> tuple[ROM, CFG]:
    rom = ROM(r"M:\win\Smash Tennis (Europe).sfc")
    cfg = CFG(rom)
    cfg.add(rom.r.reset_vector(), 1, 1)
    for vec in (0xFFF5, 0xFFF7, 0xFFFB, 0xFFFD):
        a = rom.r.u24(vec)
        if 0x8000 < a < 0x1000000:
            cfg.add(a, 1, 1)
    d = rom.d
    for off in range(0, len(d) - 3):
        if d[off] == 0x22:
            tgt = (d[off + 3] << 16) | (d[off + 1] | (d[off + 2] << 8))
            if tgt >= 0x008000:
                cfg.add(tgt, 1, 1)
    return rom, cfg


if __name__ == '__main__':
    rom, cfg = construir()
    n = cfg.run()
    print("=" * 78)
    print("CFG CON FILTRO DE RELLENO")
    print("=" * 78)
    print(f"  bytes marcados como relleno : {len(rom.filler):,}"
          f"  ({len(rom.filler)/len(rom.d)*100:.1f}% del ROM)")
    print(f"  entradas rechazadas por relleno: {cfg.rechazados_filler:,}")
    print(f"  inicios de instruccion PROBADOS : {len(cfg.starts):,}")
    print(f"  saltos indirectos                : {len(cfg.indirect)}")
    print()
    b = defaultdict(int)
    for a in cfg.starts:
        b[a >> 16] += 1
    print("  por banco logico:")
    for k in sorted(b):
        print(f"    ${k:02X}: {b[k]:7,}")