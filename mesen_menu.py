"""
mesen_menu.py - ABRIR LA VENTANA DE SCRIPT DE MESEN2, MEDIENDO EL MENU CADA VEZ.

POR QUE ESTE SCRIPT, Y NO EL ANTERIOR
=====================================
mesen_ui.py abre el menu Debug con un clic y luego hace clic en el item que sea,
usando offsets FIJOS de las filas. Eso ha fallado porque:

  - la ventana de Mesen2 cambia de posicion entre ejecuciones
  - las filas del menu se mueven 6-8 px, y los items estan cada 20 px, con lo
    que 6 px es suficiente para fallar de un item al vecino
  - un clic que abre el Watch Window en vez del Script Window se lee como
    "no ha pasado nada", que es lo que mas tiempo ha costado diagnosticar

ASI QUE ESTE MIDE. En cada ejecucion:
    1. clic en Debug, con la posicion que de UIAutomation
    2. una captura, y se busca donde esta la fila "Script Window" de verdad,
       mirando los pixeles del menu, no un numero guardado de otra vez
    3. clic en esa fila

COMO SE BUSCA LA FILA SIN LEER TEXTO
====================================
Delante de cada item hay un ICONO, y los iconos del menu Debug son todos
distintos. Pero hay algo mas facil: el ancho de la columna de texto empieza en
la misma x para todos los items, y la separacion entre filas es constante.

La forma robusta es medir el ALTO del menu y dividirlo. El menu Debug tiene 17
items con separadores, y en las capturas medidas va de y+35 a y+35+378. La fila
que buscamos es la decimoquinta, o sea a 328 del borde.

PERO ESO ES JUSTO LO QUE FALLA
------------------------------
Asi que en vez de proactively asumir el alto, este script hace lo contrario:
mide el borde INFERIOR del menu en la captura (es donde el menu se acaba y se ve
la pantalla de juego), y situa la fila proporcionalmente:

    fila = borde_inferior - 378 + 328

Y si el menu abierto no aparece en la captura, dice que no ha abierto en vez de
seguir adelante a ciegas.

LA TECLA QUE SI VA A FUNCIONAR
==============================
Cuando el menu esta ABIERTO, se prueban tambien las flechas: si el menu abierto
acepta navegacion por teclado, entonces se puede ir bajando hasta el item
deseado sin坐标 en absoluto, que es lo que hay que hacer. El menu esta abierto,
asi que las flechas deberian funcionar aunque el menu desplegable no se exponga
a accesibilidad.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import mesen_ui as M  # noqa: E402

user32 = ctypes.windll.user32

# El menu Debug, en orden, con el indice 0 Based
ORDEN = [
    "Debugger", "SPC Debugger", "Event Viewer", "Memory Viewer",
    "Register Viewer", "Trace Logger", "Tilemap Viewer", "Tile Viewer",
    "Sprite Viewer", "Palette Viewer", "Assembler", "Debug Log",
    "Memory Search", "Profiler", "Script Window", "Watch Window", "Settings",
]
INDICE_SCRIPT = ORDEN.index("Script Window")      # 14
ALTURA_MENU = 378                                 # del borde al ultimo item


def ventana_script():
    res = {}

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        if user32.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, b, 256)
            if b.value.startswith("Script Window"):
                r = wt.RECT()
                user32.GetWindowRect(h, ctypes.byref(r))
                res.update(h=h, t=b.value, r=(r.left, r.top, r.right, r.bottom))
                return False
        return True

    user32.EnumWindows(cb, 0)
    return res or None


def limites_del_menu(im, x_menu):
    """El alto REAL del menu desplegado, midiendo los pixeles.

    El menu es una superficie CLARA sobre la pantalla del juego, que es oscura.
    Asi que en una columna que pase por el menu, las filas claras son el menu y
    las oscuras son el juego de debajo. Con eso se mide donde empieza y donde
    acaba, sin suponer nada.

    Ojo con el criterio: no vale con "mas claro que la media", porque el menu
    tiene separadores y filas de icono que no son claros. Se busca el TRAMO
    CONTINUO de filas claras mas largo, que es el panel del menu entero.
    """
    px = im.load()
    y_ini = min(1020, max(0, x_menu[1]))
    y_fin = min(1050, x_menu[1] + 460)
    claras = []
    for y in range(y_ini, y_fin):
        claras.append(sum(px[x_menu[0], y]) > 480)
    mejor = (0, 0, 0)
    i = 0
    while i < len(claras):
        if not claras[i]:
            i += 1
            continue
        j = i
        while j < len(claras) and claras[j]:
            j += 1
        if j - i > mejor[0]:
            mejor = (j - i, y_ini + i, y_ini + j - 1)
        i = j
    largo, a, b = mejor
    if largo < 60:
        return None
    return a, b


def abrir_con_flechas(indice: int) -> bool:
    """Abre el menu y baja con flechas hasta el item.

    Si el menu abierto acepta teclado, esto no depende de donde este la ventana
    en absoluto.
    """
    vs = M.ventanas()
    if not vs:
        return False
    h = vs[0][0]
    M.traer(h)
    items = M.barra()
    dbg = next((i for i in items if i[0] == "Debug"), None) or ("Debug", 482, 252)
    print(f"  Debug en ({dbg[1]},{dbg[2]})")
    M.clic(dbg[1], dbg[2])
    time.sleep(1.0)
    print(f"  menu abierto, bajo {indice} filas con la flecha")
    for _ in range(indice):
        M.combo(False, "DOWN")
    M.combo(False, "ENTER")
    time.sleep(1.8)
    return ventana_script() is not None


def abrir_mediendo(nombre: str) -> bool:
    """Abre el menu y hace clic en el item, midiendo el alto del menu."""
    vs = M.ventanas()
    if not vs:
        print("  no hay ventana de Mesen2")
        return False
    h = vs[0][0]
    if vs[0][2][0] < -1000:
        user32.ShowWindow(h, 9)
        time.sleep(1.0)
        vs = M.ventanas()
    M.traer(h)
    x0, y0 = vs[0][2][0], vs[0][2][1]

    items = M.barra()
    dbg = next((i for i in items if i[0] == "Debug"), None)
    if dbg:
        print(f"  Debug por Automation, en ({dbg[1]},{dbg[2]})")
    else:
        dbg = ("Debug", x0 + 274, y0 + 44)
        print(f"  UIAutomation vacio, uso la medida relativa: {dbg[1:]}")

    M.clic(dbg[1], dbg[2])
    time.sleep(1.1)
    im = M.captura("mn_abierto.png")

    # se mide el panel del menu por varias columnas, y se promedian: si una
    # columna cae en un separador o en un hueco, las otras siguen valiendo
    tops, bots = [], []
    for dx in (40, 60, 80, 100, 120):
        r = limites_del_menu(im, (dbg[1] + dx, dbg[2]))
        if r:
            tops.append(r[0])
            bots.append(r[1])
    if not tops:
        print("  el menu NO se ha abierto (no hay ningun panel claro)")
        return False
    y_top = sum(tops) // len(tops)
    y_bot = sum(bots) // len(bots)
    alto = y_bot - y_top
    print(f"  el menu va de y={y_top} a y={y_bot}, alto {alto} px "
          f"(medido en {len(tops)} columnas, esperado ~{ALTURA_MENU})")

    # el item, proporcional al alto REAL de este menu
    idx = ORDEN.index(nombre)
    frac = idx / (len(ORDEN) - 1)
    y_item = y_top + int(alto * frac)
    x_item = dbg[1] + 60
    print(f"  {nombre}: item {idx} de {len(ORDEN)}, {100.0 * frac:.0f}% del menu "
          f"-> y={y_item}")
    M.clic(x_item, y_item)
    time.sleep(1.8)
    return True


def abrir(nombre: str = "Script Window") -> bool:
    """Las dos vias, con las flechas primero."""
    print("  VIA 1: abrir el menu y bajar con las flechas")
    if abrir_con_flechas(INDICE_SCRIPT):
        sw = ventana_script()
        print(f"    FUEGO: {sw['t']!r}  {sw['r']}")
        return True
    print("    no ha funcionado")
    print("")
    print("  VIA 2: medir el alto del menu y hacer clic")
    if not abrir_mediendo(nombre):
        return False
    sw = ventana_script()
    if sw:
        print(f"    FUEGO: {sw['t']!r}  {sw['r']}")
        return True
    print("    el clic no ha abierto nada")
    return False


if __name__ == "__main__":
    nom = sys.argv[1] if len(sys.argv) > 1 else "Script Window"
    if not abrir(nom):
        sys.exit(1)