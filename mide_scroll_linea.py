"""Recupera el scroll horizontal POR SCANLINE midiendolo contra la imagen real.

Se renderiza la tilemap completa y, para cada fila de la ventana, se busca el
desplazamiento s que mejor hace coincidir la fila del mapa con la fila real.
Si el juego usa HDMA por linea, s(y) sale una rampa suave: esa es la tabla.
"""
from pathlib import Path

import numpy as np
from PIL import Image

CPP = Path(r"K:\Documents\Mesen2\LuaScriptData\vram_diff")
SAL = Path(r"K:\Documents\Proyecto predeterminado\romtools\demo")
FR = 2750
MAPB = 0x6000      # byte
CHRB = 0x0000
ANCHO = 64


def rgb_arr(cg):
    r = (cg & 31).astype(np.int32); g = ((cg >> 5) & 31).astype(np.int32)
    b = ((cg >> 10) & 31).astype(np.int32)
    return np.stack([np.minimum(255, r * 8 + r // 4),
                     np.minimum(255, g * 8 + g // 4),
                     np.minimum(255, b * 8 + b // 4)], axis=1).astype(np.uint8)


def t4(vram, base, t):
    off = base + t * 32
    out = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        p0 = int(vram[off + y * 2]); p1 = int(vram[off + y * 2 + 1])
        p2 = int(vram[off + 16 + y * 2]); p3 = int(vram[off + 16 + y * 2 + 1])
        for x in range(8):
            b = 7 - x
            out[y, x] = (((p0 >> b) & 1) | (((p1 >> b) & 1) << 1)
                         | (((p2 >> b) & 1) << 2) | (((p3 >> b) & 1) << 3))
    return out


def mapa_completo(vram, cg):
    n = ANCHO * ANCHO
    lo = vram[MAPB:MAPB + n * 2:2].astype(np.int32)
    hi = vram[MAPB + 1:MAPB + n * 2:2].astype(np.int32)
    ent = lo | (hi << 8)
    tabs = {}
    img = np.zeros((ANCHO * 8, ANCHO * 8, 3), dtype=np.uint8)
    for k in range(n):
        e = int(ent[k]); t, pal = e & 0x3FF, (e >> 10) & 7
        if (t, pal) not in tabs:
            px = t4(vram, CHRB, t)
            if (e >> 14) & 1:
                px = px[:, ::-1]
            if (e >> 15) & 1:
                px = px[::-1, :]
            tabs[(t, pal)] = cg[pal * 16 + px]
        ty, tx = divmod(k, ANCHO)
        img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = tabs[(t, pal)]
    return img


def main():
    vram = np.frombuffer((CPP / f"vram_f{FR:05d}.bin").read_bytes(), dtype=np.uint8)
    cg = np.frombuffer((CPP / f"cgram_f{FR:05d}.bin").read_bytes(), dtype="<u2")
    cgr = rgb_arr(cg)
    img = mapa_completo(vram, cgr)
    real = np.asarray(Image.open(CPP / f"f{FR:05d}.png").convert("RGB"), dtype=np.int16)
    real = np.asarray(Image.fromarray(real.astype(np.uint8)).resize((256, 224), Image.NEAREST),
                      dtype=np.int16)

    W = ANCHO * 8
    VS = 128
    filas = []
    for y in range(224):
        mr = img[(VS + y) % W].astype(np.int16)          # 512 px
        rr = real[y]
        mejor, mejor_s = None, 0
        for s in range(W):
            cand = mr[(np.arange(256) + s) % W]
            d = np.abs(cand - rr).sum(axis=1)
            d = np.minimum(d, 120).sum()                 # robusto a sprites
            if mejor is None or d < mejor:
                mejor, mejor_s = d, s
        filas.append((y, mejor_s, int(mejor)))

    print("y  hscroll_s  costo")
    for y, s, d in filas[::8]:
        print(f"{y:3d} {s:6d} {d:7d}")

    s = np.array([f[1] for f in filas])
    d = np.array([f[2] for f in filas])
    print(f"\nhscroll: min {s.min()} max {s.max()}  caidas: {np.sum(np.diff(s) < -300)}")
    print("primeras 40:", s[:40].tolist())
    print("ultimas 40 :", s[-40:].tolist())
    print(f"costo mediano {np.median(d):.0f}  (bajo = coincide bien)")

    # reconstruir con el scroll medido y comparar
    out = np.zeros((224, 256, 3), dtype=np.uint8)
    for y in range(224):
        mr = img[(VS + y) % W]
        out[y] = mr[(np.arange(256) + s[y]) % W]
    Image.fromarray(out).save(SAL / f"bg1_scroll_medido_{FR}.png")
    dif = (np.abs(out.astype(np.int16) - real).sum(axis=2) > 24).sum()
    print(f"imagen reconstruida: {dif} px distintos ({100*dif/(256*224):.1f} %)")


if __name__ == "__main__":
    main()
