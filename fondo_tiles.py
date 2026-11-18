"""
fondo_tiles.py - EN QUE DIRECCION DE LA VRAM ESTAN LOS TILES DE LA GRADA.

Referencias de pista que hay en el emulador:

    orig400.png     pista azul (noche), SIN volcado de VRAM
    pantalla6_*     pista MORADA, con oam6_f1.bin, cgram6.bin y vram64k.bin

Para cada caja 8x8 de la parte alta de la pantalla (filas 0-46, que en
orig400 son fondo liso y aqui son la grada) se busca en toda la VRAM el
tile de 4bpp, la paleta de la CGRAM 0-127 y el volteo que reproducen esos
pixeles.  El 0 de un tile es transparente y solo acierta si debajo esta el
color de reserva de la CGRAM.

Sirve para dos cosas:

  1. saber donde viven los tiles de la grada en la VRAM
  2. comprobar si ese bloque aparece sin comprimir en el ROM, que es lo
     que permitiria sacar el fondo de las otras ocho pistas sin necesidad
     de un volcado del emulador para cada una

Uso:  python fondo_tiles.py [fila_max]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DATOS = Path(r'R:\Documents\Mesen2\LuaScriptData\Example')
FILA_MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 46
MINIMO = 58          # de 64 px


def color(cgram: bytes, i: int) -> tuple[int, int, int]:
    w = cgram[i * 2] | (cgram[i * 2 + 1] << 8)
    r, g, b = w & 31, (w >> 5) & 31, (w >> 10) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))


def objetos(oam: bytes):
    out = []
    for i in range(128):
        x, y, tile, attr = oam[i * 4:i * 4 + 4]
        alto = oam[512 + i // 4]
        x |= ((alto >> ((i % 4) * 2)) & 1) << 8
        grande = (alto >> ((i % 4) * 2 + 1)) & 1
        out.append(dict(x=x, y=y, tile=tile | ((attr & 1) << 8),
                        pal=(attr >> 1) & 7, grande=grande, yb=alto, attr=attr))
    return out


def mascara_sprites(oam: bytes, w: int, h: int) -> np.ndarray:
    m = np.zeros((h, w), dtype=bool)
    for o in objetos(oam):
        if not (o['tile'] or o['pal'] or (o['yb'] & 0xFC)):
            continue
        ancho = alto = 16 if o['grande'] else 8
        for fy in range(alto // 8):
            for fx in range(ancho // 8):
                x0, y0 = o['x'] + fx * 8, o['y'] + fy * 8
                if x0 >= w or y0 >= h:
                    continue
                m[y0:min(y0 + 8, h), x0:min(x0 + 8, w)] = True
    return m


def tiles_4bpp(vram: bytes) -> np.ndarray:
    b = np.frombuffer(vram, dtype=np.uint8)
    n = len(b) // 32
    d = b[:n * 32].reshape(n, 32)
    px = np.zeros((n, 8, 8), dtype=np.uint8)
    for fila in range(8):
        b0 = d[:, fila * 2].astype(np.uint16)
        b1 = d[:, fila * 2 + 1].astype(np.uint16)
        b2 = d[:, fila * 2 + 16].astype(np.uint16)
        b3 = d[:, fila * 2 + 17].astype(np.uint16)
        for c in range(8):
            bit = np.uint16(7 - c)
            px[:, fila, c] = ((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1) | \
                (((b2 >> bit) & 1) << 2) | (((b3 >> bit) & 1) << 3)
    return px


def main():
    pantalla = np.array(Image.open(DATOS / 'pantalla6_f1.png').convert('RGB'))
    cgram = (DATOS / 'cgram6.bin').read_bytes()
    vram = (DATOS / 'vram64k.bin').read_bytes()
    oam = (DATOS / 'oam6_f1.bin').read_bytes()
    h, w = pantalla.shape[:2]
    print(f'pantalla {w}x{h}  cgram {len(cgram)}  vram {len(vram)}')

    mus = mascara_sprites(oam, w, h)
    respaldo = color(cgram, 0)
    print(f'sprites en {int(mus.sum())} px; color de reserva {respaldo}; '
          f'fondo medido hasta la fila {FILA_MAX}')

    pals = np.array([[color(cgram, p * 16 + k) for k in range(16)]
                     for p in range(8)], dtype=np.uint8)     # (8,16,3)
    t = tiles_4bpp(vram)                                     # (n,8,8)
    n = len(t)
    # pintura de todos los tiles con cada paleta: (8, n, 8, 8, 3)
    pint = pals[:, t]
    libres_mask = (t == 0)                                   # (n, 8, 8)

    hallados = []
    total = 0
    mejores_global = []
    for by in range(0, (FILA_MAX + 8) // 8):
        for bx in range(w // 8):
            y0, x0 = by * 8, bx * 8
            if y0 + 8 > h or mus[y0:y0 + 8, x0:x0 + 8].any():
                continue
            ref = pantalla[y0:y0 + 8, x0:x0 + 8]
            total += 1
            ref_libro = np.all(ref == np.array(respaldo, dtype=np.uint8),
                               axis=-1)                      # (8,8)

            # voltear la referencia es lo mismo que voltear el tile
            refs = {
                'sin': (ref, ref_libro),
                'h': (ref[:, ::-1, :], ref_libro[:, ::-1]),
                'v': (ref[::-1, :, :], ref_libro[::-1, :]),
                'hv': (ref[::-1, ::-1, :], ref_libro[::-1, ::-1]),
            }

            mejor = (-1, None, None, None)
            for p in range(8):
                cols = pint[p]                               # (n,8,8,3)
                for nom, (r, rl) in refs.items():
                    eq = np.all(cols == r[None], axis=-1)    # (n,8,8)
                    ok = (eq | (libres_mask & rl[None])).sum(axis=(1, 2))
                    k = int(ok.argmax())
                    if int(ok[k]) > mejor[0]:
                        mejor = (int(ok[k]), k * 32, p, nom)
            mejores_global.append(mejor[0])
            if mejor[0] >= MINIMO:
                hallados.append((bx, by) + mejor)

    arr = np.array(mejores_global)
    print(f'\nmejor coincidencia media {arr.mean():.1f}/64  '
          f'mediana {int(np.median(arr))}/64')
    print(f'{len(hallados)}/{total} cajas casadas con >= {MINIMO}/64 '
          f'({100.0 * len(hallados) / max(total, 1):.1f} %)')
    for bx, by, ok, addr, p, nom in hallados[:40]:
        print(f'  caja ({bx:3d},{by:2d})  {ok}/64  tile 0x{addr:04X}  '
              f'paleta {p}  volteo {nom}')

    usados = sorted({a for _, _, _, a, _, _ in hallados})
    print(f'\ndirecciones distintas: {len(usados)}')
    if usados:
        bloques = []
        ini = ant = usados[0]
        for a in usados[1:]:
            if a - ant > 64:
                bloques.append((ini, ant + 32))
                ini = a
            ant = a
        bloques.append((ini, ant + 32))
        for i, f in bloques:
            print(f'  0x{i:04X} - 0x{f:04X}  ({f - i} bytes)')


if __name__ == '__main__':
    main()
