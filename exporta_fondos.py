#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""exporta_fondos.py - Exporta la GRADA de cada pista como imagen para Godot.

POR QUE EXISTE ESTE FICHERO
============================
En el original, las filas 0..45 de la pantalla (por encima de la linea de
fondo, fila 46) son la GRADA: cielo, estructuras y PUBLICO.  El clon de
Godot las pinta de un color plano (`colores["out"]`), y medido con
`error_grada.py` eso cuesta 516 px malos en la referencia (el 44 % del
error total).  La grada no se puede describir con una funcion: hay que
dibujarla.

La fuente son las comps de `pista_reconstruye.py` (VRAM + CGRAM del ROM
pintadas con la receta medida; la comp NO lleva jugadores, que son OBJ).
La comp de la pista de la referencia no existia en los dumps de
`spc_pistas` (medido: la paleta de la noche no esta en ninguna de las nueve
CGRAM, y el COURT SELECT solo tiene ocho pistas: RESORT, LODGE, SHRINE,
BEACH, MOUNTAIN, namco GRASS, namco HARD, namco CLAY + WHISTLE-STOP TOUR);
esa pista solo aparece en el partido de atraccion, volcado por
`spc_demo.lua`.

MAPEO MENU -> CLAVE DE GODOT (medido en la captura del COURT SELECT)
====================================================================
    k0 RESORT   -> resort
    k1 LODGE    -> estadio   (el nombre "estadio" es del clon; la pista
                              original se llama LODGE COURT)
    k2 SHRINE   -> templo
    k3 BEACH    -> playa
    k4 MOUNTAIN -> montana
    k5 GRASS    -> cesped
    k6 HARD     -> dura
    k7 CLAY     -> tierra
    (k8 se volvio identico a k4: la novena entrada del menu es el modo
     WHISTLE-STOP TOUR, no una pista)
    demo        -> noche     (la pista azul de la referencia)

TRANSPARENCIA: LA IMAGEN SOLO LLEVA LO QUE EL CLON NO SABE PINTAR
=================================================================
Los pixeles iguales al color plano de fondo quedan TRANSPARENTES, de modo
que debajo sigue pintando el rect plano (+ el tramado, en la noche).  Asi:

  * el cielo de la noche (plano + tramado ya al 100 %) no se toca;
  * el publico y las estructuras, que el plano no tiene, salen de la
    imagen;
  * el alineamiento aguanta con el paneo: la imagen se dibuja con el mismo
    (dx, dy) que la mascara del tramado.

SALIDA: smash-tennis-godot/assets/fondos/fondo_<backdrop>.png, 256x46 RGBA.

LA BANDA DE LA RED
==================
Ademas de la grada se exporta banda_<backdrop>.png, 256x16 RGBA OPACA, con
las filas 103..118 de la comp: la banda de la red entera (cable, damero,
puestos, barras, correa, teal) tal como la pinta el ROM.  El clon la dibuja
EN VEZ de su red procedural en las ocho pistas de exhibicion, por dos motivos
medidos:

  * la red tiene arte propio por pista (los ocho pares de colores de la tabla
    RED de court_view.gd), y LODGE ademas franjas de luz que el color math
    genera mezclando con BG2: 737 px de la banda salian mal en estadio con la
    paleta correcta, y esas franjas no son periodicas (medido: son bloques
    irregulares que viajan CON la pista, BG2 panea con BG1 en el log
    m7scroll.txt);
  * quedan pequenos residuos por pista (pies de teal en resort, gris de
    barras en playa, parches de moteado en x247-249) que la imagen trae
    exactos.

La franja se dibuja con (dx, dy) = (-1, 0) respecto de la camara, porque las
comps estan +1 px en x respecto del frame de la demo (medido: cable x10-245
en exhibicion, x9-244 en la demo) y la geometria del clon es la de la demo.

LA NOCHE NO LLEVA BANDA: su comp existe (spc_demo) pero sus puertas de
render estan calibradas contra orig400 y la red procedural ya da 0 px mal;
se queda en procedural para no tocar lo validado.

USO:
    python exporta_fondos.py            (usa lo que haya en disco)
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

RUTA_PISTAS = Path(r"K:\Documents\Mesen2\LuaScriptData\spc_pistas")
RUTA_DEMO = Path(r"K:\Documents\Mesen2\LuaScriptData\spc_demo")
RUTA_SALIDA = Path(
    r"K:\Documents\Proyecto predeterminado\smash-tennis-godot\assets\fondos")

## k del volcado de spc_pistas -> clave de backdrop de court.gd
MAPEO = {
    0: "resort", 1: "estadio", 2: "templo", 3: "playa",
    4: "montana", 5: "cesped", 6: "dura", 7: "tierra",
}

## El tramado medido solo existe en la noche (COLORES["noche"] en Godot).
## Los pixeles de este color en la grada quedan transparentes: los pinta la
## mascara del tramado, que esta extraida del original y es la fuente 100 %
## fiable del tramado.
TRAMADO = {"noche": (66, 82, 99)}

## Filas de grada: 0..45.  La fila 46 es la primera del cesped lejano
## (y_far = 46 a paneo 0, medido en orig400.png).
FILAS = 46

## Filas de la banda de la red: 103 (cable) a 118 (teal), 16 filas.  Medido
## en orig400.png y verificado en las comps de las ocho pistas de exhibicion.
FILA_RED = (103, 119)


def dom(a: np.ndarray, y0: int, y1: int, n: int = 3):
    """Los n colores dominantes de las filas [y0, y1)."""
    banda = a[y0:y1].reshape(-1, 3)
    cols, cnts = np.unique(banda, axis=0, return_counts=True)
    orden = np.argsort(-cnts)[:n]
    return [(tuple(int(v) for v in cols[i]), int(cnts[i])) for i in orden]


def rgb_a_bgr555(c) -> int:
    r, g, b = c
    return (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)


def cargar(k: int, carpeta: Path):
    """comp + captura del emulador de una pista, o None si no estan."""
    comp = carpeta / f"comp_k{k}.png"
    if not comp.exists():
        return None, None
    a = np.asarray(Image.open(comp).convert("RGB")).astype(int)
    caps = sorted(carpeta.glob(f"k{k}_03_f*.png")) or \
        sorted(carpeta.glob(f"k{k}_0*_f*.png"))
    cap = np.asarray(Image.open(caps[-1]).convert("RGB")).astype(int) \
        if caps else None
    return a, cap


def main() -> int:
    RUTA_SALIDA.mkdir(parents=True, exist_ok=True)
    print("fila 46 = primera de cancha (y_far=46 a paneo 0)\n")
    hechos = []

    def procesa(nombre: str, k: int, carpeta: Path, cap_prefijo: str,
                exportar_banda: bool = False):
        a, cap = cargar(k, carpeta)
        if a is None:
            print(f"{nombre}: SIN comp (comp_k{k}.png no existe), se omite")
            return
        out = dom(a, 0, FILAS, 1)[0][0]
        lejos = dom(a, 60, 115, 1)[0][0]
        dentro = dom(a, 125, 200, 1)[0][0]
        abajo = dom(a, 215, 224, 1)[0][0]
        print(f"{nombre} (k{k}):")
        print(f"    out  (grada 0-45)   {out}")
        print(f"    lejos (60-114)      {lejos}")
        print(f"    dentro (125-199)    {dentro}")
        print(f"    abajo (215-223)     {abajo}")
        print(f"    fila 47-48 (lejos): {dom(a, 47, 49, 2)}")
        print(f"    fila 210-213:       {dom(a, 210, 214, 2)}")

        # --- la imagen de grada, con transparencia donde hay color plano
        transp = {out}
        if nombre in TRAMADO:
            transp.add(TRAMADO[nombre])
        grada = a[0:FILAS].copy()
        mascara = np.zeros(grada.shape[:2], dtype=bool)
        for c in transp:
            mascara |= np.all(grada == np.array(c), axis=2)
        rgba = np.dstack([grada.astype(np.uint8),
                          np.where(mascara, 0, 255).astype(np.uint8)])
        salida = RUTA_SALIDA / f"fondo_{nombre}.png"
        Image.fromarray(rgba, "RGBA").save(salida)
        opacos = int((~mascara).sum())
        print(f"    -> {salida.name}: {opacos}/{grada.size // 3 * 1} px opacos"
              f"  ({100.0 * opacos / mascara.size:.1f} %)")

        # --- LA BANDA DE LA RED, filas 103..118, RGBA opaca (sin transparencia:
        # en esa franja el clon NO pinta nada por su cuenta, pinta la imagen
        # entera).  Solo para las pistas de exhibicion: la noche se queda en
        # red procedural, que ya esta validada a 0 px mal.
        if exportar_banda:
            banda = a[FILA_RED[0]:FILA_RED[1]]
            rgba_b = np.dstack([banda.astype(np.uint8),
                                np.full(banda.shape[:2], 255, np.uint8)])
            salida_b = RUTA_SALIDA / f"banda_{nombre}.png"
            Image.fromarray(rgba_b, "RGBA").save(salida_b)
            print(f"    -> {salida_b.name}: banda {banda.shape[0]} filas"
                  f" x {banda.shape[1]} px, opaca")

        # --- diagnostico contra la captura del emulador (filas 0-45)
        if cap is not None:
            finales = np.where(mascara[:, :, None],
                               np.array(out, dtype=int), grada)
            ec = int(np.count_nonzero(np.any(grada != cap[0:FILAS], axis=2)))
            ef = int(np.count_nonzero(np.any(
                np.array(out, dtype=int) != cap[0:FILAS], axis=2)))
            ei = int(np.count_nonzero(np.any(finales != cap[0:FILAS], axis=2)))
            print(f"    filas 0-45 vs captura: comp {ec} px mal,"
                  f"  plano actual {ef},  con imagen {ei}")
        print()
        hechos.append(nombre)

    for k, nombre in sorted(MAPEO.items()):
        procesa(nombre, k, RUTA_PISTAS, "k", exportar_banda=True)

    # la noche, de spc_demo (si pista_reconstruye ya corrio)
    if (RUTA_DEMO / "comp_k0.png").exists():
        procesa("noche", 0, RUTA_DEMO, "demo")
    else:
        print("noche: SIN comp (ejecuta primero pista_reconstruye.py sobre"
              " spc_demo)")

    print(f"\nFondos exportados: {len(hechos)} -> {RUTA_SALIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
