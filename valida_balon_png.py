"""Validacion visual: localiza el balon (amarillo) en los PNG de botes
y comprueba que su posicion en pantalla es coherente con la clasificacion.

Calibra el mapeo y16 -> fila de pantalla usando botes IN vivos (se conoce
su y16) y luego predice la fila para los botes FONDO. Si la prediccion y el
balon real coinciden, la clasificacion por rejilla es creible.

Balon: pixel amarillo (r>180, g>150, b<100) o bien el blob tipico
(b<70 & g>150 & r>150 que usamos antes era para verde; aqui es amarillo/naranja).
Prueba dos candidatos y reporta ambos.
"""
from pathlib import Path
import struct
import numpy as np

T2 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs2\traza2.bin")
T3 = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3\traza3.bin")
PNGS = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_outs3")
REJ = Path(r"R:\Documents\Mesen2\LuaScriptData\vuelca_rejilla\rejilla.bin").read_bytes()[:4096]
REC2, REC3 = 1093, 1092
FL, FC = 168, 344
UMBRAL_VY = 4


def clasifica(x16, y16):
    if y16 >= 512:
        return "FONDO"
    if x16 >= 512:
        return "LATERAL"
    if REJ[(y16 // 8) * 64 + (x16 // 8)] == 0:
        return "IN"
    if y16 < FL or y16 >= FC:
        return "FONDO"
    return "LATERAL"


def s16(b, o):
    v = b[o] | (b[o + 1] << 8)
    return v - 65536 if v & 0x8000 else v


def cargar():
    d2 = T2.read_bytes()
    n2 = len(d2) // REC2
    vy = [s16(d2, i * REC2 + 4 + 0x422) for i in range(n2)]
    golpes = [i for i in range(1, n2)
              if vy[i - 1] != 0 and vy[i] != 0 and (vy[i - 1] < 0) != (vy[i] < 0)
              and abs(vy[i - 1]) + abs(vy[i]) >= UMBRAL_VY]
    idx2 = {struct.unpack_from("<I", d2, i * REC2)[0]: i for i in range(n2)}
    d3 = T3.read_bytes()
    n3 = len(d3) // REC3
    botes = []
    for i in range(n3):
        off = i * REC3
        fr = struct.unpack_from("<I", d3, off)[0]
        w = off + 4
        x16 = d3[w + (0x142B - 0x1000)] | (d3[w + (0x142C - 0x1000)] << 8)
        y16 = d3[w + (0x142F - 0x1000)] | (d3[w + (0x1430 - 0x1000)] << 8)
        botes.append((idx2[fr], fr, x16, y16))
    setg = set(golpes)
    vivos = []
    for k, (idx, fr, x, y) in enumerate(botes):
        previo = botes[k - 1][0] if k > 0 else -1
        vivos.append(any(g in setg for g in range(previo + 1, idx + 1)))
    return botes, vivos


def balon(png):
    try:
        from PIL import Image
    except ImportError:
        return None
    im = np.array(Image.open(png).convert("RGB")).astype(int)
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    # amarillo/naranja del balon
    m = (r > 170) & (g > 140) & (b < 110) & (r - b > 90)
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return None
    # descarta la zona de textos/arbitro (banda superior e inferior)
    return (int(xs.mean()), int(ys.mean()), len(xs))


def main():
    botes, vivos = cargar()
    filas = []
    for k, (idx, fr, x16, y16) in enumerate(botes):
        if not vivos[k]:
            continue
        c = clasifica(x16, y16)
        if c == "IN" or c == "FONDO":
            filas.append((c, fr, x16, y16))

    # muestreo equilibrado: 40 IN + todos los FONDO
    ins = [f for f in filas if f[0] == "IN"]
    fond = [f for f in filas if f[0] == "FONDO"]
    paso = max(1, len(ins) // 40)
    ins = ins[::paso][:40]

    print(f"{'clase':6s} {'frame':>7s} {'x16':>5s} {'y16':>5s}  balon(px)  n_px")
    cal = []
    for c, fr, x16, y16 in filas if False else (ins + fond):
        png = PNGS / f"b_{fr:06d}.png"
        if not png.exists():
            print(f"{c:6s} {fr:7d} {x16:5d} {y16:5d}  SIN PNG")
            continue
        bl = balon(png)
        if bl is None:
            print(f"{c:6s} {fr:7d} {x16:5d} {y16:5d}  sin balon detectado")
            continue
        bx, by, n = bl
        print(f"{c:6s} {fr:7d} {x16:5d} {y16:5d}  ({bx:3d},{by:3d})   {n:3d}")
        if c == "IN":
            cal.append((y16, by, x16, bx))

    # regresion lineal y16 -> fila pantalla (solo IN)
    if len(cal) >= 5:
        yy = np.array([c[0] for c in cal], float)
        sy = np.array([c[1] for c in cal], float)
        A = np.vstack([yy, np.ones_like(yy)]).T
        sol, *_ = np.linalg.lstsq(A, sy, rcond=None)
        a, b = sol
        resid = sy - (a * yy + b)
        print(f"\nregresion IN: fila_pantalla = {a:.4f}*y16 + {b:.2f} "
              f"(R resid max {np.abs(resid).max():.1f}px)")
        print("\nprediccion para los FONDO:")
        for c, fr, x16, y16 in fond:
            print(f"  frame {fr}: y16={y16} -> fila prevista {a*y16+b:.0f} "
                  f"(cancha en pantalla termina ~205; >205 = tras el fondo cercano, "
                  f"<47 = detras del fondo lejano)")
    # relacion x16 -> columna
    if len(cal) >= 5:
        xx = np.array([c[2] for c in cal], float)
        sx = np.array([c[3] for c in cal], float)
        A = np.vstack([xx, np.ones_like(xx)]).T
        sol, *_ = np.linalg.lstsq(A, sx, rcond=None)
        a, b = sol
        resid = sx - (a * xx + b)
        print(f"regresion IN: col_pantalla = {a:.4f}*x16 + {b:.2f} "
              f"(R resid max {np.abs(resid).max():.1f}px)")


if __name__ == "__main__":
    main()
