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
#   * Tres strings son CONOCIDOS por medicion directa de los recortes:
#       t00150 -> "30 / 0"   t00750 -> "40 / 0"   t01220 -> "40 / 15"
#     Con ellos (primero) se etiquetan los glifos; el resto de grupos se
#     descifran con esos glifos y lo que no case se avisa y se recorta.
#   * Modelo de avances medido (ver medir_avances): valor izquierdo
#     secuencial con avance por digito (3,4 -> 14; 1 -> 12), cadena
#     (0, espacio, /) = 18 y valor derecho CENTRADO en la columna 73.
#     Round-trip EXACTO obligatorio sobre los tres strings observados; si
#     algo no casa, se aborta (no se inventa metrica).
#   * La subrayada (filas 23..27) se mide de los natives por la raya mas
#     larga de cada fila (las sombras de sprite son manchas cortas) y se
#     exige identica en los tres frames conocidos.
#   * Banda de llamadas (filas 172..197): se agrupa exigiendo ademas sombra
#     (41,0,0) junto al blanco, que es lo que distingue texto de camisetas.
#
# SALIDA: smash-tennis-godot/src/render/hud_fuente.gd (GENERADO, no editar)
#         recortes en Temp para revisar a ojo.
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

M7 = Path(r"K:\Documents\Mesen2\LuaScriptData\m7probe")
GODOT = Path(r"K:\Documents\Proyecto predeterminado\smash-tennis-godot")
OUT = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")
SALIDA = GODOT / "src" / "render" / "hud_fuente.gd"

# Medido por ventanas_marcador.py (tres ventanas de exactamente 153 frames).
VENTANAS = [(135, 287), (666, 818), (1127, 1279)]

# Strings conocidos por medicion directa de los recortes (NO supuestos).
CONOCIDOS = {150: "30 / 0", 750: "40 / 0", 1220: "40 / 15"}

FILA_Y0, FILA_Y1 = 7, 22   # filas del texto del marcador (exclusive y1)
COLS_MAX = 170
BLANCO = (231, 231, 231)
SOMBRA = (41, 0, 0)
COLS_GD = {"negro": (0, 0, 0), "gris": (66, 66, 66), "violeta": (115, 115, 255)}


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


def cargar(n):
    return np.asarray(Image.open(M7 / ("t%05d.png" % n)).convert("RGB"))


def firma_de(b, s):
    """Firma con CONTENIDO: segmentos + pixeles dentro de los segmentos."""
    zonab = b[FILA_Y0:FILA_Y1, 0:COLS_MAX]
    zonas = s[FILA_Y0:FILA_Y1, 0:COLS_MAX]
    cols = np.where((zonab | zonas).any(axis=0))[0]
    if len(cols) == 0:
        return None
    segs = segmentos(list(cols))
    x0, x1 = int(cols.min()), int(cols.max())
    if not (4 <= len(segs) <= 5 and x0 <= 16 and x1 <= 90):
        return None
    contenido = bytearray()
    for a, bcol in segs:
        contenido += np.packbits((zonab | zonas)[:, a:bcol + 1]).tobytes()
    return (tuple(segs), bytes(contenido))


def grupos_marcador():
    grupos = defaultdict(list)
    descartes = 0
    for a, b in VENTANAS:
        for n in range(a, b + 1):
            img = cargar(n)
            bl, so = mascara(img)
            f = firma_de(bl, so)
            if f is None:
                descartes += 1
                continue
            grupos[f].append(n)
    print("marcador: %d grupos, %d frames descartados (sprite/fuera de patron)"
          % (len(grupos), descartes))
    return grupos


def votar(frames, y0=FILA_Y0, y1=FILA_Y1, ancho=COLS_MAX):
    nb = np.zeros((y1 - y0, ancho), dtype=np.int32)
    ns = np.zeros((y1 - y0, ancho), dtype=np.int32)
    for n in frames:
        img = cargar(n)
        bl, so = mascara(img)
        nb += bl[y0:y1, 0:ancho]
        ns += so[y0:y1, 0:ancho]
    um = max(3, len(frames) // 2)
    return nb >= um, ns >= um


def extraer_glifos(vb, vs, etiqueta, grupo_n):
    v = vb | vs
    cols = np.where(v.any(axis=0))[0]
    if len(cols) == 0:
        return []
    segs = segmentos(list(cols))
    glifos = []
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
        glifos.append((int(x0), int(x1), y0, y1, px))
    print("  [%s] %d frames, %d glifos, cajas %s dy=%s"
          % (etiqueta, grupo_n, len(glifos), [(g[0], g[1]) for g in glifos],
             [g[2] for g in glifos]))
    return glifos


# ---------------------------------------------------------------------------
# Avances y centrado: TODO medido de las tres cadenas conocidas.
#   * Valor IZQUIERDO: empieza en la col 12 y los digitos se encadenan con su
#     avance propio (3 y 4 -> 14, 1 -> 12: proporcional, no monoespaciado).
#   * El '/' va tras el ultimo digito izquierdo con la cadena (0, espacio, /)
#     = 18, medida en las tres cadenas.  Cualquier otro digito antes del '/'
#     (p. ej. la '5' de una izquierda "15") NO se ha observado en 40 s de
#     probe: av_slash=-1 y el render FALLA a proposito (el caller cae a la
#     fuente de Godot; no se inventa la posicion).
#   * Valor DERECHO: CENTRADO en una columna fija.  Medido: "0" (ancho 12)
#     -> x0=67=73-6 ; "15" (ancho 12+11=23) -> x0=62=73-11 (floor de la
#     mitad).  ancho del bloque = avances de los digitos menos el ultimo,
#     mas el ancho de tinta del ultimo.
#   * Round-trip EXACTO obligatorio sobre los tres strings; si algo no casa,
#     se aborta (no se inventa metrica).
# ---------------------------------------------------------------------------
def medir_avances(strings_obs):
    visibles = {s: [c for c in s if c != " "] for s, _ in strings_obs}
    cajas_de = {s: cajas for s, cajas in strings_obs}
    avdig = {}
    avslash = {}
    centros = {}
    for s, _ in strings_obs:
        vis = visibles[s]
        cajas = cajas_de[s]
        print("  %r x0=%s" % (s, [c[0] for c in cajas]))
        for k in range(len(vis) - 1):
            if "/" in (vis[k], vis[k + 1]):
                continue
            d = cajas[k + 1][0] - cajas[k][0]
            if vis[k] in avdig and avdig[vis[k]] != d:
                print("FALLO: avance de %r inconsistente: %d vs %d"
                      % (vis[k], avdig[vis[k]], d))
                return None
            avdig[vis[k]] = d
        if "/" in vis:
            k = vis.index("/")
            assert vis[k - 1] == "0", "antes del '/' hay un digito no medible"
            d = cajas[k][0] - cajas[k - 1][0]
            if "0" in avslash and avslash["0"] != d:
                print("FALLO: cadena 0->'/' inconsistente")
                return None
            avslash["0"] = d
            ancho_der = cajas[-1][1] - cajas[k + 1][0] + 1
            centros[s] = cajas[k + 1][0] + ancho_der // 2
    print("avances digito->digito:", avdig)
    print("cadena 0->'/' (espacio plegado):", avslash)
    print("centro del bloque derecho (abs):", centros)
    if len(set(centros.values())) != 1:
        print("FALLO: el bloque derecho no se centra en una columna fija")
        return None
    centro = list(centros.values())[0]
    # round-trip: reconstruir las tres cadenas como lo hara el GDScript
    for s, cajas in strings_obs:
        vis = visibles[s]
        ks = vis.index("/")
        x = 12
        pos = []
        for k in range(ks + 1):
            pos.append(x)
            if k < ks:
                if vis[k + 1] == "/":
                    x += avslash[vis[k]]
                else:
                    x += avdig[vis[k]]
        der = vis[ks + 1:]
        ancho = 0
        for j in range(len(der) - 1):
            ancho += avdig[der[j]]
        ancho += cajas[-1][1] - cajas[-1][0] + 1
        x = centro - ancho // 2
        for j, ch in enumerate(der):
            pos.append(x)
            if j < len(der) - 1:
                x += avdig[ch]
        medido = [c[0] for c in cajas]
        if pos != medido:
            print("FALLO RT %r predicho=%s medido=%s" % (s, pos, medido))
            return None
        print("  RT %r exacto: %s" % (s, pos))
    return {"avdig": avdig, "avslash": avslash, "centro": centro}


# ---------------------------------------------------------------------------
# Subrayada
# ---------------------------------------------------------------------------
def medir_subrayada(n):
    img = cargar(n)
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
        img = cargar(n)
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
def generar_gd(glifos, med, sub):
    L = []
    L.append("# hud_fuente.gd - GENERADO por romtools/exporta_fuente_hud.py")
    L.append("# NO EDITAR A MANO: se regenera votando m7probe (los tres")
    L.append("# strings conocidos: t00150 '30 / 0', t00750 '40 / 0',")
    L.append("# t01220 '40 / 15').  Colores: blanco (231,231,231) con")
    L.append("# sombra (41,0,0), texto en filas 7..21 col inicio 12.")
    L.append("extends RefCounted")
    L.append("")
    L.append("const BLANCO := Color8(231, 231, 231)")
    L.append("const SOMBRA := Color8(41, 0, 0)")
    L.append("const TEXTO_X := 12")
    L.append("const TEXTO_Y := 7")
    L.append("const CENTRO_DER := %d  # columna medida del centro del valor"
             % med["centro"])
    L.append("# derecho (\"0\" -> x0=67, \"15\" -> x0=62)")
    L.append("")
    L.append("# subrayada FIJA: filas 23..27, identica en t00150/t00750/")
    L.append("# t01220 (no depende del texto).  [fila, x0, x1, color]")
    L.append("const SUBRAYADA := [")
    for y, x0, x1, col in sub:
        rgb = COLS_GD[col]
        L.append("\t[%d, %d, %d, Color8(%d, %d, %d)],"
                 % (y, x0, x1, rgb[0], rgb[1], rgb[2]))
    L.append("]")
    L.append("")
    L.append("# GLIFOS[ch]: av = avance digito->digito medido (-1 = sin")
    L.append("# medir: el render falla y se cae a Godot), av_slash = avance")
    L.append("# al '/' con el espacio plegado (solo medido desde '0'),")
    L.append("# dy = fila relativa al borde superior del texto, w, h,")
    L.append("# px = w*h con 0=vacio, 1=blanco, 2=sombra, de arriba abajo.")
    L.append("const GLIFOS := {")
    for ch in sorted(glifos.keys()):
        g = glifos[ch]
        px = ",".join(str(v) for v in g["px"])
        clave = '\\"' if ch == '"' else ch
        L.append('\t"%s": {"av": %d, "av_slash": %d, "dy": %d, "w": %d, "h": %d, "px": [%s]},'
                 % (clave, med["avdig"].get(ch, -1), med["avslash"].get(ch, -1),
                    g["dy"], g["w"], g["h"], px))
    L.append("}")
    L.append("")
    L.append("")
    L.append("## Ancho de un numero para centrarlo: suma de avances de los")
    L.append("## digitos menos el ultimo, mas el ancho de tinta del ultimo.")
    L.append("## -1 si falta un glifo o hay que usar un avance sin medir.")
    L.append("static func ancho_num(txt: String) -> int:")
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
    L.append("## Dibuja una cadena encadenando avances desde x.  Si el")
    L.append("## siguiente visible es '/' usa av_slash (medido solo desde")
    L.append("## '0').  Devuelve false (y no dibuja NADA) si falta un glifo")
    L.append("## o hay que usar un avance sin medir: el caller cae a Godot.")
    L.append("static func pinta_izq(cd: CanvasItem, x: int, y: int, txt: String) -> bool:")
    L.append("\tvar vis := []")
    L.append("\tfor ch in txt:")
    L.append("\t\tif ch != \" \":")
    L.append("\t\t\tvis.append(ch)")
    L.append("\tif vis.is_empty():")
    L.append("\t\treturn false")
    L.append("\tvar pos := []")
    L.append("\tvar cx := x")
    L.append("\tfor i in vis.size():")
    L.append("\t\tif not GLIFOS.has(vis[i]):")
    L.append("\t\t\treturn false")
    L.append("\t\tvar g: Dictionary = GLIFOS[vis[i]]")
    L.append("\t\tpos.append(cx)")
    L.append("\t\tif i < vis.size() - 1:")
    L.append("\t\t\tvar sig: String = vis[i + 1]")
    L.append("\t\t\tvar av: int = g[\"av_slash\"] if sig == \"/\" else g[\"av\"]")
    L.append("\t\t\tif av < 0:")
    L.append("\t\t\t\treturn false")
    L.append("\t\t\tcx += av")
    L.append("\tfor i in vis.size():")
    L.append("\t\t_pinta_glifo(cd, int(pos[i]), y, vis[i])")
    L.append("\treturn true")
    L.append("")
    L.append("")
    L.append("## Dibuja un numero centrado en la columna `centro` (medido: el")
    L.append("## valor derecho del marcador se centra, no se encadena).")
    L.append("static func pinta_num(cd: CanvasItem, centro: int, y: int, txt: String) -> bool:")
    L.append("\tvar a := ancho_num(txt)")
    L.append("\tif a < 0:")
    L.append("\t\treturn false")
    L.append("\t# a >> 1 = floor(a/2), igual que el entero del ROM")
    L.append("\treturn pinta_izq(cd, centro - (a >> 1), y, txt)")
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
    SALIDA.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("escrito:", SALIDA)


if __name__ == "__main__":
    print("=== Fase 1: grupos del marcador ===")
    grupos = grupos_marcador()
    etiqueta_de = {}
    for firma, frames in grupos.items():
        conocidos = [CONOCIDOS[n] for n in frames if n in CONOCIDOS]
        if conocidos:
            if len(set(conocidos)) > 1:
                print("FALLO: grupo con dos strings conocidos distintos:",
                      set(conocidos))
                raise SystemExit(1)
            etiqueta_de[firma] = conocidos[0]
    orden = sorted(grupos.items(), key=lambda kv: -len(kv[1]))

    glifos = {}
    strings_obs = []

    def procesa(firma, frames, etq):
        vb, vs = votar(frames)
        gs = extraer_glifos(vb, vs, etq, len(frames))
        if not gs or etq == "?":
            return gs
        visibles = [c for c in etq if c != " "]
        if len(visibles) != len(gs):
            print("  FALLO: %r tiene %d visibles y %d glifos"
                  % (etq, len(visibles), len(gs)))
            return gs
        strings_obs.append((etq, [(g[0], g[1]) for g in gs]))
        for ch, g in zip(visibles, gs):
            w = g[1] - g[0] + 1
            h = g[3] - g[2] + 1
            # dy es relativo a la banda (vb ya viene cortado en filas 7..22)
            nuevo = {"w": w, "h": h, "px": g[4], "dy": g[2]}
            if ch in glifos and (glifos[ch]["px"] != g[4]
                                 or glifos[ch]["dy"] != g[2]):
                print("  FALLO: glifo '%s' inconsistente entre strings" % ch)
            glifos[ch] = nuevo
        return gs

    print("=== Fase 2a: grupos CONOCIDOS (etiquetan glifos) ===")
    for firma, frames in orden:
        if etiqueta_de.get(firma) and len(frames) >= 20:
            procesa(firma, frames, etiqueta_de[firma])
    print("=== Fase 2b: resto de grupos (descifrado) ===")
    for firma, frames in orden:
        if firma in etiqueta_de or len(frames) < 20:
            if len(frames) >= 20 and firma not in etiqueta_de:
                print("  grupo de %d frames sin etiquetar, se ignora"
                      % len(frames))
            continue
        vb, vs = votar(frames)
        gs = extraer_glifos(vb, vs, "?", len(frames))
        if not gs:
            continue
        cadena, desconocidos = [], []
        for g in gs:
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
        print("  %d frames (t%05d..t%05d) descifrado=%r desconocidos=%s"
              % (len(frames), frames[0], frames[-1], "".join(cadena),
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
            lienzo.save(OUT / ("desconocido_t%05d.png" % frames[0]))

    if " " not in glifos:
        glifos[" "] = {"w": 0, "h": 0, "px": [], "dy": 0}
    print("=== Fase 3: avances y centrado medidos ===")
    med = medir_avances(strings_obs)
    if med is None:
        raise SystemExit(1)
    print("=== Fase 4: subrayada ===")
    subs = {n: medir_subrayada(n) for n in (150, 750, 1220)}
    for n, sub in subs.items():
        print("  t%05d: %s" % (n, sub))
    if not (subs[150] == subs[750] == subs[1220]):
        print("FALLO: la subrayada cambia entre frames (no es fija)")
        raise SystemExit(1)
    print("=== Fase 5: banda de llamadas ===")
    gl = grupos_llamadas()
    orden2 = sorted(gl.items(), key=lambda kv: -len(kv[1]))
    recortes = []
    for firma, frames in orden2[:12]:
        if len(frames) < 15:
            continue
        vb, vs = votar(frames, 172, 197, 256)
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
    print("=== Fase 6: generar hud_fuente.gd ===")
    generar_gd(glifos, med, subs[150])
    print("glifos:", sorted(glifos.keys()))
