#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
menus_assets.py - Genera los assets de los menus del clon a partir de las
capturas reales del ROM (Mesen2/LuaScriptData).

Las pantallas SON capturas del ROM, pixel a pixel. Lo que se separa es el
CURSOR, para poder moverlo por las filas:

  menu (256x224)     cursor = triangulo rosa #FFBDFF (medido, con huecos
                     transparentes entre barra y cuerpo)
  GAME/PLAYER/COURT/SET SELECT (512x448 reales, modo hi-res del SNES)
                     GAME/COURT/SET: cursor = raqueta (3 colores exactos:
                     azul (66,115,189), cuerdas (156,99,66), mango (140,115,99))
                     PLAYER: marcador de 2 estados (A/B) medido por diferencia
                     de capturas; la base spc_menus/003 ya viene SIN marcador.

El hueco del cursor se rellena con cv2.inpaint (TELEA): detras hay fondo
tramado del original (dithering del SNES), asi que un relleno plano dejaria
un agujero. El inpaint reconstruye el tramado.

Verificacion: base + cursor en la fila 0 == captura original (0 px).

Uso:
  python menus_assets.py --medir    # solo imprime medidas
  python menus_assets.py            # genera y verifica
"""
import json
import os
import sys

import cv2
import numpy as np

ROM = r"K:\Documents\Mesen2\LuaScriptData"
PROY = r"K:\Documents\Proyecto predeterminado\smash-tennis-godot"
SALIDA = os.path.join(PROY, "assets", "menu")
TEMP = r"C:\Users\gab3\AppData\Local\Temp\opencode\gameplay"

# colores de la raqueta (RGB), medidos por censo en la zona del cursor
COL_RAQUETA = [(66, 115, 189), (156, 99, 66), (140, 115, 99)]
COL_PINK = (255, 189, 255)

RUTAS = {
    "titulo": os.path.join(ROM, "titul", "titulo.png"),
    "menu": os.path.join(ROM, "spc_navega", "001_f00779.png"),
    "gs": os.path.join(ROM, "spc_menus", "001_f01149.png"),
    "ps": os.path.join(ROM, "spc_menus", "003_f01849.png"),
    "cs": os.path.join(ROM, "spc_menus", "005_f02549.png"),
    "ss": os.path.join(ROM, "spc_menus", "006_f02899.png"),
    "psA": os.path.join(ROM, "spc_navega", "006_f01399.png"),
    "psB": os.path.join(ROM, "spc_navega", "007_f01549.png"),
    # etapa B del menu (tras el primer START): etiqueta "1P" del diagrama
    # pintada de naranja y bloque "2" superpuesto a la barra congelada
    "ps4": os.path.join(ROM, "spc_menus", "004_f02199.png"),
}


def cargar(n):
    im = cv2.imread(RUTAS[n], cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit("no se pudo leer " + RUTAS[n])
    if im.ndim == 3 and im.shape[2] == 4:
        im = cv2.cvtColor(im, cv2.COLOR_BGRA2BGR)
    return im


def mascara_raqueta(im):
    """RGB -> mascara de los 3 colores exactos de la raqueta."""
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    m = np.zeros(rgb.shape[:2], bool)
    for c in COL_RAQUETA:
        m |= np.all(rgb == np.array(c, np.uint8), axis=2)
    return m


def mascara_pink(im):
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    return np.all(rgb == np.array(COL_PINK, np.uint8), axis=2)


def inpaint(im, mask):
    m = (mask.astype(np.uint8)) * 255
    return cv2.inpaint(im, m, 4, cv2.INPAINT_TELEA)


def sprite_sobre(im, base, bbox):
    """Recorta im en bbox; alpha = donde im difiere de base (tras inpaint)."""
    x0, y0, x1, y1 = bbox
    reg = im[y0:y1, x0:x1]
    ref = base[y0:y1, x0:x1]
    a = np.any(reg != ref, axis=2).astype(np.uint8) * 255
    return np.dstack([reg, a])


def bandas_texto(im, x0, x1, fondo, umbral=60, min_alto=6, min_px=3):
    reg = im[:, x0:x1].astype(int)
    d = np.abs(reg - np.array(fondo, int)).sum(axis=2) > umbral
    prof = d.sum(axis=1)
    out = []
    d2 = False
    for y in range(len(prof)):
        if not d2 and prof[y] >= min_px:
            d2 = True
            s = y
        elif d2 and prof[y] < min_px:
            d2 = False
            if y - s >= min_alto:
                out.append((s, y))
    return out


def medir():
    M = {}

    # ---------------- MENU DEL TITULO ----------------
    im = cargar("menu")
    pink = mascara_pink(im)
    ys, xs = np.nonzero(pink)
    tri = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    # filas de texto blanco en el interior del cuadro
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    w = np.all(rgb >= 235, axis=2)
    w[:, :66] = False
    w[:, 214:] = False
    prof = w.sum(axis=1)
    filas = []
    d2 = False
    for y in range(len(prof)):
        if not d2 and prof[y] >= 3:
            d2 = True
            s = y
        elif d2 and prof[y] < 3:
            d2 = False
            if y - s >= 5:
                filas.append((s, y))
    # comprobar que en la zona del cursor no hay mas colores que rosa+bg
    z0, z1 = max(0, tri[1] - 3), min(im.shape[0], tri[3] + 3)
    zona = rgb[z0:z1, max(0, tri[0] - 3):tri[2] + 3]
    cols, cnts = np.unique(zona.reshape(-1, 3), axis=0, return_counts=True)
    raros = [(tuple(int(v) for v in c), int(n))
             for c, n in zip(cols, cnts)
             if not (np.all(c == np.array(COL_PINK))
                     or (int(c[0]) < 60 and int(c[1]) < 60 and int(c[2]) < 130)
                     or (int(c[0]) < 60 and int(c[2]) < 60 and int(c[1]) > 100))]
    print("MENU triangulo bbox", tri, "filas", filas)
    print("  colores raros en la zona del cursor:", raros[:8])
    M["menu"] = {"tri": tri, "filas": filas, "raros": raros}

    # ---------------- SELECTS (512x448) ----------------
    for n in ("gs", "ps", "cs", "ss"):
        im5 = cargar(n)
        fondo = (66, 0, 0)  # BGR del panel
        # filas de la lista: columna de texto (x>112 evita decoracion/agua);
        # se descarta la banda (0,62) = el rotulo superior de la pantalla
        bandas = [b for b in bandas_texto(im5, 112, 300, fondo) if b[0] >= 70]
        print("\n%s filas: %s" % (n, bandas[:12]))
        info = {"fondo": list(fondo), "bandas": bandas}
        if n != "ps":
            m = mascara_raqueta(im5)
            ys, xs = np.nonzero(m)
            bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1,
                    int(ys.max()) + 1)
            print("  raqueta bbox", bbox, "px", int(m.sum()))
            info["cursor"] = bbox
            info["px"] = int(m.sum())
        M[n] = info

    # PLAYER SELECT: columnas de texto (2) y marcadores A/B
    im5 = cargar("ps")
    fondo = (66, 0, 0)
    # columnas: tramos de la fila 0 de la lista; las 2 columnas se separan
    # por el hueco mas ancho de la fila
    a0, b0 = M["ps"]["bandas"][0]
    d = np.abs(im5[a0:b0].astype(int) - np.array(fondo, int)).sum(axis=2) > 60
    cols = np.nonzero(d[:, 60:340].any(axis=0))[0] + 60
    tramos = []
    s = cols[0]
    p = cols[0]
    for c in cols[1:]:
        if c - p > 3:
            tramos.append((int(s), int(p) + 1))
            s = c
        p = c
    tramos.append((int(s), int(p) + 1))
    huecos = [(tramos[i + 1][0] - tramos[i][1], i)
              for i in range(len(tramos) - 1)]
    _, imax = max(huecos)
    col1 = tramos[0][0]
    col2 = tramos[imax + 1][0]
    print("\nps fila0 tramos:", tramos[:8],
          "-> col1 x=%s col2 x=%s (hueco %d)" % (col1, col2,
                                                  tramos[imax + 1][0] - tramos[imax][1]))
    M["ps"]["cols"] = [col1, col2]

    a = cargar("psA")
    b = cargar("psB")
    base = cargar("ps")
    for nom, imx in (("A", a), ("B", b)):
        m = np.any(imx != base, axis=2)
        # limitar a la zona del marcador (izquierda del panel)
        m[:, 100:] = False
        ys, xs = np.nonzero(m)
        bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1,
                int(ys.max()) + 1)
        print("  marcador %s bbox %s px %d" % (nom, bbox, int(m.sum())))
        M["ps"]["marc_" + nom] = bbox

    # Etiqueta "1P" del diagrama: en el base (003) esta APAGADA (negra); el
    # ROM la pinta de naranja al entrar en la seleccion (004/navega006).
    # Es la capa que hace que el diagrama reaccione a la eleccion.
    im4 = cargar("ps4")
    m = np.any(im4 != base, axis=2)
    m[:, :100] = False   # fuera la zona del marcador
    ys, xs = np.nonzero(m)
    lbb = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    print("  etiqueta 1P naranja bbox %s px %d" % (lbb, int(m.sum())))
    M["ps"]["etiqueta"] = lbb
    return M


def generar(M):
    os.makedirs(SALIDA, exist_ok=True)
    med = {}
    verif = []

    # ---------------- titulo (copia exacta) ----------------
    cv2.imwrite(os.path.join(SALIDA, "titulo.png"), cargar("titulo"))

    # ---------------- menu del titulo ----------------
    im = cargar("menu")
    tri = tuple(M["menu"]["tri"])
    filas = M["menu"]["filas"]
    mask = mascara_pink(im)
    base = inpaint(im, mask)
    spr = sprite_sobre(im, base, tri)
    cv2.imwrite(os.path.join(SALIDA, "menu.png"), base)
    cv2.imwrite(os.path.join(SALIDA, "cursor_tri.png"), spr)
    # verificacion: base + tri en fila 0 == original
    r = base.copy()
    reg = r[tri[1]:tri[3], tri[0]:tri[2]]
    m = spr[:, :, 3] > 0
    reg[m] = spr[:, :, :3][m]
    r[tri[1]:tri[3], tri[0]:tri[2]] = reg
    d = int(np.sum(np.any(r != im, axis=2)))
    verif.append(("menu fila0", d))
    med["menu"] = {"tri": list(tri), "filas": [list(f) for f in filas],
                   "verify_fila0": d}

    # ---------------- selects ----------------
    nombres = {"gs": "gameselect", "ps": "playerselect",
               "cs": "courtselect", "ss": "setselect"}
    for n, nom in nombres.items():
        im5 = cargar(n)
        info = M[n]
        bandas = info["bandas"]
        if n == "ps":
            base = im5.copy()   # spc_menus/003 ya esta SIN marcador
            cv2.imwrite(os.path.join(SALIDA, nom + "_base.png"), base)

            # Etiqueta "1P" del diagrama como capa aparte: el base (003) la
            # trae APAGADA (negra) y el ROM la enciende de naranja al entrar
            # en la seleccion (medido en 004/navega006).
            im4 = cargar("ps4")
            lbb = tuple(info["etiqueta"])
            setiq = sprite_sobre(im4, base, lbb)
            cv2.imwrite(os.path.join(SALIDA, "playerselect_1p.png"), setiq)

            sprite = {}
            for est in ("A", "B"):
                bbox = tuple(info["marc_" + est])
                imx = cargar("psA" if est == "A" else "psB")
                s = sprite_sobre(imx, base, bbox)
                if est == "B":
                    # EL SOLAPAMIENTO DEL ROM: en etapa B la barra "1" de 1P
                    # queda CONGELADA debajo del bloque "2", y de ella asoman
                    # 16 px naranja por las ventanas del bloque (medido en
                    # navega007/menus004). Esos px los pinta la BARRA, no el
                    # bloque: si se queman en el sprite del "2", el bloque
                    # arrastra pedazos del "1" en cualquier fila donde se
                    # dibuje. Se apartan aqui y la barra se dibuja aparte.
                    barra = np.all(s[:, :, :3]
                                   == np.array([0, 99, 255], np.uint8),
                                   axis=2)
                    print("  bloque B: %d px naranja de la barra apartados"
                          % int(barra.sum()))
                    s[:, :, 3][barra] = 0
                cv2.imwrite(os.path.join(SALIDA, "cursor_ps_%s.png" % est), s)
                sprite[est] = bbox

            # Verificacion de recomposicion completa (0 px = perfecto):
            #   etapa A: base + etiqueta + barra      == navega006
            #   etapa B: base + etiqueta + barra + 2  == menus004
            def componer():
                rr = base.copy()
                for ruta, bb in ((nom + "_1p.png", lbb),
                                 ("cursor_ps_A.png", tuple(sprite["A"]))):
                    sp = cv2.imread(os.path.join(SALIDA, ruta),
                                    cv2.IMREAD_UNCHANGED)
                    mm = sp[:, :, 3] > 0
                    reg = rr[bb[1]:bb[3], bb[0]:bb[2]]
                    reg[mm] = sp[:, :, :3][mm]
                    rr[bb[1]:bb[3], bb[0]:bb[2]] = reg
                return rr

            rA = componer()
            dA = int(np.sum(np.any(rA != cargar("psA"), axis=2)))
            bb = tuple(sprite["B"])
            reg = rA[bb[1]:bb[3], bb[0]:bb[2]]
            sB = cv2.imread(os.path.join(SALIDA, "cursor_ps_B.png"),
                            cv2.IMREAD_UNCHANGED)
            mm = sB[:, :, 3] > 0
            reg[mm] = sB[:, :, :3][mm]
            rA[bb[1]:bb[3], bb[0]:bb[2]] = reg
            dB = int(np.sum(np.any(rA != im4, axis=2)))
            verif.append((nom + " etapaA recomposicion", dA))
            verif.append((nom + " etapaB recomposicion", dB))
            med[nom] = {"fondo": info["fondo"],
                        "filas": [list(f) for f in bandas],
                        "cols": [int(c) for c in info["cols"]],
                        "cursor_A": list(sprite["A"]),
                        "cursor_B": list(sprite["B"]),
                        "etiqueta_1p": list(lbb),
                        "verify": dA}
            continue

        # gs/cs/ss: raqueta
        bbox = tuple(info["cursor"])
        mask = mascara_raqueta(im5)
        base = inpaint(im5, mask)
        spr = sprite_sobre(im5, base, bbox)
        cv2.imwrite(os.path.join(SALIDA, nom + "_base.png"), base)
        cv2.imwrite(os.path.join(SALIDA, "cursor_%s.png" % nom), spr)
        r = base.copy()
        reg = r[bbox[1]:bbox[3], bbox[0]:bbox[2]]
        m = spr[:, :, 3] > 0
        reg[m] = spr[:, :, :3][m]
        r[bbox[1]:bbox[3], bbox[0]:bbox[2]] = reg
        d = int(np.sum(np.any(r != im5, axis=2)))
        verif.append((nom + " fila0", d))
        med[nom] = {"fondo": info["fondo"],
                    "filas": [list(f) for f in bandas],
                    "cursor": list(bbox), "verify_fila0": d}

    # ---------------- previews ----------------
    for nom in ("gameselect", "playerselect", "courtselect", "setselect"):
        base = cv2.imread(os.path.join(SALIDA, nom + "_base.png"))
        info = med[nom]
        if "cursor_A" in info:
            ruta = os.path.join(SALIDA, "cursor_ps_A.png")
            cx, cy = info["cursor_A"][0], info["cursor_A"][1]
        else:
            ruta = os.path.join(SALIDA, "cursor_%s.png" % nom)
            cx, cy = info["cursor"][0], info["cursor"][1]
        s = cv2.imread(ruta, cv2.IMREAD_UNCHANGED)
        vis = base.copy()
        filas = info["filas"]
        y0base = filas[0][0]
        for i in (0, len(filas) - 1):
            dy = filas[i][0] - y0base
            yy = cy + dy
            if yy + s.shape[0] > vis.shape[0]:
                continue
            reg = vis[yy:yy + s.shape[0], cx:cx + s.shape[1]]
            m = s[:, :, 3] > 0
            reg[m] = s[:, :, :3][m]
            vis[yy:yy + s.shape[0], cx:cx + s.shape[1]] = reg
        cv2.imwrite(os.path.join(TEMP, "prev_%s.png" % nom), vis)

    # menu preview: cursor en la ultima fila
    base = cv2.imread(os.path.join(SALIDA, "menu.png"))
    s = cv2.imread(os.path.join(SALIDA, "cursor_tri.png"), cv2.IMREAD_UNCHANGED)
    vis = base.copy()
    tri = med["menu"]["tri"]
    f0 = med["menu"]["filas"][0][0]
    for i in range(len(med["menu"]["filas"])):
        dy = med["menu"]["filas"][i][0] - f0
        reg = vis[tri[1] + dy:tri[3] + dy, tri[0]:tri[2]]
        m = s[:, :, 3] > 0
        reg[m] = s[:, :, :3][m]
        vis[tri[1] + dy:tri[3] + dy, tri[0]:tri[2]] = reg
    cv2.imwrite(os.path.join(TEMP, "prev_menu.png"), vis)

    print("\n== VERIFICACIONES (0 px = perfecto) ==")
    for nom, d in verif:
        print("  %-22s %d px" % (nom, d))

    with open(os.path.join(SALIDA, "medidas.json"), "w", encoding="utf-8") as f:
        json.dump(med, f, ensure_ascii=False, indent=1)
    print("assets en", SALIDA)
    print("previews en", TEMP)


def main():
    M = medir()
    if "--medir" not in sys.argv:
        generar(M)


if __name__ == "__main__":
    main()
