#!/usr/bin/env python3
"""Comprueba que el desensamblado de Ghidra (ghidra-snes) cayo en las mismas
direcciones que ya teniamos medidas con Mesen.

No "arregla" nada: si una direccion conocida no esta cubierta por codigo, la
puerta falla y hay que mirar el import (loader LoROM, version de la extension),
no cambiar la lista.

Hay dos niveles de exito, y la diferencia importa:

    funcion   la direccion es entrada de funcion (JSR/JSL/vector)
    codigo    la direccion cae dentro de una funcion ya desensamblada, pero no
              es su entrada (es una instruccion del medio, p. ej. el STZ que
              escribe la altura)

Ambos cuentan como exito: el objetivo de la puerta es que el desensamblado
haya llegado a la direccion medida.  Solo "AUSENTE" es fallo.

Uso:
    python romtools/ghidra/comprobar.py [carpeta_de_salida]
"""

import csv
import os
import sys

SALIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "salida")

# Direcciones medidas con las sondas de Mesen (HALLAZGOS §23-§33).
ESPERADAS = [
    (0x8188A1, "empaquetador de sprites (JSL de todos los objetos)"),
    (0x8192A2, "integracion 3D del balon (x/y/z de 24 bits)"),
    (0x819239, "gravedad: $1426 -= $0126"),
    (0x8192EB, "escritura de la altura ($1433)"),
    (0x81B439, "impulso del golpe ($7E:0001+X)"),
    (0x81B46F, "escritura de la gravedad del golpe"),
    (0x80AA36, "integracion de objetos ($102A/$102E)"),
    (0x808B9C, "reparto x/y de la velocidad"),
    (0x809496, "efecto que dispara la recarga de gravedad"),
    (0x81996A, "rebote en suelo (§27)"),
    (0x819360, "friccion por superficie (§27)"),
    (0x81B1D3, "apuntado con cruceta (§28)"),
    (0x808B0C, "PRNG oficial de SNES (§31)"),
    (0x81B430, "saque: impulso (§29)"),
    (0x81BB3A, "cadencia del swing (§30)"),
    (0x81A5E8, "sweet spot del impacto (§32)"),
]


def leer(nombre):
    ruta = os.path.join(SALIDA, nombre)
    if not os.path.exists(ruta):
        return None
    with open(ruta, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    funciones = leer("funciones.csv")
    if funciones is None:
        print("FALTA funciones.csv; corre primero romtools/ghidra/importar.ps1")
        return 2
    simbolos = leer("simbolos.csv") or []
    llamadas = leer("llamadas.csv") or []

    entradas = {}
    rangos = []
    for f in funciones:
        try:
            ini = int(f["entrada"], 16)
            tam = int(f["tamano"])
        except (KeyError, ValueError):
            continue
        entradas[ini] = f
        rangos.append((ini, ini + max(tam, 1), f["nombre"]))

    nombres = {}
    for s in simbolos:
        try:
            nombres[int(s["direccion"], 16)] = s["nombre"]
        except (KeyError, ValueError):
            pass

    llamadores = {}
    for c in llamadas:
        try:
            llamadores.setdefault(int(c["hasta"], 16), set()).add(int(c["desde"], 16))
        except (KeyError, ValueError):
            pass

    fallos = 0
    print("direccion  estado   funcion            descripcion")
    print("-" * 88)
    for addr, desc in ESPERADAS:
        fn = entradas.get(addr)
        dentro = None if fn else next((r for r in rangos if r[0] <= addr < r[1]), None)
        if fn:
            estado = "funcion"
            nombre = fn["nombre"]
        elif dentro:
            estado = "codigo"
            nombre = dentro[2]
        else:
            estado = "AUSENTE"
            nombre = nombres.get(addr, "-")
            fallos += 1
        print("%06X     %-8s %-18s %s" % (addr, estado, nombre[:18], desc))
        if fn:
            quien = sorted(llamadores.get(addr, ()))
            print("           %s bytes, llamada por %s" % (
                fn["tamano"],
                ", ".join("%06X" % x for x in quien) or "-"))

    print()
    print("funciones exportadas: %d" % len(entradas))
    print("simbolos exportados : %d" % len(nombres))
    print("llamadas exportadas : %d" % len(llamadas))
    if fallos:
        print("RESULTADO: %d direccion(es) medidas NO estan cubiertas por codigo" % fallos)
        return 1
    print("RESULTADO: todas las direcciones medidas estan cubiertas por codigo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
