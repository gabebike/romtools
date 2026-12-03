# -*- coding: utf-8 -*-
"""analiza_traza_outs.py - Fase A: quien es el indice de llamada en WRAM.

Lee la traza de traza_outs.lua (traza.bin) y correlaciona los CAMBIOS de la
banda de texto de llamada (VRAM 0xD580, 192 B) con los bytes de las franjas
de WRAM:

    A = $0000..$01FF   B = $1000..$1440

Para cada byte candidato se busca un "pulso": un valor distinto al de reposo
sostenido durante la ventana del evento de banda, dentro de 0..26 (el rango de
la tabla de llamadas, HALLAZGOS seccion 2).  El indice de verdad hara pulso
en casi todos los eventos.

Uso:  python analiza_traza_outs.py [traza.bin]
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DIR = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs")
TRAMA = 4 + 512 + 1088  # frame + A + B

# direcciones absolutas de las franjas
A_BASE = 0x0000
B_BASE = 0x1000


def leer_traza(path: Path):
    data = path.read_bytes()
    frames = []
    bandas = []          # (idx_frame, bytes) cuando nb > 0
    i = 0
    k = 0
    while i + 2 <= len(data):
        f = struct.unpack_from("<I", data, i)[0]
        a = data[i + 4:i + 4 + 512]
        b = data[i + 4 + 512:i + TRAMA]
        nb = struct.unpack_from("<H", data, i + TRAMA)[0]
        i += TRAMA + 2
        banda = None
        if nb:
            banda = data[i:i + nb]
            i += nb
        frames.append((f, a, b))
        if banda is not None:
            bandas.append((k, banda))
        k += 1
    return frames, bandas


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DIR / "traza.bin"
    if not path.exists():
        print(f"NO EXISTE {path}")
        return 1
    frames, bandas = leer_traza(path)
    print(f"registros: {len(frames)}  frames {frames[0][0]}..{frames[-1][0]}")
    print(f"cambios de banda: {len(bandas)}")

    if not frames:
        return 1

    # ---- 1. eventos: registro (indice en traza) donde cambia la banda
    #
    # OJO: el texto de llamada ocupa las columnas 8..23 de las filas 22-23
    # (extrae_glifos_llam.py: "texto en cols 8..23 -> 0xD590/0xD5D0").
    # Las columnas 0-7 cambian cada ~5 frames (ruido: otro uso del mapa) y si
    # se incluian, TODOS los frames parecian eventos (medido: 2048 "cambios"
    # de 10000 frames).  Solo cuenta el texto.
    def txt_f22(b):
        return b[16:48]

    def txt_f23(b):
        return b[80:112]

    eventos_banda = []
    prev = None
    for k, banda in bandas:
        cur = (txt_f22(banda), txt_f23(banda))
        if prev is not None and cur != prev:
            eventos_banda.append(k)
        prev = cur
    # el primer registro tambien cuenta si trae texto
    if bandas:
        eventos_banda.insert(0, bandas[0][0])
    print(f"\neventos SOLO texto (cols 8..23 filas 22-23): {len(eventos_banda)}")
    eventos = eventos_banda
    VEN_A, VEN_B = 10, 90
    for k in eventos[:20]:
        banda = dict(bandas).get(k)
        if banda is None:
            continue
        f = frames[k][0]
        print(f"  reg {k:5d} frame {f:6d}  f22={txt_f22(banda).hex(' ')}")
        print(f"                     f23={txt_f23(banda).hex(' ')}")

    # ---- 2. para cada byte candidato, medir pulsos en los eventos
    def byte_en(reg, addr):
        f, a, b = reg
        if A_BASE <= addr < A_BASE + 512:
            return a[addr - A_BASE]
        if B_BASE <= addr < B_BASE + 1088:
            return b[addr - B_BASE]
        return None

    candidatos = []
    for addr in list(range(A_BASE, A_BASE + 512)) + list(range(B_BASE, B_BASE + 1088)):
        pulsos = 0
        detalles = []
        for k in eventos:
            if k - VEN_A < 0 or k + VEN_B >= len(frames):
                continue
            base = byte_en(frames[k - VEN_A], addr)
            fin = byte_en(frames[min(k + VEN_B, len(frames) - 1)], addr)
            # valor dentro de la ventana distinto de base y que vuelve a base
            vals = set()
            for j in range(k - VEN_A, k + VEN_B + 1):
                v = byte_en(frames[j], addr)
                if v != base:
                    vals.add(v)
            # pulso: hay valor nuevo, se sostiene (>= 5 frames) y vuelve
            if not vals:
                continue
            # mas de un valor nuevo a la vez = churn (no un indice)
            if len(vals) > 3:
                continue
            maxv = max(vals)
            if 0 <= maxv <= 26 and fin == base:
                # cuenta frames con valor nuevo
                nn = sum(1 for j in range(k - VEN_A, k + VEN_B + 1)
                         if byte_en(frames[j], addr) != base)
                if nn >= 5:
                    pulsos += 1
                    detalles.append((frames[k][0], sorted(vals)))
        if pulsos:
            candidatos.append((pulsos, addr, detalles))

    candidatos.sort(reverse=True)
    print(f"\ncandidatos con pulso (pulsos, addr, detalles): {len(candidatos)}")
    for pulsos, addr, det in candidatos[:15]:
        rango = ("$%04X" % addr)
        ej = ", ".join(f"f{f}:{v}" for f, v in det[:6])
        print(f"  {pulsos:3d}/{len(eventos)}  {rango}   {ej}")

    # ---- 3. histograma del byte ganador (los 3 primeros)
    print("\nhistograma de los mejores candidatos durante los eventos:")
    for pulsos, addr, _ in candidatos[:3]:
        hist = {}
        for k in eventos:
            if k + VEN_B >= len(frames):
                continue
            v = byte_en(frames[k + 5], addr)
            hist[v] = hist.get(v, 0) + 1
        top = sorted(hist.items(), key=lambda x: -x[1])[:8]
        print(f"  $%04X: %s" % (addr, top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
