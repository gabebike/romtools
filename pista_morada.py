"""
pista_morada.py - DE QUE PISTA MORADA ESTAMOS HABLANDO, Y SUS COLORES.

Hay cuatro capturas de la pista morada en la sesion Example
(pantalla6_f1/f4/f5/f8.png) con su OAM (oam6_f1..f8), su CGRAM (cgram6.bin) y
su VRAM (vram64k.bin).  De la pista AZUL tenemos orig400.png.

Lo que hace:
  1. Histograma de colores de la morada y de la azul, con los sprites
     MASCARADOS (oam6_*, desplazado -1,-1 porque el fondo panea +1,+1).
  2. Colores por banda de 16 filas, que es donde se ve que hay grada en la
     morada (filas 0-46) y fondo liso en la azul.
  3. Distancia de cada color medido a los NUEVE `backdrop` de
     smash-tennis-py/src/render/sprites.py (COLORES_DE), para identificar que
     tecla es.

Uso:  python pista_morada.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DATOS = Path(r"R:\Documents\Mesen2\LuaScriptData\Example")
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "smash-tennis-py"))
from src.render.sprites import COLORES_DE  # noqa: E402


def objetos(oam: bytes):
    out = []
    for i in range(128):
        x, y, tile, attr = oam[i * 4:i * 4 + 4]
        alto = oam[512 + i // 4]
        x |= ((alto >> ((i % 4) * 2)) & 1) << 8
        grande = (alto >> ((i % 4) * 2 + 1)) & 1
        out.append(dict(x=x, y=y, tile=tile | ((attr & 1) << 8),
                        pal=(attr >> 1) & 7, grande=grande, yb=alto))
    return out


def mascara(oam: bytes, w: int, h: int, dx: int = 0, dy: int = 0) -> np.ndarray:
    m = np.zeros((h, w), dtype=bool)
    for o in objetos(oam):
        if not (o["tile"] or o["pal"] or (o["yb"] & 0xFC)):
            continue
        ancho = alto = 16 if o["grande"] else 8
        for fy in range(alto // 8):
            for fx in range(ancho // 8):
                x0, y0 = o["x"] + fx * 8 + dx, o["y"] + fy * 8 + dy
                if x0 >= w or y0 >= h:
                    continue
                m[max(0, y0):min(y0 + 8, h), max(0, x0):min(x0 + 8, w)] = True
    return m


def libre(nom: str, dx: int = 0, dy: int = 0) -> np.ndarray:
    """(h, w, 3) de la captura `nom` con los sprites rellenados de NaN."""
    img = np.array(Image.open(DATOS / f"{nom}.png").convert("RGB"), dtype=float)
    h, w = img.shape[:2]
    oam = (DATOS / f"oam6_{nom[-2:]}.bin").read_bytes()
    m = mascara(oam, w, h, dx, dy)
    img[m] = np.nan
    return img


def histograma(img: np.ndarray, top: int = 14):
    flat = img.reshape(-1, 3)
    flat = flat[~np.isnan(flat).any(axis=1)]
    col, cnt = np.unique(flat.astype(np.uint8), axis=0, return_counts=True)
    order = np.argsort(-cnt)
    tot = len(flat)
    return [(tuple(int(v) for v in col[i]), int(cnt[i]), 100 * cnt[i] / tot)
            for i in order[:top]], tot


def banda(img: np.ndarray, y0: int, y1: int):
    sub = img[y0:y1]
    h, _ = sub.shape[:2]
    f = sub.reshape(-1, 3)
    f = f[~np.isnan(f).any(axis=1)]
    if not len(f):
        return None, 0
    col, cnt = np.unique(f.astype(np.uint8), axis=0, return_counts=True)
    i = int(np.argmax(cnt))
    return (tuple(int(v) for v in col[i]), 100 * cnt[i] / len(f)), len(f)


def dist(a, b) -> float:
    return float(np.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))


def main() -> None:
    print("=" * 74)
    print("PISTA MORADA: COLORES MEDIDOS Y CANDIDATURA ENTRE LAS NUEVE")
    print("=" * 74)
    print()

    # El fondo de la sesion morada panea +1,+1 (medido en fondo_mapa.py), luego
    # la mascara de sprites hay que correrla -1,-1 para tapar donde DE VERDAD
    # hay sprite sobre fondo.
    mor = libre("pantalla6_f1", -1, -1)
    azu = np.array(Image.open(AQUI / "orig400.png").convert("RGB"), dtype=float)
    print(f"  morada  pantalla6_f1  sprites enmascarados (-1,-1)")
    print(f"  azul    orig400")
    print()

    for nom, img in (("MORADA", mor), ("AZUL  ", azu)):
        hist, tot = histograma(img)
        print(f"  {nom}  ({tot} px sin sprite)")
        for c, n, p in hist[:10]:
            print(f"      {str(c):18} {n:7d}  {p:5.1f}%")
        print()

    print("  colores dominantes por banda de 16 filas  (MORADA)")
    print(f"  {'filas':>10}  {'color dominante':20} {'%':>6}  {'px':>7}")
    print("  " + "-" * 50)
    for y in range(0, 224, 16):
        c, n = banda(mor, y, y + 16)
        if c is None:
            print(f"  {y:>4}-{y + 15:<4}  sin px")
            continue
        col, frac = c
        print(f"  {y:>4}-{y + 15:<4}  {str(col):20} {frac:5.1f}%  {n:7d}")
    print()

    # ---- identificacion -------------------------------------------------
    # Medimos 'dentro' (filas 119-223, cesped cercano), 'lejos' (banda del
    # fondo) y 'linea' (los tonos claros largos).
    d_cerca, n1 = banda(mor, 119, 224)
    d_fondo, n2 = banda(mor, 0, 48)
    print(f"  medido en la morada:")
    print(f"    filas 119-223 dominante  {d_cerca}   ({n1} px)")
    print(f"    filas   0- 47 dominante  {d_fondo}   ({n2} px)")
    print()

    print("  distancia a los NINE backdrop de sprites.py (0 = identico)")
    print(f"  {'backdrop':10} {'dentro':>8} {'lejos':>8} {'out':>8} "
          f"{'linea':>8}   {'TOTAL':>8}")
    print("  " + "-" * 60)
    filas = []
    for k, v in COLORES_DE.items():
        a = dist(d_cerca[0], v["dentro"]) if d_cerca else float("nan")
        b = dist(d_fondo[0], v["lejos"]) if d_fondo else float("nan")
        c = dist(d_cerca[0], v["out"]) if d_cerca else float("nan")
        # la linea la miramos por separado, mas abajo
        t = a + b + c
        filas.append((t, k, a, b, c))
    filas.sort()
    for t, k, a, b, c in filas:
        print(f"  {k:10} {a:8.1f} {b:8.1f} {c:8.1f} {'-':>8}   {t:8.1f}")
    print()
    print("  (las 8 pistas que no son 'noche'/'dura' se pusieron SIN MEDIR,")
    print("   asi que una distancia grande ahi NO descarta la tecla: solo")
    print("   dice que ese color inventado no es el del ROM.)")


if __name__ == "__main__":
    main()
