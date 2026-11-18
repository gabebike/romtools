# exporta_muros.py - Exporta la tira del arte DEBAJO de la linea de fondo
# (mundo 206..382) por pista, cosiendo las capturas de spc_demo3.
#
# GEOMETRIA (medida, no supuesta):
#   * El BG1 del ROM es un mapa 64x64 (512x512 px) que solo se DESPLAZA:
#         fila_mapa = fila_pantalla + vscroll
#         col_mapa  = col_pantalla + hscroll
#     La referencia "paneo 0" (vscroll=128, hscroll=128) es el mundo del
#     clon: fila_mundo = fila_mapa - 128.  Verificado en tres capturas:
#     la linea de servicio (mundo 167) cae en la 39 con vscroll 256, en la
#     18 con 277, y la de dobles (mundo 205) en la 46 con 287.
#   * La tira = filas de mundo 206..382 en las columnas de mapa 128..383
#     (la ventana visible a paneo 0, hscroll=128).
#
# COLOR (medido con diag_pares.py):
#   * El arte es fijo en el mapa, pero cada escena aplica color math con
#     un aporte de subscreen que desplaza TODO el fotograma un global
#     pequeno (0, 1 o 2 niveles por canal en 5 bits).  Por eso se VOTA EN
#     ESPACIO 5 BITS (r>>3 es el inverso exacto de (c<<3)|(c>>2)) y cada
#     captura se corrige con su offset global contra una referencia (la
#     mas profunda con hscroll en [116,140], la ventana del clon).
#   * Una captura cuyo acuerdo tras corregir es <50% no es la misma
#     escena (medido: k22 vs k153 del templo dan 9%) y se descarta.
#   * Los sprites/HUD van en coordenadas de PANTALLA, asi que se
#     desalinean entre capturas y el modo los borra.
import os, re, sys
from collections import Counter, defaultdict

DEMO = r"R:\Documents\Mesen2\LuaScriptData\spc_demo3"
SALIDA = r"R:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos"

MUNDO_MIN, MUNDO_MAX = 206, 382          # filas de mundo de la tira
COL_MIN, COL_MAX = 128, 384              # columnas de mapa visibles a paneo 0
UMBRAL_ACUERDO = 0.44                    # acuerdo minimo para keep de captura
                                         # (k148 del estadio da 46.5% por la
                                         # color math espacial: 0 en las filas
                                         # donde el subscreen esta oscuro)
UMBRAL_OFFSET = 3                        # offset maximo por canal (5 bits)
UMBRAL_CLUSTER = 9                       # tolerancia del cluster mayoritario:
                                         # el estadio k148 tiene offset
                                         # ESPACIAL (0 en filas de subscreen
                                         # oscuro, 8 en las demás) y sus muros
                                         # quedan a 8 niveles de k7/k86; el
                                         # texto OUT y los objetos se quedan a
                                         # >=11 (blanco 31,31,31; azul 0,17,30
                                         # contra muro 13,7,4)
HUD_MIN, HUD_MAX = 112, 137             # banda de pantalla del texto OUT y su
                                         # barra azul (medido en k7: 113-135);
                                         # el HUD va a fila fija, asi que en
                                         # coordenadas de mapa cae en filas
                                         # distintas segun el vscroll


def mediana(grupo):
    return tuple(sorted(v[i] for v in grupo)[len(grupo)//2] for i in range(3))


def elige_mayoria(votos):
    """votos: [(v, norm)].  Cluster de tolerancia amplia; si el cluster
    une tonos separados (muro restando y muro sumando), manda la ESCENA
    MAS PROFUNDA, que es la del barrido del clon."""
    mayor, nmayor = None, 0
    for _, v in votos:
        n = sum(1 for _, w in votos
                if max(abs(w[i]-v[i]) for i in range(3)) <= UMBRAL_CLUSTER)
        if n > nmayor:
            mayor, nmayor = v, n
    grupo = [(vv, w) for vv, w in votos
             if max(abs(w[i]-mayor[i]) for i in range(3)) <= UMBRAL_CLUSTER]
    amplitud = [max(w[i] for _, w in grupo) - min(w[i] for _, w in grupo)
                for i in range(3)]
    if max(amplitud) > 2:
        return max(grupo, key=lambda t: t[0])[1]
    return mediana([w for _, w in grupo])


def elige(votos, fm):
    """votos: [(v, norm)]; fm: fila de mapa.  Devuelve el color ganador."""
    base = max(votos, key=lambda t: t[0])[1]     # el voto mas profundo
    cerca = [(vv, w) for vv, w in votos
             if max(abs(w[i]-base[i]) for i in range(3)) <= 2]
    if len(cerca) * 2 > len(votos):
        return mediana([w for _, w in cerca])
    if len(cerca) * 2 == len(votos):
        # empate 1-1: si el cluster del base va ENTERO en la banda del
        # HUD (texto a pantalla fija) y hay votos fuera de ella, el
        # texto es un solape y manda la escena
        if all(HUD_MIN <= fm - vv <= HUD_MAX for vv, _ in cerca):
            fuera = [(vv, w) for vv, w in votos
                     if not (HUD_MIN <= fm - vv <= HUD_MAX)]
            if fuera:
                return elige_mayoria(fuera)
        return mediana([w for _, w in cerca])
    return elige_mayoria(votos)

COURTS = {
    "dura":    ((74, 115, 115), (74, 107, 107)),
    "tierra":  ((132, 99, 74), (123, 90, 66)),
    "cesped":  ((82, 99, 41), (74, 90, 33)),
    "noche":   ((57, 90, 132), (49, 82, 123)),
    "montana": ((173, 148, 140), (173, 148, 140)),
    "playa":   ((239, 231, 165), (239, 231, 165)),
    "templo":  ((123, 57, 41), (140, 57, 24)),
    "resort":  ((107, 90, 156), (107, 115, 214)),
    "estadio": ((90, 132, 115), (107, 156, 132)),
}

def carga_png(ruta):
    import struct, zlib
    data = open(ruta, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, an, alto, idat = 8, None, None, b""
    while pos < len(data):
        lon = struct.unpack(">I", data[pos:pos+4])[0]
        tipo = data[pos+4:pos+8]
        cuerpo = data[pos+8:pos+8+lon]
        if tipo == b"IHDR":
            an, alto, bpp, ctype = struct.unpack(">IIBB", cuerpo[:10])
            assert bpp == 8 and ctype == 2
        elif tipo == b"IDAT":
            idat += cuerpo
        elif tipo == b"IEND":
            break
        pos += 12 + lon
    raw = zlib.decompress(idat)
    filas, stride, prev, p = [], an*3, bytearray(an*3), 0
    for _ in range(alto):
        f = raw[p]; p += 1
        linea = bytearray(raw[p:p+stride]); p += stride
        if f == 1:
            for i in range(3, stride):
                linea[i] = (linea[i] + linea[i-3]) & 0xFF
        elif f == 2:
            for i in range(stride):
                linea[i] = (linea[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(stride):
                a = linea[i-3] if i >= 3 else 0
                linea[i] = (linea[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif f == 4:
            for i in range(stride):
                a = linea[i-3] if i >= 3 else 0
                b = prev[i]
                c = prev[i-3] if i >= 3 else 0
                pa, pb, pc = abs(b-c), abs(a-c), abs(a+b-2*c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                linea[i] = (linea[i] + pr) & 0xFF
        filas.append(bytes(linea))
        prev = linea
    return an, alto, filas

def guarda_png(ruta, an, alto, pixeles):
    import struct, zlib
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = bytearray()
    for y in range(alto):
        raw.append(0)
        raw += pixeles[y*an*3:(y+1)*an*3]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", an, alto, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    open(ruta, "wb").write(png)

def expand5(c):
    return (c << 3) | (c >> 2)

def dom5(fila, an, desde, hasta):
    c = Counter()
    for x in range(desde, hasta, 2):
        c[(fila[3*x] >> 3, fila[3*x+1] >> 3, fila[3*x+2] >> 3)] += 1
    color, n = c.most_common(1)[0]
    return color, n*2/(hasta-desde)

def mas_cerca(color, opciones):
    mejor, dmejor = None, 1e18
    for nombre, refs in opciones:
        for ref in refs:
            d = sum((a-b)**2 for a, b in zip(color, ref))
            if d < dmejor:
                mejor, dmejor = nombre, d
    return mejor

def parsea_ppu(n):
    ruta = os.path.join(DEMO, f"ppu_k{n}.txt")
    if not os.path.exists(ruta):
        return None
    txt = open(ruta, encoding="utf-8", errors="replace").read()
    f = int(re.search(r"frame (\d+)", txt).group(1))
    v = int(re.search(r"layers\[0\]\.vscroll\s+= (\d+)", txt).group(1))
    h = int(re.search(r"layers\[0\]\.hscroll\s+= (\d+)", txt).group(1))
    pngs = [x for x in os.listdir(DEMO) if x.startswith(f"parte_k{n}_f")
            and x.endswith(".png")]
    if not pngs:
        return None
    return f, v, h, os.path.join(DEMO, pngs[0])

def pixeles_zona(filas, v, h):
    """{(col_mapa, fila_mapa): (r5,g5,b5)} de la zona de la tira."""
    out = {}
    alto = len(filas)
    for fm in range(max(MUNDO_MIN+128, v), min(MUNDO_MAX+128, v+alto-1)+1):
        y = fm - v
        fila = filas[y]
        for x in range(256):
            cm = (x + h) & 511
            if COL_MIN <= cm < COL_MAX:
                out[(cm, fm)] = (fila[3*x] >> 3, fila[3*x+1] >> 3,
                                 fila[3*x+2] >> 3)
    return out

def main():
    # ---- inventario + clasificacion ----
    capturas = []
    for n in range(1, 301):
        r = parsea_ppu(n)
        if not r:
            continue
        f, v, h, ruta = r
        an, alto, filas = carga_png(ruta)
        votos = Counter()
        for y in range(20, 41):
            c, cob = dom5(filas[y], an, 0, an)
            if cob > 0.35:
                votos[c] += cob
        if not votos:
            continue
        sup = max(votos, key=votos.get)
        sup8 = tuple(expand5(c) for c in sup)
        pista = mas_cerca(sup8, [(k, v2) for k, v2 in COURTS.items()])
        capturas.append({"k": n, "v": v, "h": h, "ruta": ruta, "pista": pista})
    por_pista = defaultdict(list)
    for c in capturas:
        por_pista[c["pista"]].append(c)
    print(f"capturas clasificadas: {len(capturas)}")

    # ---- por pista: referencia + offsets + votacion 5 bits ----
    for pista in sorted(por_pista):
        caps = por_pista[pista]
        # referencia: la mas profunda con h en [116,140]; si no, la mas profunda
        centradas = [c for c in caps if 116 <= c["h"] <= 140]
        ref = max(centradas or caps, key=lambda c: c["v"])
        an, alto, filas_ref = carga_png(ref["ruta"])
        zref = pixeles_zona(filas_ref, ref["v"], ref["h"])
        # zonas de las capturas aceptadas.  Filtro en dos etapas: primero
        # se estima el offset GLOBAL mediano contra la referencia (la
        # escena resta/suma un tono parejo al subscreen) y luego se mide
        # el acuerdo TOLERANTE (<=2 niveles por canal) ya corregido.  El
        # offset NO se aplica al votar: la mediana del final lo absorbe.
        kept = [ref["k"]]
        dropped = []
        zonas = [{"k": ref["k"], "v": ref["v"], "z": zref, "off": [0, 0, 0]}]
        for c in caps:
            if c["k"] == ref["k"]:
                continue
            an2, alto2, filas = carga_png(c["ruta"])
            z = pixeles_zona(filas, c["v"], c["h"])
            comunes = set(z) & set(zref)
            if len(comunes) < 500:
                dropped.append((c["k"], "solape pequeno"))
                continue
            diffs = [[], [], []]
            for p in comunes:
                a, b = z[p], zref[p]
                for i in range(3):
                    diffs[i].append(a[i] - b[i])
            # offset = MODA de las diferencias por canal (no la mediana):
            # en el estadio la distribucion es bimodal (0 en las filas donde
            # el subscreen esta oscuro, 8 en las que no) y la mediana cae
            # en el valle; la moda toma la masa dominante.
            off = [Counter(d).most_common(1)[0][0] for d in diffs]
            cerca = 0
            for p in comunes:
                a, b = z[p], zref[p]
                if max(abs((a[i]-off[i]) - b[i]) for i in range(3)) <= 2:
                    cerca += 1
            acuerdo = cerca / len(comunes)
            if acuerdo < UMBRAL_ACUERDO:
                dropped.append((c["k"], f"acuerdo {acuerdo:.0%}"))
                continue
            zonas.append({"k": c["k"], "v": c["v"], "z": z, "off": off})
            kept.append(c["k"])
        # imagen final: votos NORMALIZADOS por el offset de su captura.  El
        # pixel base es el del voto MAS PROFUNDO (no el de la referencia:
        # en dura/tierra/playa la referencia es somera).  Los votos pegados
        # al base (<=2) forman el cluster bueno; si la mayoria se va del
        # base, el sprite es del propio base (texto OUT, que va a pantalla
        # fija y por eso cae en filas de mapa distintas) y manda el cluster
        # mayoritario.  Tras normalizar, los muros aceptados quedan a <=3
        # niveles entre si; el texto/objetos se quedan a >=8.
        ancho_m = COL_MAX - COL_MIN
        alto_m = MUNDO_MAX - MUNDO_MIN + 1
        filas_out = []
        huecos = 0
        contestados = 0
        ultima = None
        ultima_datos = -1
        sin_datos = True
        for fm in range(MUNDO_MIN+128, MUNDO_MAX+129):
            fila_out = bytearray()
            fila_datos = False
            for cm in range(COL_MIN, COL_MAX):
                votos_px = []            # [(v, normalizado)]
                for zona in zonas:
                    px = zona["z"].get((cm, fm))
                    if not px:
                        continue
                    norm = tuple(max(0, min(31, px[i] - zona["off"][i]))
                                 for i in range(3))
                    votos_px.append((zona["v"], norm))
                if votos_px:
                    g = elige(votos_px, fm)
                    fila_out += bytes((expand5(g[0]), expand5(g[1]),
                                       expand5(g[2])))
                    if any(max(abs(v[1][i]-g[i]) for i in range(3)) > 2
                           for v in votos_px):
                        contestados += 1
                    fila_datos = True
                    sin_datos = False
                elif ultima is not None:
                    fila_out += bytes(ultima[3*(cm-COL_MIN):3*(cm-COL_MIN)+3])
                    huecos += 1
                else:
                    fila_out += bytes([0, 0, 0])
                    huecos += 1
            filas_out.append(bytes(fila_out))
            if fila_datos:
                ultima = filas_out[-1]
                ultima_datos = len(filas_out) - 1
        ruta_out = os.path.join(SALIDA, f"muro_{pista}.png")
        if sin_datos:
            # ninguna captura llego a la zona (p.ej. la noche): no se
            # escribe nada y la pista conserva su relleno plano.  OJO: la
            # noche SI tiene tira, pero la cose exporta_noche.py desde el
            # volcado m7probe; borrarla aqui la dejaba sin muro.
            if pista != "noche" and os.path.exists(ruta_out):
                os.remove(ruta_out)
            print(f"{pista:<8s} ref=k{ref['k']}(v={ref['v']},h={ref['h']})  "
                  f"SIN DATOS en la zona -> sin tira (queda el relleno plano)")
            continue
        # RECORTE DE LA COLA SIN DATOS.  Cuando ninguna captura llega a las
        # ultimas filas de mundo, el relleno de arriba repite la ultima fila
        # con datos hacia abajo; en un arte de franjas verticales (la hierba
        # del estadio) eso se ve como un CODIGO DE BARRAS de 32 filas en el
        # borde inferior, y en el original esa zona no se ve nunca en esta
        # proyeccion.  Se escribe solo hasta la ultima fila con datos y el
        # resto queda al relleno plano de la pista, que ya esta declarado.
        alto_util = ultima_datos + 1
        cola = alto_m - alto_util
        filas_out = filas_out[:alto_util]
        guarda_png(ruta_out, ancho_m, alto_util, b"".join(filas_out))
        print(f"{pista:<8s} ref=k{ref['k']}(v={ref['v']},h={ref['h']})  "
              f"kept={kept}  dropped={dropped}")
        print(f"         -> muro_{pista}.png {ancho_m}x{alto_util}, "
              f"{huecos} px rellenados, {contestados} px contestados, "
              f"cola sin datos recortada={cola}")

if __name__ == "__main__":
    main()
