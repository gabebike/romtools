"""hitbox.py - ¿CUANTO ALCANZA DE VERDAD LA RAQUETA DEL ORIGINAL?

Pregunta: `player.py` se invento el alcance (ALCANCE_RAQUETA = 1.05 m y
ALCANCE_LUNGE = 1.85 m).  El usuario pide hitboxes medidas, no supuestas.

QUE HAY PARA MEDIR
------------------
Dos secuencias de la MISMA pista noche, sin solaparse (medido por hash: 0
frames identicos entre las dos):

    t00001..t02400   (la de siempre, 2400 frames)
    q00001..q01800   (otro tramo, 1800 frames)

En cada frame se mide:
  - la pelota y su sombra  -> mundo con la camara del clon (z_de_y, escala_x,
    px_m_vertical), ya calibrada.
  - el centro del cuerpo de los dos jugadores, por el color: las PIERNAS (6
    filas de abajo de su caja), porque la caja entera incluye el brazo y la
    raqueta, que justo en el golpe apuntan a la pelota y desplazan el centro.
  - la x de la pista en pantalla (bordes laterales) y el paneo vertical
    (lineas de fondo), con las mismas funciones de fisica_original.py.

DONDE ESTA EL GOLPE
-------------------
El rebote NO invierte el sentido de z; al ser la pelota DEVUELTA si.  Cada
inversion de vz es, pues, un golpe (mas los que son la red o el fin del punto,
que se descartan por la z y por los saltos de 1 px).

Para cada golpe se mide la distancia en el PLANO DEL SUELO entre el centro
del cuerpo del jugador que recibe y la pelota:

    d = hypot(x_pelota - x_jugador, z_pelota - z_jugador)

que es exactamente la magnitud que comprueba `Player.puede_alcanzar()`.  Si la
distribucion de d en los golpes es estable, ahi esta la hitbox real.

SALIDA
------
  pantalla + salida/hitbox.csv   frame, sec, lado, jx, jz, px, pz, py, d

Uso:  python hitbox.py [t|q|todo]
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                "smash-tennis-py"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src.render.camera import Camera            # noqa: E402
import fisica_original as FO                    # noqa: E402

M7 = r"R:\Documents\Mesen2\LuaScriptData\m7probe"
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
SECS = {"t": 2400, "q": 1800}
DT = 1 / 60.0
FILA_RED = 105          # fila de la cinta en pantalla con paneo 0

# Colores de la escena de la pista noche (medidos, ver jugadores_origen.py).
# TODO lo que no es esto ni la pelota ni su sombra es un JUGADOR (o el HUD).
FONDO = [
    (57, 90, 132), (49, 82, 123), (66, 82, 99), (74, 90, 107),
    (181, 181, 198), (148, 148, 165),
    (74, 82, 49), (140, 148, 255),
    (165, 165, 165),
    (123, 123, 115), (148, 148, 140), (41, 74, 82),
    (189, 173, 0),
    (0, 0, 0),
]


# ----------------------------------------------------------------------
def componentes(m: np.ndarray, min_px: int = 60):
    from scipy import ndimage
    lab, n = ndimage.label(m, structure=np.ones((3, 3), int))
    out = []
    for k in range(1, n + 1):
        sel = lab == k
        nn = int(sel.sum())
        if nn < min_px:
            continue
        ys, xs = np.nonzero(sel)
        out.append((int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()),
                    nn, sel))
    out.sort(key=lambda t: -t[4])
    return out


def jugadores_frame(img: np.ndarray):
    """(caja_cerca, caja_lejos, cx_cerca, cx_lejos); cada uno puede ser None.

    Se clasifica por LA Z (fila de los pies respecto a la cinta), que es lo
    que distingue un lado del otro, y se descartan las figuras de los bordes
    (x pegada al borde) y el HUD (arriba del todo).
    """
    a = img.astype(np.int16)
    fondo = np.array(FONDO, dtype=np.int16)
    d = np.abs(a[:, :, None, :] - fondo[None, None, :, :]).sum(axis=3)
    otro = (d.min(axis=2) > 12)
    cerca = lejos = None
    cxc = cxl = None
    for (x0, y0, x1, y1, nn, sel) in componentes(otro, 60):
        if (x1 - x0) > 64 or (y1 - y0) > 64:
            continue
        if nn > 1200:
            continue
        if x0 <= 8 or x1 >= 252:      # figura del borde
            continue
        if y1 < 12:                   # HUD arriba
            continue
        filas = np.nonzero(sel.any(axis=1))[0]
        abajo = filas[filas >= y1 - 6]
        if len(abajo) == 0:
            continue
        cx = float(np.nonzero(sel[abajo].any(axis=0))[0].mean())
        if y1 >= FILA_RED + 8:
            if cerca is None or y1 > cerca[3]:
                cerca, cxc = (x0, y0, x1, y1, nn), cx
        elif y1 <= FILA_RED - 2:
            if lejos is None or y1 > lejos[3]:
                lejos, cxl = (x0, y0, x1, y1, nn), cx
    return cerca, lejos, cxc, cxl


# ----------------------------------------------------------------------
def medir_fisica(sec: str) -> np.ndarray:
    """(n, 6): frame, pel_x, pel_y, sombra_y, cens (centro de pista), pan_y."""
    cach = os.path.join(SALIDA, f"hit_fisica_{sec}.csv")
    if os.path.exists(cach):
        return np.loadtxt(cach, delimiter=",", skiprows=1)
    files = sorted(f for f in os.listdir(M7)
                   if f.endswith(".png") and f.startswith(sec)
                   and f[len(sec):-4].isdigit())
    print(f"  {sec}: {len(files)} frames midiendo fisica...")
    filas = []
    for i, fn in enumerate(files):
        img = np.asarray(Image.open(os.path.join(M7, fn)).convert("RGB"))
        pel, som = FO.objetos(img)
        cen = FO.bordes_laterales(img)
        pan = FO.fila_fondo(img)
        filas.append([
            i + 1,
            np.nan if pel is None else pel[0],
            np.nan if pel is None else pel[1],
            np.nan if som is None else som[1],
            np.nan if cen is None else cen,
            np.nan if pan is None else pan,
        ])
        if i % 600 == 0:
            print(f"     ...{i}/{len(files)}")
    arr = np.array(filas, dtype=float)
    os.makedirs(SALIDA, exist_ok=True)
    with open(cach, "w", encoding="utf-8") as fh:
        fh.write("frame,pel_x,pel_y,sombra_y,cens,pan_y\n")
        for r in arr:
            fh.write(",".join("nan" if np.isnan(v) else f"{v:.4f}" for v in r)
                     + "\n")
    return arr


def medir_jugadores(sec: str, cam: Camera, pan_x, pan_y, n: int):
    """(n, 6): x y z de los pies de cerca (0) y de lejos (1)."""
    cach = os.path.join(SALIDA, f"hit_jug_{sec}.npy")
    if os.path.exists(cach):
        return np.load(cach)
    files = sorted(f for f in os.listdir(M7)
                   if f.endswith(".png") and f.startswith(sec)
                   and f[len(sec):-4].isdigit())
    print(f"  {sec}: {len(files)} frames midiendo jugadores...")
    out = np.full((n, 6), np.nan)
    for i, fn in enumerate(files):
        img = np.asarray(Image.open(os.path.join(M7, fn)).convert("RGB"))
        cerca, lejos, cxc, cxl = jugadores_frame(img)
        px = pan_x[i] if np.isfinite(pan_x[i]) else 0.0
        py = pan_y[i] if np.isfinite(pan_y[i]) else 0.0
        for lado, caja, cx in ((0, cerca, cxc), (1, lejos, cxl)):
            if caja is None or cx is None:
                continue
            zf = cam.z_de_y(float(caja[3]) - py)      # pies en el suelo
            out[i, lado * 3] = (cx - px) / cam.escala_x(zf)
            out[i, lado * 3 + 1] = zf
            out[i, lado * 3 + 2] = float(caja[3]) - py
        if i % 600 == 0:
            print(f"     ...{i}/{len(files)}")
    np.save(cach, out)
    return out


def filtrar_jugadores(j: np.ndarray) -> np.ndarray:
    """Quita las cajas que saltan: un jugador corre a 5 m/s = 1,5 px/frame.

    Las detecciones malas (una caja que se come a la sombra, el arbitro, un
    merge con la pelota) se ven en que de un frame al siguiente el jugador
    aparece 2 m mas lejos.  Aqui se marcan como NaN y asi los golpes sin caja
    buena salen "sin datos" en vez de con una distancia inventada.
    """
    out = j.copy()
    for lado in (0, 1):
        px = j[:, lado * 3]
        pz = j[:, lado * 3 + 1]
        py = j[:, lado * 3 + 2]
        ult = None            # (frame, px, pz, py) del ultimo bueno
        for i in range(len(j)):
            if not (np.isfinite(pz[i]) and np.isfinite(px[i])):
                continue
            if ult is not None and i - ult[0] <= 5:
                if abs(py[i] - ult[3]) > 6 or abs(px[i] - ult[1]) > 6:
                    out[i, lado * 3: lado * 3 + 3] = np.nan
                    continue
            ult = (i, px[i], pz[i], py[i])
    return out


# ----------------------------------------------------------------------
def eventos_de_z(z_f: np.ndarray) -> list[int]:
    """Inversiones del sentido de z = golpes (o la red, o el fin del punto)."""
    n = len(z_f)
    crudos = []
    for i in range(3, n - 3):
        v0 = z_f[i - 1] - z_f[i - 3]
        v1 = z_f[i + 3] - z_f[i + 1]
        if not (np.isfinite(v0) and np.isfinite(v1)):
            continue
        # el ruido de la sombra es de 1 px = ~0.1 m: sin un minimo salen
        # cambios de signo falsos en la meseta del apice
        if abs(v0) < 0.30 or abs(v1) < 0.30:
            continue
        if np.sign(v0) != np.sign(v1):
            crudos.append(i)
    ev = []
    for i in crudos:
        if ev and i - ev[-1] < 8:
            continue
        ev.append(i)
    return ev


def analizar(sec: str, cam: Camera, verbose: bool = True):
    """Devuelve (n_eventos, n_medidas, array de filas)."""
    fis = medir_fisica(sec)
    n = len(fis)
    frame, pel_x, pel_y, som_y, cens, pan_y = (fis[:, i] for i in range(6))

    # ---- mundo de la pelota
    z_b = np.full(n, np.nan)
    ok_s = np.isfinite(som_y) & np.isfinite(pan_y)
    z_b[ok_s] = np.array([cam.z_de_y(float(v)) for v in som_y[ok_s] - pan_y[ok_s]])
    x_b = np.full(n, np.nan)
    y_b = np.full(n, np.nan)
    ok_x = ok_s & np.isfinite(pel_x) & np.isfinite(cens)
    if ok_x.any():
        zz = z_b[ok_x]
        x_b[ok_x] = (pel_x[ok_x] - cens[ok_x]) \
            / np.array([cam.escala_x(float(v)) for v in zz])
        y_b[ok_x] = (som_y[ok_x] - pel_y[ok_x]) \
            / np.array([cam.px_m_vertical(float(v)) for v in zz])

    # ---- huecos cortos rellenados: la sombra se pierde 1-12 frames y sin
    # rellenar no se ve el cambio de signo de vz
    z_f = z_b.copy()
    valid = np.isfinite(z_f)
    idx = np.nonzero(valid)[0]
    rell = 0
    if len(idx):
        for k in range(len(idx) - 1):
            a, b = idx[k], idx[k + 1]
            if 1 < b - a <= 12:
                rell += b - a - 1
                for i in range(a + 1, b):
                    t = (i - a) / (b - a)
                    z_f[i] = z_b[a] + t * (z_b[b] - z_b[a])

    # ---- jugadores (y sin cajas que salten)
    jug = filtrar_jugadores(medir_jugadores(sec, cam, cens, pan_y, n))
    jx = jug[:, [0, 3]]
    jz = jug[:, [1, 4]]

    ev = eventos_de_z(z_f)
    if verbose:
        print(f"  {sec}: pelota con mundo {int(ok_x.sum())}/{n}, "
              f"z rellenada {rell} frames, "
              f"cerca {int(np.isfinite(jz[:,0]).sum())} "
              f"lejos {int(np.isfinite(jz[:,1]).sum())}")
        print(f"  {sec}: {len(ev)} inversiones de vz")

    filas = []
    sin = 0
    descartes = {"red": 0, "fuera": 0, "salto": 0, "jugador": 0}
    for i in ev:
        lado = 0 if z_f[i] > 0 else 1
        # --- el frame del contacto es el EXTREMO de z: la pelota se acerca,
        # toca y vuelve, asi que el giro es un maximo (o un minimo) de z
        sgn = 1.0 if z_f[i] > 0 else -1.0
        rango = [k for k in range(max(0, i - 6), min(n, i + 7))
                 if np.isfinite(z_f[k])]
        if not rango:
            continue
        t = max(rango, key=lambda k: sgn * z_f[k])
        trazo = " ".join(
            f"{z_f[k]:+.1f}" if np.isfinite(z_f[k]) else "."
            for k in range(max(0, i - 5), min(n, i + 6)))
        v0 = z_f[t] - z_f[t - 3] if t - 3 >= 0 else np.nan
        v1 = z_f[t + 3] - z_f[t] if t + 3 < n else np.nan
        # --- descartes: no todo cambio de signo es un golpe
        if abs(z_f[t]) < 1.2:
            descartes["red"] += 1
            if verbose:
                print(f"    f{int(frame[t]):5d} [cerca de la red]  z: {trazo}")
            continue
        if abs(z_f[t]) > 12.4:
            # la pelota rebota detras de la linea de fondo: ahi la sombra ya
            # no es fiable y no hay golpe (es el fin del punto)
            descartes["fuera"] += 1
            if verbose:
                print(f"    f{int(frame[t]):5d} [fuera de linea]   z: {trazo}")
            continue
        salto = 0.0
        for k in range(max(1, t - 3), min(n, t + 4)):
            if np.isfinite(z_f[k]) and np.isfinite(z_f[k - 1]):
                salto = max(salto, abs(z_f[k] - z_f[k - 1]))
        if salto > 1.00:
            # > 60 m/s entre dos frames: es un hueco rellenado mal, no un giro
            descartes["salto"] += 1
            if verbose:
                print(f"    f{int(frame[t]):5d} [salto de dato {salto:.2f} m]"
                      f"  z: {trazo}")
            continue
        if not (np.isfinite(v0) and np.isfinite(v1)) or \
                not (np.sign(v0) != np.sign(v1)) or \
                abs(v0) < 0.20 or abs(v1) < 0.20:
            descartes["salto"] += 1
            if verbose:
                print(f"    f{int(frame[t]):5d} [giro dudoso v0={v0:.2f} "
                      f"v1={v1:.2f}]  z: {trazo}")
            continue
        mejor = None
        for k in range(max(0, t - 3), min(n, t + 4)):
            if not (np.isfinite(x_b[k]) and np.isfinite(z_b[k])):
                continue
            if not (np.isfinite(jx[k, lado]) and np.isfinite(jz[k, lado])):
                continue
            if abs(jz[k, lado]) > 15.0:     # caja de jugador imposible
                continue
            d = float(np.hypot(x_b[k] - jx[k, lado], z_b[k] - jz[k, lado]))
            if mejor is None or d < mejor[0]:
                mejor = (d, k)
        if mejor is None:
            sin += 1
            if verbose:
                print(f"    f{int(frame[t]):5d} sin datos (lado {lado})"
                      f"   z: {trazo}")
            continue
        d, k = mejor
        filas.append([frame[k], 0.0 if sec == "t" else 1.0, lado,
                      jx[k, lado], jz[k, lado],
                      x_b[k], z_b[k], y_b[k], d])
        if verbose:
            print(f"    f{int(frame[k]):5d} lado {lado}  "
                  f"pel(x {x_b[k]:+6.2f} z {z_b[k]:+6.2f} y {y_b[k]:5.2f})  "
                  f"jug(x {jx[k, lado]:+6.2f} z {jz[k, lado]:+6.2f})   "
                  f"d = {d:5.2f} m   z: {trazo}")
    if verbose:
        print(f"    descartes: {descartes}")
    return len(ev), sin, np.array(filas, dtype=float) if filas \
        else np.zeros((0, 9))


def main() -> None:
    que = sys.argv[1] if len(sys.argv) > 1 else "todo"
    secs = list(SECS) if que == "todo" else [que]
    cam = Camera(256, 224)
    todas = []
    for sec in secs:
        print(f"\n=== secuencia {sec} ===")
        _nev, _sin, arr = analizar(sec, cam)
        if len(arr):
            todas.append(arr)
    if not todas:
        print("\nsin golpes medibles")
        return
    a = np.vstack(todas)
    os.makedirs(SALIDA, exist_ok=True)
    with open(os.path.join(SALIDA, "hitbox.csv"), "w", encoding="utf-8") as fh:
        fh.write("frame,sec,lado,jx,jz,px,pz,py,d\n")
        for r in a:
            fh.write(",".join("nan" if np.isnan(v) else f"{v:.4f}" for v in r)
                     + "\n")
    d = a[:, 8]
    print(f"\nTOTAL: {len(d)} golpes medidos")
    print(f"  d (m): min {d.min():5.2f}  p10 {np.percentile(d,10):5.2f}  "
          f"mediana {np.median(d):5.2f}  p90 {np.percentile(d,90):5.2f}  "
          f"max {d.max():5.2f}")
    print("  la replica hoy: 1.05 + 0.34 = 1.39 m en reposo, "
          "1.85 + 0.34 = 2.19 m corriendo")


if __name__ == "__main__":
    main()
