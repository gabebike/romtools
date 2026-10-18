# -*- coding: utf-8 -*-
# exporta_fuente_hud.py - Extrae la fuente del HUD del ROM votando m7probe.
#
# METODO (medir, no suponer):
#   * Solo se miran las 3 ventanas medidas del overlay por ventanas_marcador.py
#     (t00135..287, t00666..818, t01127..1279).  Dentro de cada ventana el
#     texto es ESTATICO en pantalla y el fondo se mueve con el paneo, asi que
#     un voto por pixel (>=50% de los frames del grupo) deja solo el texto.
#   * Los frames se agrupan por firma CON CONTENIDO: segmentos + los propios
#     pixeles de los segmentos.  Hace falta porque si "3" y "4" miden lo mismo
#     los strings "30 / 0" y "40 / 0" tienen la misma firma de segmentos y el
#     voto los mezclaria.  Los frames con sprites encima cambian de firma y
#     quedan en grupos de 1 frame, que se ignoran.
#   * Seis strings son CONOCIDOS por medicion directa de los recortes:
#       t00150 -> "30 / 0"   t00750 -> "40 / 0"   t01220 -> "40 / 15"
#       q00001 -> "0 / 15"   q00530 -> "15 / 15"  q01019 -> "15 / 30"
#     Con ellos (primero) se etiquetan los glifos; el resto de grupos se
#     descifran con esos glifos y lo que no case se avisa y se recorta.
#   * Modelo medido (ver medir_avances): AMBOS valores se CENTRAN, el
#     izquierdo en la columna 25 y el derecho en la 73 (ancho = avances
#     de los digitos menos el ultimo + ancho de caja del ultimo, x0 =
#     centro - ancho//2).  El '/' esta en columna FIJA (44).  El modelo
#     viejo "el izquierdo empieza siempre en la col 12" solo acertaba
#     porque "30"/"40" (ancho 26) dan x0=12=25-13 por casualidad; los
#     natives q00001 ("0" -> x0=19) y q00530 ("15" -> x0=14) lo
#     desmienten y obligan al centrado.  Round-trip EXACTO obligatorio
#     sobre los SEIS strings observados; si algo no casa, se aborta
#     (no se inventa metrica).
#   * La subrayada (filas 23..27) se mide de los natives por la raya mas
#     larga de cada fila (las sombras de sprite son manchas cortas) y se
#     exige identica en los tres frames conocidos.
#   * Banda de llamadas (filas 172..197): se agrupa exigiendo ademas sombra
#     (41,0,0) junto al blanco, que es lo que distingue texto de camisetas.
#   * 63 frames de BUFFER (prefijo s, volcados por sonda_marcador.lua con
#     la direccion del score en WRAM $0130/$0132) amplian el vocabulario
#     a "DEUCE", "40 / Adv" y "Adv / 40" (letras D,E,U,C y el bloque
#     fusionado "Adv" = A,d,v pegados).  Un frame por ventana: sin voto,
#     asi que los glifos NUEVOS se toman por MAYORIA entre todos los
#     frames que los contienen (fase 2c) y las muestras unicas que
#     chocan con un glifo ya votado se ignoran (procedencia: votada
#     gana a unica).
#
# SALIDA: smash-tennis-godot/src/render/hud_fuente.gd (GENERADO, no editar)
#         recortes en Temp para revisar a ojo.
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image

M7 = Path(r"K:\Documents\Mesen2\LuaScriptData\m7probe")
GODOT = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot")
OUT = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")
SALIDA = GODOT / "src" / "render" / "hud_fuente.gd"

# Medido por ventanas_marcador.py (t: tres ventanas de 153 frames; q:
# q1..103 con fragmentos de sprite, q530..682 y q1019..1171 de 153).
# s: 63 frames de BUFFER (uno por ventana, PNG row k = buffer row k+7),
# etiquetados por la direccion del score en WRAM $0130/$0132 (difunde_score.py):
S_STRINGS = {
    4896: "0 / 15", 5295: "15 / 15", 5652: "30 / 15", 6114: "40 / 15",
    7324: "40 / 30", 10864: "15 / 0", 11896: "15 / 15", 13386: "15 / 30",
    13814: "30 / 30", 15112: "30 / 40", 20634: "0 / 15", 21242: "15 / 15",
    22906: "30 / 15", 23306: "40 / 15", 24450: "40 / 30", 28039: "0 / 15",
    31474: "0 / 30", 34372: "0 / 40", 36169: "15 / 40", 41928: "0 / 15",
    42346: "15 / 15", 42924: "15 / 30", 44122: "15 / 40", 47335: "0 / 15",
    47740: "0 / 30", 48306: "0 / 40", 51666: "15 / 0", 52490: "15 / 15",
    53208: "30 / 15", 54401: "30 / 30", 55566: "30 / 40", 55866: "DEUCE",
    56236: "40 / Adv", 56998: "DEUCE", 57918: "40 / Adv", 58302: "DEUCE",
    58672: "40 / Adv", 60491: "DEUCE", 61118: "40 / Adv", 61200: "40 / Adv",
    61722: "DEUCE", 62110: "40 / Adv", 66010: "0 / 15", 66728: "15 / 15",
    67609: "30 / 15", 68397: "30 / 30", 69014: "40 / 30", 69626: "DEUCE",
    70115: "Adv / 40", 73242: "15 / 0", 74376: "15 / 15", 75473: "15 / 30",
    75998: "15 / 40", 79051: "15 / 0", 79685: "15 / 15", 80692: "15 / 30",
    81656: "15 / 40", 85478: "15 / 0", 86176: "30 / 0", 86572: "30 / 15",
    87110: "30 / 30", 88074: "40 / 30", 91658: "0 / 15",
}
VENTANAS = [("t", 135, 287), ("t", 666, 818), ("t", 1127, 1279),
            ("q", 1, 103), ("q", 530, 682), ("q", 1019, 1171)]
VENTANAS += [("s", n, n) for n in sorted(S_STRINGS)]

# Strings conocidos por medicion directa de los recortes (NO supuestos).
CONOCIDOS = {("t", 150): "30 / 0", ("t", 750): "40 / 0", ("t", 1220): "40 / 15",
             ("q", 1): "0 / 15", ("q", 17): "0 / 15",
             ("q", 530): "15 / 15", ("q", 1019): "15 / 30"}
CONOCIDOS.update({("s", n): s for n, s in S_STRINGS.items()})

# Llamadas del arbitro: frame l* de la cosecha -> texto, rotulado
# leyendo cada recorte ampliado (se rellena con la cosecha larga).
# La fase 5b las mide como compuesto centrado en x=128; cualquier
# string sin rotular se queda con fallback a la fuente de Godot.
S_LLAMADAS = {1829: "FINAL SET", 1830: "FINAL SET",
              10160: "FINAL SET", 27610: "FINAL SET",
              40764: "FINAL SET", 46898: "FINAL SET",
              51446: "FINAL SET"}

# filas del texto del marcador (exclusive y1): 7..22 inclusive; la fila
# 22 es el borde inferior de la SOMBRA (offset +1,+1 de la tinta, que
# termina en la 21).  La subrayada empieza en la 23, sin solaparse.
FILA_Y0, FILA_Y1 = 7, 23
COLS_MAX = 170
BLANCO = (231, 231, 231)
SOMBRA = (41, 0, 0)
COLS_GD = {"negro": (0, 0, 0), "gris": (66, 66, 66), "violeta": (115, 115, 255)}

# --- Fase 5c: banda MEDIA de llamadas (filas 14..16 del mapa 0xD000) ---
# Medida del LAYER en VRAM (dumps FL13; su renderer 2bpp esta verificado
# pixel a pixel contra el framebuffer en revisa_fuente_big.py: IoU=1.000
# en NET f4848 y OUT f5600) y ademas verificada aqui contra los PNG de
# FL15 (buf_*.png).  Calibracion: fila del mapa R -> PNG 8R-1..8R+6, asi
# que la fila 14 = PNG 111: texto en 111..126 (filas 14-15) y subrayada
# en 127..131 (fila 16, mismos 5 colores que la banda inferior).
FL13 = Path(r"K:\Documents\Mesen2\LuaScriptData\fl13_cosecha")
FL15 = Path(r"K:\Documents\Mesen2\LuaScriptData\fl15_pantalla\png")
PAL_LLAM = Path(r"K:\Documents\Mesen2\LuaScriptData\fuerza_llam9\pal_llam.bin")
S_LLAM_MEDIA = {4848: "NET", 5600: "OUT", 7264: "OUT"}
FILA_MEDIA = 14      # fila del mapa 0xD000
N_FILAS_MEDIA = 24   # filas 14..16 (2 de texto + 1 con subrayada)
Y_MEDIA = 111        # PNG de la fila 0 de la banda (8*14-1)


def mascara(a):
    b = (a[:, :, 0] > 200) & (a[:, :, 1] > 200) & (a[:, :, 2] > 200)
    s = ((a[:, :, 0] >= 25) & (a[:, :, 0] <= 60)
         & (a[:, :, 1] <= 35) & (a[:, :, 2] <= 35))
    return b, s


def segmentos(cols, hueco_min=3):
    segs = []
    for c in cols:
        if segs and c - segs[-1][1] >= hueco_min:
            segs.append([c, c])
        elif segs:
            segs[-1][1] = c
        else:
            segs.append([c, c])
    return [tuple(s) for s in segs]


def cargar(pref, n):
    return np.asarray(Image.open(M7 / ("%s%05d.png" % (pref, n))).convert("RGB"))


def firma_de(b, s):
    """Firma con CONTENIDO: segmentos + pixeles dentro de los segmentos."""
    zonab = b[FILA_Y0:FILA_Y1, 0:COLS_MAX]
    zonas = s[FILA_Y0:FILA_Y1, 0:COLS_MAX]
    cols = np.where((zonab | zonas).any(axis=0))[0]
    if len(cols) == 0:
        return None
    segs = segmentos(list(cols))
    x0, x1 = int(cols.min()), int(cols.max())
    if not (4 <= len(segs) <= 5 and x0 <= 20 and x1 <= 90):
        return None
    contenido = bytearray()
    for a, bcol in segs:
        contenido += np.packbits((zonab | zonas)[:, a:bcol + 1]).tobytes()
    return (tuple(segs), bytes(contenido))


def grupos_marcador():
    grupos = {}
    descartes = 0
    for pref, a, b in VENTANAS:
        for n in range(a, b + 1):
            img = cargar(pref, n)
            bl, so = mascara(img)
            f = firma_de(bl, so)
            if f is None:
                descartes += 1
                continue
            # clave (pref, firma): el mismo string en dos probes NO se
            # fusiona (los frames de votar pertenecen a un solo native).
            grupos.setdefault((pref, f), [pref, []])[1].append(n)
    print("marcador: %d grupos, %d frames descartados (sprite/fuera de patron)"
          % (len(grupos), descartes))
    return grupos


def votar(pref, frames, y0=FILA_Y0, y1=FILA_Y1, ancho=COLS_MAX):
    nb = np.zeros((y1 - y0, ancho), dtype=np.int32)
    ns = np.zeros((y1 - y0, ancho), dtype=np.int32)
    for n in frames:
        img = cargar(pref, n)
        bl, so = mascara(img)
        nb += bl[y0:y1, 0:ancho]
        ns += so[y0:y1, 0:ancho]
    um = max(1, len(frames) // 2)
    return nb >= um, ns >= um


def extraer_glifos(vb, vs, etiqueta, grupo_n, conocidos_w=None):
    """Recorta cajas por segmento y las reparte entre los visibles de la
    etiqueta.  Si hay mas visibles que segmentos (letras pegadas, p.ej.
    el bloque "Adv" de "40 / Adv") se reparte por composicion; si no hay
    reparto valido (mas segmentos que visibles = basura en la banda, o
    un ancho conocido que no casa) se descarta la cadena ENTERA: no se
    inventa nada.  Devuelve [(token, caja)]; token = el char o el
    substring fusionado."""
    v = vb | vs
    cols = np.where(v.any(axis=0))[0]
    if len(cols) == 0:
        return []
    segs = segmentos(list(cols))
    cajas = []
    for x0, x1 in segs:
        sub = v[:, x0:x1 + 1]
        filas = np.where(sub.any(axis=1))[0]
        y0, y1 = int(filas.min()), int(filas.max())
        px = []
        for dy in range(y0, y1 + 1):
            for dx in range(x0, x1 + 1):
                if vb[dy, dx]:
                    px.append(1)
                elif vs[dy, dx]:
                    px.append(2)
                else:
                    px.append(0)
        cajas.append((int(x0), int(x1), y0, y1, px))
    if etiqueta == "?":
        # descifrado (fase 2b): una caja por segmento, sin etiqueta
        print("  [%s] %d frames, %d cajas, cajas %s dy=%s"
              % (etiqueta, grupo_n, len(cajas),
                 [(g[0], g[1]) for g in cajas], [g[2] for g in cajas]))
        return [("", g) for g in cajas]
    vis = [c for c in etiqueta if c != " "]
    if len(vis) == len(segs):
        grupos = [(c, i) for i, c in enumerate(vis)]
    else:
        grupos = _repartir(vis, segs, cajas, conocidos_w or {})
        if grupos is None:
            print("  [%s] %d visibles vs %d segmentos sin reparto valido,"
                  " se ignora" % (etiqueta, len(vis), len(segs)))
            return []
    sal = []
    for t, i in grupos:
        g = cajas[i]
        if len(t) > 1:
            print("  [%s] compuesto %r fusionado en caja %d..%d"
                  % (etiqueta, t, g[0], g[1]))
        sal.append((t, g))
    print("  [%s] %d frames, %d cajas, cajas %s dy=%s"
          % (etiqueta, grupo_n, len(sal), [(g[0], g[1]) for _, g in sal],
             [g[2] for _, g in sal]))
    return sal


def _repartir(vis, segs, cajas, conocidos_w):
    """Reparte `vis` chars contiguos entre len(segs) cajas, en orden.
    Reglas (medir, no suponer):
      * un grupo de UN char CONOCIDO debe medir exactamente su ancho;
      * un grupo de VARIOS chars solo vale si NINGUNO es conocido (los
        conocidos nunca se fusionan: '/' y digitos no se tocan);
      * primera composicion valida en orden lexicografico de cortes
        (la fusion tiende al FINAL, como "40 / Adv"); si ninguna
        valida, se descarta la cadena."""
    n, m = len(vis), len(segs)
    for cortes in combinations(range(1, n), m - 1):
        bordes = (0,) + cortes + (n,)
        grupos = []
        for k in range(m):
            grupos.append(("".join(vis[bordes[k]:bordes[k + 1]]), k))
        valido = True
        for chars, k in grupos:
            ancho = cajas[k][1] - cajas[k][0] + 1
            if len(chars) == 1:
                if chars[0] in conocidos_w and ancho != conocidos_w[chars[0]]:
                    valido = False
                    break
            elif any(c in conocidos_w for c in chars):
                valido = False
                break
        if valido:
            return [(t, k) for t, k in grupos]
    return None


# ---------------------------------------------------------------------------
# Avances y centrado: TODO medido de las SEIS cadenas conocidas.
#   * AMBOS valores se CENTRAN en una columna fija: izquierdo en la 25 y
#     derecho en la 73.  ancho del bloque = avances de los digitos menos
#     el ultimo, mas el ancho de caja (tinta+sombra) del ultimo; y
#     x0 = centro - ancho//2.  Medido: izq "30"/"40" (ancho 26) ->
#     x0=12=25-13, "15" (12+11=23) -> x0=14=25-11, "0" (12) -> x0=19=25-6;
#     der "0" -> 67, "15" -> 62, "30" -> 60 (los tres 73-ancho//2).
#   * El '/' esta en columna FIJA (x0=44 en las seis cadenas): NO se
#     encadena del digito izquierdo.  El modelo viejo de cadena
#     (0, espacio, /) = 18 solo acertaba porque la unica izquierda
#     observada era "30"/"40", que termina en '0' a x0=26; con "0 / 15"
#     (izq x0=19) la cadena daria 37 y el native mide 44.
#   * Round-trip EXACTO obligatorio sobre las seis cadenas; si algo no
#     casa, se aborta (no se inventa metrica).
# ---------------------------------------------------------------------------
def medir_avances(strings_obs):
    visibles = {s: [c for c in s if c != " "] for s, _ in strings_obs}
    cajas_de = {s: cajas for s, cajas in strings_obs}
    avdig = {}
    slash = None
    centros_izq = {}
    centros_der = {}
    for s, _ in strings_obs:
        vis = visibles[s]
        cajas = cajas_de[s]
        print("  %r x0=%s" % (s, [c[0] for c in cajas]))
        if "/" not in vis:
            print("FALLO: cadena sin '/'")
            return None
        ks = vis.index("/")
        # avances digito->digito DENTRO de cada bloque (sin cruzar el '/')
        for ini, fin in ((0, ks), (ks + 1, len(vis))):
            for k in range(ini, fin - 1):
                d = cajas[k + 1][0] - cajas[k][0]
                if vis[k] in avdig and avdig[vis[k]] != d:
                    print("FALLO: avance de %r inconsistente: %d vs %d"
                          % (vis[k], avdig[vis[k]], d))
                    return None
                avdig[vis[k]] = d
        # '/' en columna fija
        if slash is not None and slash != cajas[ks][0]:
            print("FALLO: el '/' no esta en columna fija")
            return None
        slash = cajas[ks][0]
        # centro de cada bloque: x0 del bloque + ancho//2
        for lado, bloque in (("izq", list(range(0, ks))),
                             ("der", list(range(ks + 1, len(vis))))):
            if not bloque:
                continue
            ancho = 0
            for j in range(len(bloque) - 1):
                ancho += avdig[vis[bloque[j]]]
            ult = bloque[-1]
            ancho += cajas[ult][1] - cajas[ult][0] + 1
            centro = cajas[bloque[0]][0] + ancho // 2
            d = centros_izq if lado == "izq" else centros_der
            if s in d:
                print("FALLO: bloque repetido")
                return None
            d[s] = centro
    print("avances digito->digito:", avdig)
    print("columna del '/':", slash)
    print("centro bloque izquierdo:", centros_izq)
    print("centro bloque derecho:", centros_der)
    if len(set(centros_izq.values())) != 1 or len(set(centros_der.values())) != 1:
        print("FALLO: un bloque no se centra en una columna fija")
        return None
    cizq = list(centros_izq.values())[0]
    cder = list(centros_der.values())[0]
    # round-trip: reconstruir las seis cadenas como lo hara el GDScript
    for s, cajas in strings_obs:
        vis = visibles[s]
        ks = vis.index("/")
        pos = []
        bloque = list(range(0, ks))
        if bloque:
            ancho = 0
            for j in range(len(bloque) - 1):
                ancho += avdig[vis[bloque[j]]]
            ancho += cajas[bloque[-1]][1] - cajas[bloque[-1]][0] + 1
            x = cizq - ancho // 2
            for j in bloque:
                pos.append(x)
                if j != bloque[-1]:
                    x += avdig[vis[j]]
        pos.append(slash)
        bloque = list(range(ks + 1, len(vis)))
        ancho = 0
        for j in range(len(bloque) - 1):
            ancho += avdig[vis[bloque[j]]]
        ancho += cajas[bloque[-1]][1] - cajas[bloque[-1]][0] + 1
        x = cder - ancho // 2
        for j in bloque:
            pos.append(x)
            if j != bloque[-1]:
                x += avdig[vis[j]]
        medido = [c[0] for c in cajas]
        if pos != medido:
            print("FALLO RT %r predicho=%s medido=%s" % (s, pos, medido))
            return None
        print("  RT %r exacto: %s" % (s, pos))
    return {"avdig": avdig, "slash": slash,
            "centro_izq": cizq, "centro_der": cder}


# ---------------------------------------------------------------------------
# Subrayada
# ---------------------------------------------------------------------------
def medir_subrayada(pref, n):
    img = cargar(pref, n)
    filas = []
    for y in range(22, 30):
        linea = [x for x in range(0, 96)
                 if tuple(int(v) for v in img[y, x]) in COLS_GD.values()]
        if not linea:
            continue
        # raya mas larga contigua (las sombras de sprite son manchas cortas)
        mejor, actual = [], [linea[0]]
        for x in linea[1:]:
            if x - actual[-1] == 1:
                actual.append(x)
            else:
                if len(actual) > len(mejor):
                    mejor = actual
                actual = [x]
        if len(actual) > len(mejor):
            mejor = actual
        colores = [tuple(int(v) for v in img[y, x]) for x in mejor]
        rep = max(set(colores), key=colores.count)
        nombre = [k for k, v in COLS_GD.items() if v == rep][0]
        filas.append((y, mejor[0], mejor[-1], nombre))
    return filas


# ---------------------------------------------------------------------------
# Banda de llamadas
# ---------------------------------------------------------------------------
def grupos_llamadas():
    grupos = defaultdict(list)
    for n in range(1, 2401):
        img = cargar("t", n)
        bl, so = mascara(img)
        zonab = bl[172:197, 0:256]
        zonas = so[172:197, 0:256]
        if not zonab.any():
            continue
        # dilatacion de la sombra +-2 px
        pad = np.pad(zonas, 2, constant_values=False)
        s2 = np.zeros_like(zonas)
        for dy in range(5):
            for dx in range(5):
                s2 |= pad[dy:dy + 25, dx:dx + 256]
        if (zonab & s2).sum() < max(8, 0.15 * zonab.sum()):
            continue  # blanco sin sombra (41,0,0) = camiseta, no texto
        cols = np.where(zonab.any(axis=0))[0]
        segs = segmentos(list(cols))
        if not segs:
            continue
        grupos[tuple(segs)].append(n)
    print("llamadas: %d grupos con sombra" % len(grupos))
    return grupos


# ---------------------------------------------------------------------------
# Fase 5b: llamadas -> compuestos medidos (texto centrado en x=128)
# ---------------------------------------------------------------------------
def extraer_llamada(pref, n, texto):
    """Compuesto de una llamada + su subrayada, medidos.  El texto es el
    grupo de segmentos contiguo (hueco <= 20 px: el espacio medido en
    FINAL SET mide 15 y lo ajeno >= 30) con mas tinta; el sprite del
    juez queda fuera por hueco (ademas su ropa no pasa la mascara).
    El centro se exige en 128..130 (FINAL SET: x0=67, x1=188 -> 128)."""
    img = cargar(pref, n)
    bl, so = mascara(img)
    zonab = bl[172:197, :]
    zonas = so[172:197, :]
    v = zonab | zonas
    cols = np.where(v.any(axis=0))[0]
    if len(cols) == 0:
        return None
    segs = segmentos(list(cols))
    grupos, actual = [], [segs[0]]
    for a, z in segs[1:]:
        if a - actual[-1][1] <= 20:
            actual.append((a, z))
        else:
            grupos.append(actual)
            actual = [(a, z)]
    grupos.append(actual)
    texto_segs = max(grupos, key=lambda g: sum(int(v[:, a:z + 1].sum())
                                               for a, z in g))
    xs0, xs1 = int(texto_segs[0][0]), int(texto_segs[-1][1])
    centro = xs0 + (xs1 - xs0 + 1) // 2
    if not 126 <= centro <= 130:
        return None
    subzona = v[:, xs0:xs1 + 1]
    filas = np.where(subzona.any(axis=1))[0]
    ys0, ys1 = int(filas.min()), int(filas.max())
    px = []
    for dy in range(ys0, ys1 + 1):
        for dx in range(xs0, xs1 + 1):
            if zonab[dy, dx]:
                px.append(1)
            elif zonas[dy, dx]:
                px.append(2)
            else:
                px.append(0)
    # subrayada: filas 191..196 del PNG, la raya mas larga contigua por
    # fila (mismo criterio que medir_subrayada), recortada a lo que
    # toca el texto (+-4) y relativa a su x0.
    sub = []
    for y in range(191, 197):
        linea = [x for x in range(256)
                 if tuple(int(c) for c in img[y, x]) in COLS_GD.values()]
        if not linea:
            continue
        mejor, act = [], [linea[0]]
        for x in linea[1:]:
            if x - act[-1] == 1:
                act.append(x)
            else:
                if len(act) > len(mejor):
                    mejor = act
                act = [x]
        if len(act) > len(mejor):
            mejor = act
        mejor = [x for x in mejor if xs0 - 4 <= x <= xs1 + 4]
        if not mejor:
            continue
        colores = [tuple(int(c) for c in img[y, x]) for x in mejor]
        rep = max(set(colores), key=colores.count)
        nombre = [k for k, c2 in COLS_GD.items() if c2 == rep][0]
        sub.append((y - 172, mejor[0] - xs0, mejor[-1] - xs0, nombre))
    return {"x0": xs0, "x1": xs1, "y0": ys0, "y1": ys1, "centro": centro,
            "w": xs1 - xs0 + 1, "h": ys1 - ys0 + 1, "px": px,
            "dy": ys0, "sub": sub, "base": 172}


# ---------------------------------------------------------------------------
# Fase 5c: llamadas medias (NET/OUT) medidas del LAYER en VRAM
# ---------------------------------------------------------------------------
def cargar_vram(n):
    return np.frombuffer((FL13 / ("vram_%04d.bin" % n)).read_bytes(),
                         dtype=np.uint8)


def _tile_m(V, i):
    """Matriz 8x8 de valores 0..3 de un tile 2bpp en VRAM (base 0xA000).
    MISMA forma que el renderer verificado de analiza_banda_media.py."""
    off = 0xA000 + i * 16
    m = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        lo, hi = V[off + y * 2], V[off + y * 2 + 1]
        for x in range(8):
            bit = 7 - x
            m[y, x] = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
    return m


def _cgram_rgb(pal, i):
    """Color exacto de CGRAM: (v<<3)|(v>>2) por canal de 5 bits."""
    v = int(pal[i * 2]) | (int(pal[i * 2 + 1]) << 8)

    def c(x):
        return ((x & 31) << 3) | ((x & 31) >> 2)
    return np.array([c(v), c(v >> 5), c(v >> 10)], dtype=np.uint8)


def render_banda_media(V, pal):
    """Compone las filas FILA_MEDIA..+2 del mapa 0xD000 (24x256) con el
    renderer 2bpp verificado.  Devuelve (rgb, tinta): rgb uint8 y
    tinta = hay tinta de la capa (v != 0)."""
    rgb = np.zeros((N_FILAS_MEDIA, 256, 3), dtype=np.uint8)
    tinta = np.zeros((N_FILAS_MEDIA, 256), dtype=bool)
    for i_f, fila in enumerate(range(FILA_MEDIA, FILA_MEDIA + N_FILAS_MEDIA)):
        off = 0xD000 + fila * 64
        for col in range(32):
            t, a = int(V[off + col * 2]), int(V[off + col * 2 + 1])
            tile = t | ((a & 3) << 8)
            p = (a >> 2) & 7
            m = _tile_m(V, tile)
            if a & 0x80:
                m = m[::-1]
            if a & 0x40:
                m = m[:, ::-1]
            for y in range(8):
                for x in range(8):
                    v = int(m[y, x])
                    if v:
                        rgb[i_f * 8 + y, col * 8 + x] = _cgram_rgb(pal,
                                                                   p * 4 + v)
                        tinta[i_f * 8 + y, col * 8 + x] = True
    return rgb, tinta


def extraer_llamada_media(n, texto):
    """Compuesto de una llamada de la banda media, medido del LAYER (VRAM)
    y verificado pixel a pixel contra el framebuffer de FL15.  Mismo
    modelo que extraer_llamada: texto = grupo contiguo (hueco <= 20) con
    mas tinta, centro exigido en 126..130, px 0/1/2 = vacio/blanco/
    sombra; subrayada = por fila, TODOS los tramos contiguos (en la capa
    no hay sprites que cortar), relativos al x0 del texto.  base = 111
    (PNG de la fila 14).  None = no cuadra; un FALLO medicion invalida
    la exportacion entera (no se inventa nada)."""
    if not PAL_LLAM.exists():
        print("FALLO: falta la paleta del texto:", PAL_LLAM)
        raise SystemExit(1)
    V = cargar_vram(n)
    pal = np.frombuffer(PAL_LLAM.read_bytes(), dtype=np.uint8)
    rgb, tinta = render_banda_media(V, pal)
    # verificacion A: el LAYER render debe ser IDENTICO al framebuffer
    pfb = FL15 / ("buf_%d.png" % n)
    if pfb.exists():
        fb = np.asarray(Image.open(pfb).convert("RGB"))
        seg = fb[Y_MEDIA:Y_MEDIA + N_FILAS_MEDIA]
        dif = int((rgb[tinta] != seg[tinta]).any(axis=1).sum())
        if dif:
            print("FALLO: el LAYER de f%d no cuadra con el framebuffer"
                  " (%d px distintos)" % (n, dif))
            raise SystemExit(1)
    else:
        print("  aviso: falta %s (verificacion vs framebuffer omitida)"
              % pfb.name)
    # tinta de texto: solo blanco (231,231,231) y sombra (41,0,0)
    bl, so = mascara(rgb)
    v = bl | so
    filas_sub0 = 8 * 2   # 16: relativo a la banda, filas de subrayada
    malas_txt = tinta[:filas_sub0] & ~v[:filas_sub0]
    if malas_txt.any():
        yy, xx = np.where(malas_txt)
        print("FALLO: f%d tinta de color raro en filas de texto (px %d,%d"
              " = %s)" % (n, int(xx[0]), int(yy[0]),
                          tuple(int(c) for c in rgb[yy[0], xx[0]])))
        raise SystemExit(1)
    # la subrayada y su hueco: en filas 16..23 solo puede haber COLS_GD
    cols_gd = set(COLS_GD.values())
    for yy in range(filas_sub0, N_FILAS_MEDIA):
        for xx in np.where(tinta[yy])[0]:
            c = tuple(int(k) for k in rgb[yy, xx])
            if c not in cols_gd:
                print("FALLO: f%d color raro %s en la subrayada"
                      " (px %d,%d)" % (n, c, int(xx), yy))
                raise SystemExit(1)
    # el texto: grupo contiguo (hueco <= 20) con mas tinta; en la capa
    # NO hay sprites, asi que lo que quede fuera del grupo es contenido
    # del mapa desconocido -> FALLO, no se descarta en silencio
    cols = np.where(v.any(axis=0))[0]
    if len(cols) == 0:
        return None
    segs = segmentos(list(cols))
    grupos, actual = [], [segs[0]]
    for a, z in segs[1:]:
        if a - actual[-1][1] <= 20:
            actual.append((a, z))
        else:
            grupos.append(actual)
            actual = [(a, z)]
    grupos.append(actual)
    texto_segs = max(grupos, key=lambda g: sum(int(v[:, a:z + 1].sum())
                                               for a, z in g))
    if len(grupos) > 1:
        print("FALLO: f%d hay %d grupos de tinta en el LAYER (texto=%r)"
              " -> contenido sin modelar" % (n, len(grupos), texto))
        raise SystemExit(1)
    xs0, xs1 = int(texto_segs[0][0]), int(texto_segs[-1][1])
    centro = xs0 + (xs1 - xs0 + 1) // 2
    if not 126 <= centro <= 130:
        print("FALLO: f%d centro %d fuera de 126..130 (%r)"
              % (n, centro, texto))
        return None
    subzona = v[:, xs0:xs1 + 1]
    filas = np.where(subzona.any(axis=1))[0]
    ys0, ys1 = int(filas.min()), int(filas.max())
    if ys1 >= filas_sub0:
        print("FALLO: f%d el texto invade la fila de subrayada (ys1=%d)"
              % (n, ys1))
        raise SystemExit(1)
    px = []
    for dy in range(ys0, ys1 + 1):
        for dx in range(xs0, xs1 + 1):
            if bl[dy, dx]:
                px.append(1)
            elif so[dy, dx]:
                px.append(2)
            else:
                px.append(0)
    # subrayada: TODOS los tramos contiguos por fila (sin recortar: en
    # el LAYER no hay nada mas), x relativo al x0 del texto, y relativo
    # a la base de la banda (111).
    sub = []
    for y in range(filas_sub0, N_FILAS_MEDIA):
        tramos, act = [], None
        for x in range(256):
            c = tuple(int(k) for k in rgb[y, x]) if tinta[y, x] else None
            if c is None:
                act = None
                continue
            if act is not None and act[2] == c and x == act[1] + 1:
                act[1] = x
            else:
                act = [x, x, c]
                tramos.append(act)
        for x0, x1, c in tramos:
            nombre = [k for k, c2 in COLS_GD.items() if c2 == c][0]
            sub.append((y, x0 - xs0, x1 - xs0, nombre))
    if not sub:
        print("FALLO: f%d sin subrayada (se exige la de 5 filas)" % n)
        raise SystemExit(1)
    # verificacion B: reconstruccion exacta desde px+sub == LAYER
    rec = np.zeros((N_FILAS_MEDIA, 256, 3), dtype=np.uint8)
    w = xs1 - xs0 + 1
    for dy in range(ys1 - ys0 + 1):
        for dx in range(w):
            val = px[dy * w + dx]
            if val:
                rec[ys0 + dy, xs0 + dx] = BLANCO if val == 1 else SOMBRA
    for fy, fx0, fx1, nombre in sub:
        c = COLS_GD[nombre]
        for xx in range(xs0 + fx0, xs0 + fx1 + 1):
            rec[fy, xx] = c
    malo = int(((rec != rgb).any(axis=2) & (tinta | rec.any(axis=2))).sum())
    if malo:
        print("FALLO: f%d la reconstruccion no cuadra con el LAYER"
              " (%d px)" % (n, malo))
        raise SystemExit(1)
    return {"x0": xs0, "x1": xs1, "y0": ys0, "y1": ys1, "centro": centro,
            "w": xs1 - xs0 + 1, "h": ys1 - ys0 + 1, "px": px,
            "dy": ys0, "sub": sub, "base": Y_MEDIA}


# ---------------------------------------------------------------------------
def generar_gd(glifos, med, sub, centros, llam):
    L = []
    L.append("# hud_fuente.gd - GENERADO por romtools/exporta_fuente_hud.py")
    L.append("# NO EDITAR A MANO: se regenera votando m7probe (seis strings")
    L.append("# numericos de referencia + 63 frames de buffer etiquetados por")
    L.append("# WRAM, con 'DEUCE' y el compuesto 'Adv').  Colores: blanco")
    L.append("# (231,231,231) con sombra (41,0,0), texto en filas 7..22.")
    L.append("# AMBOS valores se centran (izq col %d, der col %d) y el '/'"
             % (med["centro_izq"], med["centro_der"]))
    L.append("# es fijo (col %d)." % med["slash"])
    L.append("extends RefCounted")
    L.append("")
    L.append("const BLANCO := Color8(231, 231, 231)")
    L.append("const SOMBRA := Color8(41, 0, 0)")
    L.append("const TEXTO_X := 12  # ancla del fallback con fuente de Godot")
    L.append("const TEXTO_Y := 7")
    L.append("const CENTRO_IZQ := %d  # centro medido del valor izquierdo"
             % med["centro_izq"])
    L.append("# (\"30\"/\"40\" -> x0=12, \"15\" -> x0=14, \"0\" -> x0=19)")
    L.append("const CENTRO_DER := %d  # centro medido del valor derecho"
             % med["centro_der"])
    L.append("# (\"0\" -> x0=67, \"15\" -> x0=62, \"30\" -> x0=60)")
    L.append("const SLASH_X := %d  # columna fija del '/' (las seis cadenas)"
             % med["slash"])
    if "DEUCE" in centros:
        L.append("const CENTRO_DEUCE := %d  # medido: DEUCE (bloque unico"
                 % centros["DEUCE"])
        L.append("# sin '/') ocupa x0=12..84 en los 5 frames limpios)")
    L.append("")
    L.append("# subrayada FIJA: filas 23..27, identica en los seis frames")
    L.append("# conocidos (no depende del texto).  [fila, x0, x1, color]")
    L.append("const SUBRAYADA := [")
    for y, x0, x1, col in sub:
        rgb = COLS_GD[col]
        L.append("\t[%d, %d, %d, Color8(%d, %d, %d)],"
                 % (y, x0, x1, rgb[0], rgb[1], rgb[2]))
    L.append("]")
    L.append("")
    L.append("# Llamadas del arbitro: cada una en SU banda medida")
    L.append("# (LLAM_BASE[texto]: 172 = filas 22-24 del mapa, banda")
    L.append("# inferior; 111 = filas 14-16, banda media con la que el")
    L.append("# ROM anuncia NET/OUT en mitad del juego) y en su columna")
    L.append("# x0 medida (LLAM_X[texto]); subrayada propia relativa al")
    L.append("# borde izquierdo del texto.")
    L.append("const LLAM_Y := 172  # base por defecto (banda inferior)")
    if llam:
        L.append("const LLAM_BASE := {  # base medida por llamada")
        for t in sorted(llam):
            L.append('\t"%s": %d,' % (t, llam[t]["base"]))
        L.append("}")
        L.append("const LLAM_X := {  # x0 medido por llamada")
        for t in sorted(llam):
            L.append('\t"%s": %d,' % (t, llam[t]["x0"]))
        L.append("}")
        L.append("const LLAM_CENTRO := %d  # centro minimo medido:"
                 % sorted(set(r["centro"] for r in llam.values()))[0])
        L.append("# %s"
                 % ", ".join("%s=%d" % (t, r["centro"])
                             for t, r in sorted(llam.items())))
        L.append("# subrayada por llamada, relativa al borde izquierdo")
        L.append("# de su texto: [fila, x0, x1, Color8(r,g,b)]")
        L.append("const SUB_LLAM := {")
        for t in sorted(llam):
            filas = ", ".join(
                "[%d, %d, %d, Color8(%d, %d, %d)]"
                % (fy, fx0, fx1, COLS_GD[col][0], COLS_GD[col][1],
                   COLS_GD[col][2]) for fy, fx0, fx1, col in llam[t]["sub"])
            L.append('\t"%s": [%s],' % (t, filas))
        L.append("}")
    else:
        L.append("const LLAM_BASE := {}")
        L.append("const LLAM_X := {}")
        L.append("const LLAM_CENTRO := 128  # sin llamadas medidas aun")
        L.append("const SUB_LLAM := {}")
    L.append("")
    L.append("# GLIFOS[token]: av = avance digito->digito medido (-1 = sin")
    L.append("# medir: el render falla y se cae a Godot), dy = fila")
    L.append("# relativa al borde superior del texto, w, h, px = w*h")
    L.append("# con 0=vacio, 1=blanco, 2=sombra, de arriba abajo.")
    L.append("# Las claves de VARIOS caracteres son compuestos medidos:")
    L.append("# 'Adv' = bloque de las letras A,d,v pegadas (se centra en")
    L.append("# su bloque como cualquier valor); 'DEUCE' = la palabra")
    L.append("# completa (bloque unico centrado en CENTRO_DEUCE).")
    L.append("const GLIFOS := {")
    for ch in sorted(glifos.keys()):
        g = glifos[ch]
        px = ",".join(str(v) for v in g["px"])
        clave = '\\"' if ch == '"' else ch
        L.append('\t"%s": {"av": %d, "dy": %d, "w": %d, "h": %d, "px": [%s]},'
                 % (clave, med["avdig"].get(ch, -1),
                    g["dy"], g["w"], g["h"], px))
    L.append("}")
    L.append("")
    L.append("")
    L.append("## Ancho de un numero para centrarlo: suma de avances de los")
    L.append("## digitos menos el ultimo, mas el ancho de tinta del ultimo.")
    L.append("## -1 si falta un glifo o hay que usar un avance sin medir.")
    L.append("static func ancho_num(txt: String) -> int:")
    L.append("\tif txt.length() > 1 and GLIFOS.has(txt):")
    L.append("\t\treturn int(GLIFOS[txt][\"w\"])  # compuesto medido")
    L.append("\tvar vis := []")
    L.append("\tfor ch in txt:")
    L.append("\t\tif ch != \" \":")
    L.append("\t\t\tvis.append(ch)")
    L.append("\tif vis.is_empty():")
    L.append("\t\treturn -1")
    L.append("\tvar x := 0")
    L.append("\tfor i in vis.size():")
    L.append("\t\tif not GLIFOS.has(vis[i]):")
    L.append("\t\t\treturn -1")
    L.append("\t\tvar g: Dictionary = GLIFOS[vis[i]]")
    L.append("\t\tif i < vis.size() - 1:")
    L.append("\t\t\tvar av: int = g[\"av\"]")
    L.append("\t\t\tif av < 0:")
    L.append("\t\t\t\treturn -1")
    L.append("\t\t\tx += av")
    L.append("\t\telse:")
    L.append("\t\t\treturn x + int(g[\"w\"])")
    L.append("\treturn -1")
    L.append("")
    L.append("")
    L.append("## Dibuja un numero centrado en la columna `centro` (medido:")
    L.append("## AMBOS valores del marcador se centran en columna fija,")
    L.append("## no se encadenan desde un borde).  false = no dibuja nada.")
    L.append("static func pinta_num(cd: CanvasItem, centro: int, y: int, txt: String) -> bool:")
    L.append("\tif txt.length() > 1 and GLIFOS.has(txt):")
    L.append("\t\t# compuesto medido (p.ej. \"Adv\"): se centra en su")
    L.append("\t\t# bloque como cualquier valor")
    L.append("\t\t_pinta_glifo(cd, centro - (int(GLIFOS[txt][\"w\"]) >> 1), y, txt)")
    L.append("\t\treturn true")
    L.append("\tvar a := ancho_num(txt)")
    L.append("\tif a < 0:")
    L.append("\t\treturn false")
    L.append("\tvar vis := []")
    L.append("\tfor ch in txt:")
    L.append("\t\tif ch != \" \":")
    L.append("\t\t\tvis.append(ch)")
    L.append("\tvar pos := []")
    L.append("\tvar cx := centro - (a >> 1)  # a >> 1 = floor(a/2)")
    L.append("\tfor i in vis.size():")
    L.append("\t\tif not GLIFOS.has(vis[i]):")
    L.append("\t\t\treturn false")
    L.append("\t\tpos.append(cx)")
    L.append("\t\tif i < vis.size() - 1:")
    L.append("\t\t\tvar av: int = GLIFOS[vis[i]][\"av\"]")
    L.append("\t\t\tif av < 0:")
    L.append("\t\t\t\treturn false")
    L.append("\t\t\tcx += av")
    L.append("\tfor i in vis.size():")
    L.append("\t\t_pinta_glifo(cd, int(pos[i]), y, vis[i])")
    L.append("\treturn true")
    L.append("")
    L.append("")
    L.append("## Marcador completo: valor izquierdo centrado en CENTRO_IZQ,")
    L.append("## '/' en columna fija SLASH_X y valor derecho centrado en")
    L.append("## CENTRO_DER.  Valida TODO antes de tocar el CanvasItem:")
    L.append("## si falta un glifo o un avance sin medir, devuelve false")
    L.append("## sin pintar NADA (el caller cae a la fuente de Godot).")
    L.append("static func pinta_marcador(cd: CanvasItem, izq: String, der: String) -> bool:")
    if "DEUCE" in centros:
        L.append("\tif izq == \"DEUCE\" and der == \"\" and GLIFOS.has(\"DEUCE\"):")
        L.append("\t\t# DEUCE reemplaza al marcador completo (bloque unico")
        L.append("\t\t# medido, centrado en CENTRO_DEUCE)")
        L.append("\t\t_pinta_glifo(cd, CENTRO_DEUCE")
        L.append("\t\t\t\t- (int(GLIFOS[\"DEUCE\"][\"w\"]) >> 1), TEXTO_Y, \"DEUCE\")")
        L.append("\t\treturn true")
    L.append("\tif not GLIFOS.has(\"/\"):")
    L.append("\t\treturn false")
    L.append("\tvar a1 := ancho_num(izq)")
    L.append("\tvar a2 := ancho_num(der)")
    L.append("\tif a1 < 0 or a2 < 0:")
    L.append("\t\treturn false")
    L.append("\tfor txt in [izq, der]:")
    L.append("\t\tif txt.length() > 1 and GLIFOS.has(txt):")
    L.append("\t\t\tcontinue  # compuesto medido (p.ej. \"Adv\")")
    L.append("\t\tvar vis := []")
    L.append("\t\tfor ch in txt:")
    L.append("\t\t\tif ch != \" \":")
    L.append("\t\t\t\tvis.append(ch)")
    L.append("\t\tfor i in vis.size():")
    L.append("\t\t\tif not GLIFOS.has(vis[i]):")
    L.append("\t\t\t\treturn false")
    L.append("\t\t\tif i < vis.size() - 1 and int(GLIFOS[vis[i]][\"av\"]) < 0:")
    L.append("\t\t\t\treturn false")
    L.append("\t_pinta_glifo(cd, SLASH_X, TEXTO_Y, \"/\")")
    L.append("\treturn pinta_num(cd, CENTRO_IZQ, TEXTO_Y, izq) \\")
    L.append("\t\tand pinta_num(cd, CENTRO_DER, TEXTO_Y, der)")
    L.append("")
    L.append("")
    L.append("static func _pinta_glifo(cd: CanvasItem, x: int, y: int, ch: String) -> void:")
    L.append("\tvar g: Dictionary = GLIFOS[ch]")
    L.append("\tvar w: int = g[\"w\"]")
    L.append("\tvar h: int = g[\"h\"]")
    L.append("\tvar dy: int = g[\"dy\"]")
    L.append("\tvar px: Array = g[\"px\"]  # arreglo plano (const valido)")
    L.append("\tfor fila in h:")
    L.append("\t\tvar i := fila * w")
    L.append("\t\tvar dx := 0")
    L.append("\t\twhile dx < w:")
    L.append("\t\t\tvar v: int = px[i]")
    L.append("\t\t\tif v == 0:")
    L.append("\t\t\t\ti += 1")
    L.append("\t\t\t\tdx += 1")
    L.append("\t\t\t\tcontinue")
    L.append("\t\t\t#fusiona horizontal: run del mismo valor")
    L.append("\t\t\tvar x1 := dx + 1")
    L.append("\t\t\twhile x1 < w and px[fila * w + x1] == v:")
    L.append("\t\t\t\tx1 += 1")
    L.append("\t\t\tcd.draw_rect(Rect2(x + dx, y + dy + fila, x1 - dx, 1),")
    L.append("\t\t\t\t\tBLANCO if v == 1 else SOMBRA)")
    L.append("\t\t\ti += x1 - dx")
    L.append("\t\t\tdx = x1")
    L.append("")
    L.append("")
    L.append("## Llamada del arbitro: compuesto medido (texto + subrayada")
    L.append("## propia) en su base (LLAM_BASE) y su x0 (LLAM_X)")
    L.append("## medidos.  false = no medido: el caller cae a la fuente")
    L.append("## de Godot.")
    L.append("static func pinta_llamada(cd: CanvasItem, texto: String) -> bool:")
    L.append("\tif not GLIFOS.has(texto) or not SUB_LLAM.has(texto):")
    L.append("\t\treturn false")
    L.append("\tvar g: Dictionary = GLIFOS[texto]")
    L.append("\tvar base := int(LLAM_BASE.get(texto, LLAM_Y))")
    L.append("\tvar x0 := int(LLAM_X.get(texto,")
    L.append("\t\t\tLLAM_CENTRO - (int(g[\"w\"]) >> 1)))")
    L.append("\t_pinta_glifo(cd, x0, base, texto)")
    L.append("\tfor fila in SUB_LLAM[texto]:")
    L.append("\t\tcd.draw_rect(Rect2(x0 + fila[1], base + fila[0],")
    L.append("\t\t\t\tfila[2] - fila[1] + 1, 1), fila[3])")
    L.append("\treturn true")
    SALIDA.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("escrito:", SALIDA)


if __name__ == "__main__":
    print("=== Fase 1: grupos del marcador ===")
    grupos = grupos_marcador()
    etiqueta_de = {}
    for clave, (pref, frames) in grupos.items():
        conocidos = [CONOCIDOS[(pref, n)] for n in frames
                     if (pref, n) in CONOCIDOS]
        if conocidos:
            if len(set(conocidos)) > 1:
                print("FALLO: grupo con dos strings conocidos distintos:",
                      set(conocidos))
                raise SystemExit(1)
            etiqueta_de[clave] = conocidos[0]
    orden = sorted(grupos.items(), key=lambda kv: -len(kv[1][1]))

    glifos = {}
    strings_obs = []
    pendientes = {}     # token -> [(glifo_nuevo, etiqueta)] sin confirmar
    centros_comp = {}   # compuesto sin '/' -> [centro de bloque medido]

    def procesa(pref, frames, etq):
        vb, vs = votar(pref, frames)
        conocidos_w = {t: g["w"] for t, g in glifos.items()}
        gs = extraer_glifos(vb, vs, etq, len(frames), conocidos_w)
        if not gs or etq == "?":
            return gs
        visibles = [c for c in etq if c != " "]
        if (all(len(t) == 1 for t, _ in gs) and len(gs) == len(visibles)
                and "/" in visibles):
            # round-trip SOLO con cadenas numericas 1:1 (el modelo mide
            # digitos); el mismo string en dos ventanas se exige IDENTICO
            cajas = [(g[0], g[1]) for _, g in gs]
            previo = [c for s2, c in strings_obs if s2 == etq]
            if previo:
                if previo[0] != cajas:
                    print("  FALLO: %r con cajas distintas entre frames:"
                          " %s vs %s" % (etq, previo[0], cajas))
                return gs
            strings_obs.append((etq, cajas))
        if len(visibles) > 1 and "/" not in visibles:
            # cadena completa sin '/': DEUCE y similares.  Ademas del
            # glifo por letra (ya en gs) se guarda el bloque ENTERO
            # como compuesto, que es como lo pinta el ROM.
            xs0 = min(g[0] for _, g in gs)
            xs1 = max(g[1] for _, g in gs)
            ys0 = min(g[2] for _, g in gs)
            ys1 = max(g[3] for _, g in gs)
            px = []
            for dy in range(ys0, ys1 + 1):
                for dx in range(xs0, xs1 + 1):
                    if vb[dy, dx]:
                        px.append(1)
                    elif vs[dy, dx]:
                        px.append(2)
                    else:
                        px.append(0)
            gs.append((etq, (xs0, xs1, ys0, ys1, px)))
        for t, g in gs:
            w = g[1] - g[0] + 1
            h = g[3] - g[2] + 1
            # dy es relativo a la banda (vb ya viene cortado en filas 7..22)
            nuevo = {"w": w, "h": h, "px": g[4], "dy": g[2], "nf": len(frames)}
            if len(t) > 1 and "/" not in visibles:
                # solo el compuesto SIN '/' (DEUCE) tiene centro propio;
                # "Adv" se centra en su bloque como cualquier valor
                centros_comp.setdefault(t, []).append(g[0] + w // 2)
            prev = glifos.get(t)
            if prev is None:
                if len(frames) >= 20:
                    # grupo votado (>=20 frames): se fija YA; ademas
                    # alimenta los anchos de _repartir para el resto
                    glifos[t] = nuevo
                else:
                    pendientes.setdefault(t, []).append((nuevo, etq))
            elif prev["px"] != g[4] or prev["dy"] != g[2]:
                # procedencia: una muestra votada (>=20 frames) gana a
                # una unica (posible contaminacion por pelota/sprite);
                # dos votadas que chocan = fallo real.
                if len(frames) >= 20 and prev.get("nf", 0) < 20:
                    print("  glifo %r actualizado desde grupo votado (%s)"
                          % (t, etq))
                    glifos[t] = nuevo
                elif len(frames) >= 20:
                    print("  FALLO: glifo %r inconsistente entre strings"
                          " votadas" % t)
                else:
                    print("  aviso: %r de %s ignorado (muestra unica)"
                          % (t, etq))
        return gs

    print("=== Fase 2a: grupos CONOCIDOS (etiquetan glifos) ===")
    for clave, (pref, frames) in orden:
        # los s son un frame por ventana (captura de buffer a mitad de
        # overlay, estable por construccion): se aceptan desde 1 frame.
        if etiqueta_de.get(clave) and (len(frames) >= 20 or pref == "s"):
            procesa(pref, frames, etiqueta_de[clave])
    print("=== Fase 2b: resto de grupos (descifrado) ===")
    for clave, (pref, frames) in orden:
        if clave in etiqueta_de or len(frames) < 20:
            if len(frames) >= 20 and clave not in etiqueta_de:
                print("  %s: grupo de %d frames sin etiquetar, se ignora"
                      % (pref, len(frames)))
            continue
        vb, vs = votar(pref, frames)
        gs = extraer_glifos(vb, vs, "?", len(frames))
        if not gs:
            continue
        cadena, desconocidos = [], []
        for _, g in gs:
            match = None
            for ch, gl in glifos.items():
                if (gl["w"] == g[1] - g[0] + 1
                        and gl["h"] == g[3] - g[2] + 1
                        and gl["px"] == g[4] and gl["dy"] == g[2]):
                    match = ch
                    break
            if match is None:
                desconocidos.append((g[0], g[1] - g[0] + 1, g[3] - g[2] + 1))
            else:
                cadena.append(match)
        print("  %s %d frames (%05d..%05d) descifrado=%r desconocidos=%s"
              % (pref, len(frames), frames[0], frames[-1], "".join(cadena),
                 desconocidos))
        if desconocidos:
            lienzo = Image.new("RGB", (170, 15), (30, 30, 30))
            px = lienzo.load()
            for yy in range(15):
                for xx in range(170):
                    if vb[yy, xx]:
                        px[xx, yy] = BLANCO
                    elif vs[yy, xx]:
                        px[xx, yy] = SOMBRA
            lienzo = lienzo.resize((170 * 4, 15 * 4), Image.NEAREST)
            lienzo.save(OUT / ("desconocido_%s%05d.png" % (pref, frames[0])))

    if " " not in glifos:
        glifos[" "] = {"w": 0, "h": 0, "px": [], "dy": 0, "nf": 0}
    print("=== Fase 2c: glifos nuevos por mayoria de frames ===")
    # Los s son un frame por ventana (sin voto): los glifos NUEVOS
    # (D,E,U,C y el compuesto "Adv") se confirman por mayoria entre
    # todos los frames que los contienen.  Los que ya estaban (votados
    # en t/q) NO se tocan (procedencia).
    for t in sorted(pendientes):
        if t in glifos:
            continue
        cuenta = {}
        for nuevo, etq in pendientes[t]:
            k = (tuple(nuevo["px"]), nuevo["dy"], nuevo["w"], nuevo["h"])
            e = cuenta.setdefault(k, [nuevo, 0, []])
            e[1] += nuevo["nf"]   # ponderado por frames, no por entradas
            e[2].append(etq)
        mejor = max(cuenta.values(), key=lambda e: e[1])
        total = sum(e[1] for e in cuenta.values())
        if len(cuenta) > 1:
            print("  %r con %d variantes; gana la mayoria" % (t, len(cuenta)))
        glifos[t] = mejor[0]
        print("  glifo nuevo %r mayoria %d/%d frames (%s)"
              % (t, mejor[1], total, " ".join(mejor[2])))
    centros = {}
    for t, cs in sorted(centros_comp.items()):
        if len(set(cs)) != 1:
            print("FALLO: compuesto %r con centros distintos: %s"
                  % (t, sorted(set(cs))))
            raise SystemExit(1)
        centros[t] = cs[0]
        print("compuesto %r centrado en la columna %d" % (t, cs[0]))
    print("=== Fase 3: avances y centrado medidos ===")
    med = medir_avances(strings_obs)
    if med is None:
        raise SystemExit(1)
    print("=== Fase 4: subrayada ===")
    pares4 = [("t", 150), ("t", 750), ("t", 1220),
              ("q", 1), ("q", 530), ("q", 1019)]
    subs = {}
    for pref, n in pares4:
        if not (M7 / ("%s%05d.png" % (pref, n))).exists():
            print("FALLO: falta el native %s%05d" % (pref, n))
            raise SystemExit(1)
        subs[(pref, n)] = medir_subrayada(pref, n)
        print("  %s%05d: %s" % (pref, n, subs[(pref, n)]))
    claves = set(tuple(tuple(fila) for fila in s) for s in subs.values())
    if len(claves) != 1:
        print("FALLO: la subrayada cambia entre frames (no es fija)")
        raise SystemExit(1)
    print("=== Fase 5: banda de llamadas ===")
    gl = grupos_llamadas()
    orden2 = sorted(gl.items(), key=lambda kv: -len(kv[1]))
    recortes = []
    for firma, frames in orden2[:12]:
        if len(frames) < 15:
            continue
        vb, vs = votar("t", frames, 172, 197, 256)
        cols = np.where((vb | vs).any(axis=0))[0]
        filas = np.where((vb | vs).any(axis=1))[0]
        print("  llamada %3d frames  t%05d..t%05d  filas %d..%d cols %d..%d segs=%d"
              % (len(frames), frames[0], frames[-1],
                 filas.min() + 172, filas.max() + 172,
                 cols.min(), cols.max(), len(firma)))
        lienzo = Image.new("RGB", (256, 25), (30, 30, 30))
        px = lienzo.load()
        for yy in range(25):
            for xx in range(256):
                if vb[yy, xx]:
                    px[xx, yy] = BLANCO
                elif vs[yy, xx]:
                    px[xx, yy] = SOMBRA
        rec = lienzo.crop((max(0, int(cols.min()) - 4), 0,
                           min(256, int(cols.max()) + 5), 25))
        rec = rec.resize((rec.width * 5, 25 * 5), Image.NEAREST)
        nombre = OUT / ("llamada_f%05d.png" % frames[0])
        rec.save(nombre)
        recortes.append(nombre)
    # montana de recortes para verlos de una vez
    if recortes:
        alto = 25 * 5
        ancho = sum(Image.open(r).width for r in recortes)
        montana = Image.new("RGB", (ancho, alto), (0, 0, 0))
        x = 0
        for r in recortes:
            im = Image.open(r)
            montana.paste(im, (x, 0))
            x += im.width
        montana.save(OUT / "llamadas_montana.png")
        print("montana de llamadas:", OUT / "llamadas_montana.png")
    print("=== Fase 5b: llamadas (compuesto medido + subrayada) ===")
    por_texto = {}
    for n, texto in sorted(S_LLAMADAS.items()):
        if not (M7 / ("l%05d.png" % n)).exists():
            print("  falta l%05d de %r: se ignora (fallback Godot)"
                  % (n, texto))
            continue
        r = extraer_llamada("l", n, texto)
        if r is None:
            print("FALLO: la llamada %r (l%05d) no cuadra (centro/grupo)"
                  % (texto, n))
            raise SystemExit(1)
        por_texto.setdefault(texto, []).append((n, r))
    llam = {}
    for texto, rs in sorted(por_texto.items()):
        grupos = {}
        for n, r in rs:
            k = (tuple(r["px"]), r["centro"], tuple(r["sub"]))
            grupos.setdefault(k, []).append((n, r))
        mejor = max(grupos.values(), key=len)
        if len(mejor) * 2 <= len(rs):
            print("FALLO: %r sin mayoria (%d variantes en %d frames)"
                  % (texto, len(grupos), len(rs)))
            raise SystemExit(1)
        if len(grupos) > 1:
            fuera = [n for g in grupos.values() if g is not mejor
                     for n, _ in g]
            print("  %r: %d variantes; gana la mayoria %d/%d frames"
                  " (fuera: %s, posible pelota sobre el texto)"
                  % (texto, len(grupos), len(mejor), len(rs), fuera))
        n0, r = mejor[0]
        llam[texto] = r
        glifos.setdefault(texto, {"w": r["w"], "h": r["h"], "px": r["px"],
                                  "dy": r["dy"], "nf": 1})
        print("  %r l%05d: x=%d..%d y=%d..%d centro=%d sub=%s"
              % (texto, n0, r["x0"], r["x1"], r["y0"], r["y1"],
                 r["centro"], r["sub"]))
    print("=== Fase 5c: llamadas medias de VRAM (NET/OUT) ===")
    # NET solo existe compuesta (la cadena "NET" NO esta en el ROM como
    # ASCII: busca_net.py, 0 hits); su texto vive en el LAYER de las
    # filas 14-16 del mapa, precargado en VRAM tras la carga de escena.
    # Se mide del dump FL13 del frame y se exige IDENTICA al
    # framebuffer FL15 (verificacion A) y a la reconstruccion px+sub
    # (verificacion B).  Misma mayoria por texto que en la 5b.
    por_media = {}
    for n, texto in sorted(S_LLAM_MEDIA.items()):
        if not (FL13 / ("vram_%04d.bin" % n)).exists():
            print("  falta vram_%04d de %r: se ignora (fallback Godot)"
                  % (n, texto))
            continue
        r = extraer_llamada_media(n, texto)
        if r is None:
            print("FALLO: la llamada media %r (f%d) no cuadra"
                  " (centro/grupo)" % (texto, n))
            raise SystemExit(1)
        por_media.setdefault(texto, []).append((n, r))
        print("  %r f%d LAYER: x=%d..%d y=%d..%d centro=%d sub=%s"
              % (texto, n, r["x0"], r["x1"], r["y0"], r["y1"],
                 r["centro"], r["sub"]))
    for texto, rs in sorted(por_media.items()):
        grupos = {}
        for n, r in rs:
            k = (tuple(r["px"]), r["centro"], tuple(r["sub"]))
            grupos.setdefault(k, []).append((n, r))
        mejor = max(grupos.values(), key=len)
        if len(mejor) * 2 <= len(rs):
            print("FALLO: %r sin mayoria (%d variantes en %d frames)"
                  % (texto, len(grupos), len(rs)))
            raise SystemExit(1)
        if len(grupos) > 1:
            fuera = [n for g in grupos.values() if g is not mejor
                     for n, _ in g]
            print("  %r: %d variantes; gana la mayoria %d/%d frames"
                  " (fuera: %s)" % (texto, len(grupos), len(mejor),
                                    len(rs), fuera))
        n0, r = mejor[0]
        llam[texto] = r
        glifos.setdefault(texto, {"w": r["w"], "h": r["h"], "px": r["px"],
                                  "dy": r["dy"], "nf": 1})
        print("  %r mayoria f%d: base=%d x0=%d" % (texto, n0,
                                                   r["base"], r["x0"]))
    print("=== Fase 6: generar hud_fuente.gd ===")
    generar_gd(glifos, med, subs[("t", 150)], centros, llam)
    print("glifos:", sorted(glifos.keys()))
