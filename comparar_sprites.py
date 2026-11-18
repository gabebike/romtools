"""
comparar_sprites.py - COTEJAR LO DECODIFICADO CON LA PANTALLA DE LA SNES.

La sonda sprites3.lua volco la OAM, la CGRAM y la VRAM en un frame, y
sprites_rom.py decodifica eso a una imagen de 256x224 con solo los sprites.
La captura emul_ventana.png es lo que la SNES pinto de verdad en ese mismo
momento.

Este script busca la posicion y el tamano exactos de la imagen del juego
dentro de la captura y mide cuantos pixeles coinciden. Si la decodificacion
es correcta, la coincidencia tiene que ser practicamente total en los pixeles
que son de sprite.

Busca entre escalas enteras (la ventana de Mesen escala a 2x casi siempre) y
desplazamientos, y se queda con el mejor.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / 'salida'
TMP = Path(r'C:\Users\gab3\AppData\Local\Temp\opencode')


def cargar_sprites():
    """La imagen de sprites ya pintada, a 256x224, como RGB + mascara."""
    # se vuelve a pintar aqui para no depender del PNG
    sys.path.insert(0, str(AQUI))
    import sprites_rom as SR
    oam, cgram, vram = SR.leer_datos()
    objs = SR.objetos(oam)
    SR.pintar(objs, cgram, vram, '16x16', 16)
    im = Image.open(SALIDA / 'sprites_16x16.png').resize(
        (256, 224), Image.NEAREST).convert('RGB')
    a = np.asarray(im).astype(int)
    # la mascara: los pixeles que son de sprite son los que no son negro puro
    # de fondo (el fondo de la imagen es transparente, al convertir a RGB
    # queda negro)
    m = a.sum(axis=2) > 0
    return a, m


def mejor_alineacion(cap: np.ndarray, spr: np.ndarray, mask: np.ndarray):
    """Busca escala entera y desplazamiento que maximice la coincidencia."""
    H, W = cap.shape[:2]
    mejor = None
    for esc in (1, 2, 3, 4):
        gh, gw = 224 * esc, 256 * esc
        if gh > H or gw > W:
            continue
        for oy in range(0, H - gh + 1):
            for ox in range(0, W - gw + 1):
                rec = cap[oy:oy + gh, ox:ox + gw]
                # submuestrear la captura al tamano del sprite
                sub = rec[::esc, ::esc][:224, :256]
                if sub.shape[:2] != (224, 256):
                    continue
                d = np.abs(sub[mask] - spr[mask]).sum(axis=1)
                media = float(d.mean())
                if mejor is None or media < mejor[0]:
                    mejor = (media, esc, ox, oy)
    return mejor


def main():
    a, m = cargar_sprites()
    print(f'sprites decodificados: {int(m.sum())} pixeles no vacios')
    # La pantalla la saco emu.takeScreenshot() en el MISMO frame que la OAM,
    # asi que no hay que buscar escala ni desplazamiento: es 256x224.
    ruta = DATOS_PANT = Path(
        r'R:\Documents\Mesen2\LuaScriptData\Example\pantalla.png')
    im = Image.open(ruta).convert('RGB')
    print(f'pantalla: {im.size[0]}x{im.size[1]}')
    cap = np.asarray(im).astype(int)
    if cap.shape[:2] != (224, 256):
        cap = np.asarray(im.resize((256, 224), Image.NEAREST)).astype(int)

    rec = cap
    mask = m
    iguales = int((np.abs(rec[mask] - a[mask]).sum(axis=1) == 0).sum())
    dentro = int(mask.sum())
    print(f'pixeles de sprite identicos: {iguales}/{dentro} '
          f'= {100 * iguales / dentro:.2f} %')

    # y ademas, en los pixeles de sprite, la diferencia media por canal
    d = np.abs(rec[mask] - a[mask])
    print(f'diferencia media por canal: {d.mean():.1f}')
    malos = mask & (np.abs(rec - a).sum(axis=2) > 0)
    print(f'pixeles de sprite que NO coinciden: {int(malos.sum())}')
    if malos.sum():
        ys, xs = np.nonzero(malos)
        print(f'  rango x {xs.min()}..{xs.max()}   y {ys.min()}..{ys.max()}')
        for k in range(0, min(20, len(ys))):
            x, y = int(xs[k]), int(ys[k])
            print(f'   ({x},{y})  pantalla={tuple(rec[y, x])}  '
                  f'decodificado={tuple(a[y, x])}')

    # guardar el cotejo de los dos jugadores, ampliado
    SALIDA.mkdir(exist_ok=True)
    for nom, (x0, y0, x1, y1) in {
            'jugador_cerca': (132, 170, 165, 218),
            'jugador_lejos': (44, 12, 66, 50),
            'arbitro': (0, 60, 20, 112),
    }.items():
        c = Image.fromarray(
            rec[y0:y1, x0:x1].astype(np.uint8)).resize(
                ((x1 - x0) * 8, (y1 - y0) * 8), Image.NEAREST)
        s = Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8)).resize(
            ((x1 - x0) * 8, (y1 - y0) * 8), Image.NEAREST)
        dos = Image.new('RGB', (c.width * 2 + 16, c.height), (255, 0, 255))
        dos.paste(c, (0, 0))
        dos.paste(s, (c.width + 16, 0))
        dos.save(SALIDA / f'cotejo_{nom}.png')
        print(f'  -> salida/cotejo_{nom}.png  (izq: SNES, der: decodificado)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
