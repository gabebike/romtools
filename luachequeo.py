#!/usr/bin/env python3
"""luachequeo.py - COMPROBAR QUE UN .lua CIERRA LO QUE ABRE, SIN TENER LUA.

Mesen2 carga scripts a mano y no hay interprete de Lua en este maquina, asi
que un parentesis o un `end` de mas solo se ven cuando el script muere dentro
del emulador, con la captura a medias. Esto quita comentarios y cadenas y
cuenta los bloques: si algo no cierra, dice la linea.

No es un analizador de Lua: es una comprobacion de balance para no subir un
script que ni siquiera compila.

Uso:
    python luachequeo.py volcado.lua
    python luachequeo.py arranque.lua volcado.lua
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# abre bloque y cierra
ABRE = {"function", "if", "for", "while", "do", "repeat"}
CIERRA = {"end", "until"}
# `do` suelto cierra el `do` de for/while, no abre: se cuenta solo como abre
# cuando viene tras for/while.  `then` no abre nada (va detras de if/elsif).
PARES = {"if": "end", "function": "end", "for": "end", "while": "end"}


def limpiar(texto: str) -> list[str]:
    """-> lineas con comentarios y cadenas quitadas, una por linea real."""
    salida = []
    en_larga = None          # tipo de la cadena larga --[[ ]] o [[ ]]
    for num, linea in enumerate(texto.splitlines(), 1):
        if en_larga:
            fin = linea.find("]]", en_larga)
            if fin < 0:
                continue
            linea = linea[fin + 2:]
            en_larga = None
        i, n = 0, len(linea)
        fuera = []
        while i < n:
            c = linea[i]
            if c in "\"'":
                comilla = c
                i += 1
                while i < n and linea[i] != comilla:
                    i += 2 if linea[i] == "\\" else 1
                i += 1
                fuera.append(" ")
                continue
            if linea.startswith("--[[", i):
                fin = linea.find("]]", i + 4)
                if fin < 0:
                    en_larga = 4
                    break
                i = fin + 2
                fuera.append(" ")
                continue
            if linea.startswith("[[", i):          # cadena larga sin comentarios
                fin = linea.find("]]", i + 2)
                if fin < 0:
                    break
                i = fin + 2
                fuera.append(" ")
                continue
            if linea.startswith("--", i):
                break
            fuera.append(c)
            i += 1
        salida.append((num, "".join(fuera)))
    return salida


def comprobar(ruta: Path) -> list[str]:
    errores = []
    lineas = limpiar(ruta.read_text(encoding="utf-8", errors="replace"))
    pila: list[tuple[str, int]] = []
    parentesis = corchetes = llaves = 0

    for num, linea in lineas:
        # parentesis de la propia linea
        parentesis += linea.count("(") - linea.count(")")
        corchetes += linea.count("[") - linea.count("]")
        llaves += linea.count("{") - linea.count("}")
        if parentesis < 0:
            errores.append(f"{ruta.name}:{num}  sobra un ')'")
            parentesis = 0
        if corchetes < 0:
            errores.append(f"{ruta.name}:{num}  sobra un ']'")
            corchetes = 0

        # cada entrada es (palabra, linea, espera_su_do)
        for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", linea):
            if tok in ("function", "if", "repeat"):
                pila.append([tok, num, False])
            elif tok in ("for", "while"):
                # el `do` que viene despues pertenece a ESTA sentencia: no abre
                # bloque propio, asi que se marca pendiente en vez de apilar
                pila.append([tok, num, True])
            elif tok == "do":
                if pila and pila[-1][0] in ("for", "while") and pila[-1][2]:
                    pila[-1][2] = False
                else:
                    pila.append(["do", num, False])
            elif tok == "end":
                if not pila:
                    errores.append(f"{ruta.name}:{num}  'end' sin abrir nada")
                else:
                    pila.pop()
            elif tok == "until":
                if not pila:
                    errores.append(f"{ruta.name}:{num}  'until' sin 'repeat'")
                else:
                    pila.pop()

    for tok, num, _ in pila:
        errores.append(f"{ruta.name}:{num}  '{tok}' nunca se cierra con 'end'")
    if parentesis:
        errores.append(f"{ruta.name}: parentesis sin cerrar: {parentesis:+d}")
    if corchetes:
        errores.append(f"{ruta.name}: corchetes sin cerrar: {corchetes:+d}")
    if llaves:
        errores.append(f"{ruta.name}: llaves sin cerrar: {llaves:+d}")
    return errores


def main() -> int:
    rutas = [Path(a) for a in sys.argv[1:]] or [Path("volcado.lua")]
    todo = []
    for ruta in rutas:
        if not ruta.is_file():
            print(f"  no existe {ruta}")
            return 1
        # un .py tiene for/if sin `end`: si se lo pasa uno, este chequeo
        # inventa cientos de fallos y no significa nada.  Mejor negarse.
        if ruta.suffix.lower() != ".lua":
            print(f"  {ruta} NO ES .lua: este chequeo es para scripts de Mesen2, "
                  f"no para Python (para Python ya esta el propio inteprete).")
            return 2
        errs = comprobar(ruta)
        print(f"  {'FALLA' if errs else 'OK   '}  {ruta}")
        for e in errs:
            print(f"          {e}")
        todo += errs
    print(f"\n  {'HAY FALLOS' if todo else 'TODO CUADRA'}")
    return 1 if todo else 0


if __name__ == "__main__":
    sys.exit(main())
