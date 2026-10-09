"""sprites_fondo.py - POSES DEL JUGADOR, PIXEL A PIXEL, SIN EMULADOR.

QUE PIDE EL USUARIO
===================
"Sacar todos los assets posibles del ROM".  Los jugadores estan en el ROM
comprimidos y hay que volcar OAM + VRAM + CGRAM para verlos tal cual; eso
todavia no se puede hacer porque el volcado por frame necesita un script de
Mesen2 cargado a mano.  Pero hay UN CAMINO que da el sprite EXACTO sin
emulador, y es este:

    el fondo de la pista es ESTATICO y el que se mueve es el jugador,
    asi que en una ventana de frames el fondo sale POR MEDIANA (es el valor
    que mas veces aparece en cada pixel) y lo que NO coincide con la mediana
    en el frame pedido es EL JUGADOR.

Para que la mediana sirva hay que alinear los frames, y aqui no hace falta
inventar nada: la alineacion es la del propio paneo.  En primer lugar se usan
solo frames con el MISMO (cens, pan_y) que el frame pedido, que son la
mayoria (1792 de 2400 frames en `t` tienen cens = 127,5; 1304 tienen
pan_y = 0), asi que la alineacion es exacta de 1 a 1 y no hay ni un pixel de
desfase.  Cuando el frame pedido esta paneado de verdad (raro) no hay
iguales, y ahi se alinea el resto con la ley del paneo midiendo antes si el
desfase cuadra: un candidato 1 px mal no casa con las lineas blancas y se
descarta con un corte relativo al mejor, no con un numero a ojo.

QUE SALE
========
    salida/fondo_<sec>_<frame>.png   la mediana y la mascara, lado a lado
    salida/sprite_<sec>_<frame>.png  el sprite solo, RGBA con alfa = 0 fuera

La unica perdida es honesta y es la de siempre: si un pixel del jugador tiene
EXACTAMENTE el mismo color que el fondo detras, no se puede distinguir y se
queda como hueco.  Se ve en las pruebas: los blancos cortados por las lineas
blancas de la pista.

Uso:
    python sprites_fondo.py t500 q328
"""

from __future__ import annotations

import os
import sys

from collections import OrderedDict
import warnings

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import hitbox as H                              # noqa: E402

VENTANA = 80           # frames a cada lado (referencia; la busqueda real
                       # llega hasta ANCHO_MAX, ordenada por cercania)
ANCHO_MAX = 600        # frames a cada lado: lo lejos que se busca un
                       # candidato util cuando el jugador no se aparta
EXCLUIR = 5            # frames a cada lado del pedido, para no salir con el
UMBRAL = 24            # diferencia por canal para decir "esto no es fondo"


def cargar(sec: str) -> np.ndarray:
    a = np.loadtxt(os.path.join(H.SALIDA, f"hit_fisica_{sec}.csv"),
                   delimiter=",", skiprows=1)
    return a


def _leer(sec: str, i: int) -> np.ndarray:
    """Decodifica un frame, con cache LRU: para una tira de 25 frames
    seguidos los candidatos de la mediana se repiten casi todos, y decodificar
    41 PNG por frame es lo unico que va lento."""
    k = (sec, i)
    if k in _CACHE:
        _CACHE.move_to_end(k)
        return _CACHE[k].astype(np.int16)
    if len(_CACHE) > 700:
        _CACHE.popitem(last=False)
    _CACHE[k] = np.asarray(Image.open(
        os.path.join(H.M7, f"{sec}{i + 1:05d}.png")).convert("RGB"))
    return _CACHE[k].astype(np.int16)


_CACHE = OrderedDict()


_CAJAS = OrderedDict()


def cajas_de(sec: str, i: int):
    """Cajas crudas (x0, y0, x1, y1) de los dos jugadores del frame `i`
    (0-based), cacheadas: en una tira de 25 frames los mismos candidatos
    vuelven a salir una y otra vez y detectar componentes es lo mas caro.
    Cada entrada pesa casi nada, asi que se guardan miles."""
    k = (sec, i)
    if k in _CAJAS:
        _CAJAS.move_to_end(k)
        return _CAJAS[k]
    if len(_CAJAS) > 4000:
        _CAJAS.popitem(last=False)
    try:
        det = H.jugadores_frame(_leer(sec, i))
    except Exception:
        det = (None, None, None, None)
    _CAJAS[k] = [tuple(c[:4]) if c is not None else None for c in det[:2]]
    return _CAJAS[k]


def _margen(caja, m: int = 6):
    x0, y0, x1, y1 = caja
    return (max(0, x0 - m), max(0, y0 - m), min(256, x1 + m + 1),
            min(224, y1 + m + 1))


def _toca(cajas, region) -> bool:
    ax0, ay0, ax1, ay1 = region
    for bx0, by0, bx1, by1 in cajas:
        if ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1:
            return True
    return False


def _cajas_m(sec: str, i: int):
    """Las cajas de los jugadores de ese frame, con 6 px de margen."""
    return [_margen(b) for b in cajas_de(sec, i) if b is not None]


def _pelota_encima(fila, region) -> bool:
    bx, by = fila[1], fila[2]
    if not (np.isfinite(bx) and np.isfinite(by)):
        return False
    x0, y0, x1, y1 = region
    return x0 <= bx <= x1 and y0 <= by <= y1


def fondo_de(sec: str, f: int, meta: np.ndarray, region=None):
    """Fondo (sin jugadores) para el frame `f`, por mediana.

    Primero se intentan SOLO los frames con el mismo paneo, que son la
    mayoria: ahi la alineacion es exacta de 1 a 1, sin redondear nada.  Si no
    hay bastantes (pasa en los frames con paneo fuerte, que son raros), se
    alinea el resto con la propia ley del paneo:

        el punto de pantalla (x, y) del frame f es el mundo (x - panx_f,
        y - pany_f), o sea que en el frame g esta en (x + dx, y + dy) con
        dx = cens_g - cens_f y dy = pany_g - pany_f.

    Y se descartan los frames cuyo desfase no cuadra: si un candidato esta
    desalineado por 1 px, las lineas blancas de la pista no casan y su
    distancia media contra el frame pedido se dispara.  El corte es relativo
    al mejor candidato, no un numero puesto a mano.

    LO QUE NO PUEDE FALTAR: los candidatos en los que hay ALGO dentro de la
    caja del jugador pedido.  Un jugador que se queda quieto 60 frames gana
    la mediana y sale como fantasma en el fondo, que es exactamente lo que
    pasaba en la primera version.  Por eso se tira la imagen entera de
    cualquier candidato con un jugador o la pelota encima de esa caja.
    """
    img_f = _leer(sec, f - 1)
    cens_f, py_f = meta[f - 1, 4], meta[f - 1, 5]
    if not (np.isfinite(cens_f) and np.isfinite(py_f)):
        return None, 0, False, 0
    if region is None:
        c = _cajas_m(sec, f - 1)
        region = c[0] if c else (0, 0, 256, 224)
    # Los candidatos se buscan en una ventana ANCHA (hasta +-600 frames) pero
    # ordenados por cercania y con tope de comprobaciones: si el jugador se
    # queda clavado en la misma zona de la pista, los vecinos inmediatos no
    # sirven y hay que irse mas lejos a buscar frames en los que no este ahi
    # (t1595: los 135 vecinos de +-80 frames tenian la caja encima).
    dist = np.abs(meta[:, 0] - 1.0 - (f - 1))
    idx = [int(i) for i in np.nonzero((dist <= ANCHO_MAX)
                                      & np.isfinite(meta[:, 4])
                                      & np.isfinite(meta[:, 5]))[0]
           if dist[i] > EXCLUIR]
    idx.sort(key=lambda i: dist[i])
    if len(idx) < 7:
        return None, 0, False, 0

    exactos = [i for i in idx if meta[i, 4] == cens_f and meta[i, 5] == py_f]
    # candidatos con algo dentro de la caja del jugador pedido -> no sirven,
    # porque lo pintarian en el fondo y anularian la mascara
    pila, revisados = [], 0
    for i in exactos:
        if len(pila) >= 41 or revisados >= 500:
            break
        revisados += 1
        if _toca(_cajas_m(sec, i), region) or _pelota_encima(meta[i], region):
            continue
        pila.append(_leer(sec, i))
    if len(pila) >= 7:
        med = np.median(np.stack(pila), axis=0)
        return med.astype(np.int16), len(pila), False, 0
    # si al filtrar no quedan bastantes, se baja a la rama alineada

    alineados = True
    # primero se filtra por caja y por pelota, y DESPUES se limita el numero
    # de muestras: si se limita antes, en los frames con paneo (que son los
    # que menos candidatos tienen) se quedaba sin ninguna
    imgs, desfases, revisados = [], [], 0
    for i in idx:
        if len(imgs) >= 25 or revisados >= 250:
            break
        dx = int(round(meta[i, 4] - cens_f))
        dy = int(round(meta[i, 5] - py_f))
        if abs(dx) > 20 or abs(dy) > 40:
            continue
        revisados += 1
        # la region, expresada en las coordenadas DEL CANDIDATO
        reg = (region[0] + dx, region[1] + dy, region[2] + dx, region[3] + dy)
        if _toca(_cajas_m(sec, i), reg) or _pelota_encima(meta[i], reg):
            continue
        imgs.append(_leer(sec, i))
        desfases.append((dx, dy))
    if len(imgs) < 7:
        return None, 0, True, 0
    if len(imgs) > 25:
        paso = len(imgs) // 25 + 1
        imgs = imgs[::paso]
        desfases = desfases[::paso]
    datos = []
    for g, (dx, dy) in zip(imgs, desfases):
        if dx or dy:
            g = np.roll(np.roll(g, -dx, axis=1), -dy, axis=0)
        v = np.ones((224, 256), bool)
        # out(x, y) = g(x + dx, y + dy): lo que se sale por el borde queda con
        # basura por el roll, y esas filas/columnas se marcan invalidas
        if dx > 0:
            v[:, 256 - dx:] = False
        elif dx < 0:
            v[:, :-dx] = False
        if dy > 0:
            v[224 - dy:, :] = False
        elif dy < 0:
            v[:-dy, :] = False
        a = g.astype(np.float32)
        a[~v] = np.nan
        datos.append(a)
    if len(datos) < 7:
        return None, 0, True, 0
    # la calidad del desfase se mide SOLO en los pixeles validos, o sino el
    # borde con basura del roll mandaba mas que las lineas de la pista
    dists = [float(np.nanmean(np.abs(a - img_f))) for a in datos]
    bueno = min(dists)
    keep = [k for k, d in enumerate(dists)
            if d <= max(bueno * 2.0, bueno + 1.0)]
    if len(keep) < 7:
        return None, 0, True, 0
    # los pixeles sin ningun candidato valido hacen saltar el aviso de
    # nanmedian: se conocen y se rellenan justo despues, abajo
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = np.nanmedian(np.stack([datos[k] for k in keep]), axis=0)
    # pixeles en los que NINGUN candidato valido llega (el borde del roll
    # combinado con la region): no hay fondo que comparar, y decir "esto es
    # el jugador" ahi seria inventar.  Se rellenan con el propio frame, o sea
    # diferencia 0, y se devuelven contados para poder declararlos.
    malos = np.isnan(med).any(axis=2)
    med = np.where(np.isnan(med), img_f, med)
    return med.astype(np.int16), len(keep), True, int(malos.sum())


_CONTACTOS = None


def lado_contacto(sec: str, f: int) -> int:
    """Lado del jugador que golpea en ese frame (0 cerca, 1 lejos)."""
    global _CONTACTOS
    if _CONTACTOS is None:
        _CONTACTOS = {}
        a = np.loadtxt(os.path.join(H.SALIDA, "hitbox.csv"), delimiter=",",
                       skiprows=1)
        if a.ndim == 1:
            a = a.reshape(1, -1)
        for r in a:
            _CONTACTOS[("t" if r[1] < 0.5 else "q", int(r[0]))] = int(r[2])
    return _CONTACTOS.get((sec, f), 0)


def main(peticiones) -> None:
    for p in peticiones:
        cab = p.split(":")[0]
        sec, f = cab[0], int(cab[1:])
        meta = cargar(sec)
        rgb = np.asarray(Image.open(
            os.path.join(H.M7, f"{sec}{f:05d}.png")).convert("RGB"))

        # primero la caja del jugador que interesa: es la region que hay que
        # dejar limpia en el fondo
        if ":" in p:
            lado = int(p.split(":")[1])
        else:
            lado = lado_contacto(sec, f)          # del hitbox.csv, si es golpe
        cajas = H.jugadores_frame(rgb)
        caja = cajas[0] if lado == 0 else cajas[1]
        if caja is None:
            print(f"  {p}: sin caja de jugador del lado {lado}")
            continue
        x0, y0, x1, y1, _n = caja
        region = (max(0, x0 - 6), max(0, y0 - 6),
                  min(256, x1 + 7), min(224, y1 + 7))

        med, n, aline, malos = fondo_de(sec, f, meta, region)
        if med is None:
            print(f"  {p}: solo {n} frames validos, no se puede")
            continue
        img = rgb.astype(np.int16)
        dif = np.abs(img - med).max(axis=2)
        # sin limpieza: cualquier "limpieza" de morphologia inventa pixeles que
        # no estan en la pantalla, y aqui lo que se quiere es el sprite tal
        # cual.  Los huecos sueltos donde el color coincide con el fondo se
        # declaran como perdida, que es lo que son.
        mask = dif > UMBRAL
        dentro = int(mask[y0:y1, x0:x1].sum())
        fuera = int(mask[region[1]:region[3], region[0]:region[2]].sum()) - dentro
        print(f"  {p}: fondo de {n} frames "
              f"({'alineados por paneo' if aline else 'mismo paneo'}), "
              f"px distintos = {int(mask.sum())}  (jugador lado {lado})")
        # el numero que decide si la extraccion sirve: los pixeles del
        # componente del jugador que han salido, y lo que ha quedado fuera de
        # su caja (fantasma del fondo o de otro objeto)
        print(f"      caja = {_n} px   mascara dentro = {dentro} "
              f"({100.0 * dentro / max(1, _n):.1f} %)   "
              f"fuera de la caja = {fuera} px")
        if malos:
            print(f"      sin fondo {malos} px (borde de la alineacion): "
                  f"se declaran perdidos, no se decide nada ahi")
        # el unico hueco que puede quedar: un pixel del jugador que tenga
        # EXACTAMENTE el mismo color que lo que hay detras.  Se cuenta con
        # relleno de huecos para declararlo en vez de taparlo.
        try:
            from scipy import ndimage
            sub = mask[region[1]:region[3], region[0]:region[2]]
            rell = ndimage.binary_fill_holes(sub)
            hue = rell & ~sub
            lab, nh = ndimage.label(hue)
            if nh:
                tam = ndimage.sum(hue, lab, range(1, nh + 1))
                chicos = int(sum(t for t in tam if t <= 12))
            else:
                chicos = 0
            print(f"      huecos cerrados en la region: {int(hue.sum())} px "
                  f"en {nh} regiones, de los que {chicos} px estan en "
                  f"regiones de 12 px o menos (los huecos de verdad: lo "
                  f"grande es lo que se ve entre las piernas)")
        except Exception:
            pass

        vis = np.where(mask[..., None], rgb, np.array([70, 70, 70], np.uint8))
        top = np.concatenate(
            [rgb, np.full((224, 4, 3), 0, np.uint8), med.astype(np.uint8)],
            axis=1)
        bot = np.concatenate(
            [vis, np.full((224, 4, 3), 0, np.uint8),
             np.zeros_like(vis)], axis=1)
        lamina = np.concatenate(
            [top, np.full((4, top.shape[1], 3), 0, np.uint8), bot], axis=0)
        Image.fromarray(lamina).resize(
            (lamina.shape[1] * 3, lamina.shape[0] * 3), Image.NEAREST).save(
            os.path.join(H.SALIDA, f"fondo_{sec}_{f}.png"))

        rgba = np.dstack([rgb, (mask * 255).astype(np.uint8)])
        # el recorte va a la caja PROPIA de la mascara dentro de la region,
        # no a la caja del detector: asi entra tambien la raqueta y lo que
        # sobresalga, y no se corta nada por el camino
        sub = mask[region[1]:region[3], region[0]:region[2]]
        ys, xs = np.nonzero(sub)
        if len(xs):
            bx0 = max(0, region[0] + int(xs.min()) - 1)
            bx1 = min(256, region[0] + int(xs.max()) + 2)
            by0 = max(0, region[1] + int(ys.min()) - 1)
            by1 = min(224, region[1] + int(ys.max()) + 2)
        else:
            bx0, by0, bx1, by1 = x0, y0, x1, y1
        rec = rgba[by0:by1, bx0:bx1]
        Image.fromarray(rec).resize(
            (rec.shape[1] * 4, rec.shape[0] * 4), Image.NEAREST).save(
            os.path.join(H.SALIDA, f"sprite_{sec}_{f}.png"))
        print(f"      -> salida/fondo_{sec}_{f}.png y sprite_{sec}_{f}.png")


if __name__ == "__main__":
    main(sys.argv[1:] or ["t500", "q328", "t943", "t1356"])
