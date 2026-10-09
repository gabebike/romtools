#!/usr/bin/env python3
"""rea_inventario.py - QUE HERRAMIENTAS TRAE REA, SEGUN SU PROPIO tools/list.

Lee el volcado JSON-RPC que dejo REA al conectarse (serverInfo + tools/list) e
imprime el inventario: cuantas hay, que hace cada una y de que se puedefiar
uno para este proyecto.

POR QUE EXISTE
==============
REA se instalo el 09/10 y la sesion de OpenCode no volvio a cargar el MCP, asi
que las herramientas no se podian llamar desde ahi. Antes de decir nada sobre
lo que hace o no hace hace falta leer SU lista, no suponerla: aqui esta.

Ademas REA tiene dos estados distintos que no se deben mezclar:

    * lo que el servidor dice poder hacer (este fichero, su tools/list);
    * lo que el entorno deja hacer de verdad (`rea doctor`: environment_healthy).

En este maquina lo primero existe y lo segundo no: availableProviders viene
vacio (sin ghidra/ida), Java esta en 1.8 y Ghidra 12.1 exige JDK 21, y el
analizador P0 de Windows solo admite PE x86/x86-64, o sea que UN ROM SNES no
esta a su alcance aunque se instale Ghidra.

Uso:
    python rea_inventario.py                      el volcado por defecto
    python rea_inventario.py otro_volcado.txt
    python rea_inventario.py --buscar memoria     filtra por texto
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DEFECTO = Path.home() / "AppData/Local/Temp/mcp_hand.txt"


def leer(ruta: Path) -> list:
    """Cada respuesta JSON-RPC es una linea; el fichero empieza con BOM."""
    mensajes = []
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        try:
            mensajes.append(json.loads(linea))
        except json.JSONDecodeError as e:
            print(f"  AVISO: linea no parseable ({e}): {linea[:80]}...")
    return mensajes


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    buscar = ""
    for a in sys.argv[1:]:
        if a.startswith("--buscar"):
            buscar = a.split("=", 1)[1] if "=" in a else ""

    ruta = Path(args[0]) if args else DEFECTO
    if not ruta.is_file():
        print(f"no existe el volcado: {ruta}")
        return 1

    mensajes = leer(ruta)
    print("=" * 72)
    print("  INVENTARIO DE REA, LEIDO DE SU PROPIO tools/list")
    print("=" * 72)
    print(f"  volcado: {ruta}  ({ruta.stat().st_size} B)")
    print(f"  respuestas JSON-RPC: {len(mensajes)}")

    tools = []
    for m in mensajes:
        res = m.get("result") or {}
        info = res.get("serverInfo")
        if info:
            print(f"  serverInfo: {info.get('name')} {info.get('version')}")
            inst = res.get("instructions", "")
            if inst:
                print(f"  instructions: {inst[:200]}...")
        if "tools" in res:
            tools = res["tools"]
    print(f"  herramientas anunciadas: {len(tools)}")
    print()

    if buscar:
        claves = buscar.lower().split()
        tools = [t for t in tools
                 if all(k in (t.get("name", "") + t.get("description", "")).lower()
                        for k in claves)]
        print(f"  filtrado por {buscar!r}: {len(tools)} herramientas")
        print()

    # por prefijo, que es como REA agrupa sus dominios
    grupos: dict[str, list] = {}
    for t in tools:
        nom = t.get("name", "?")
        pref = nom.split("_", 1)[0] if "_" in nom else "(sin prefijo)"
        grupos.setdefault(pref, []).append(t)

    for pref in sorted(grupos):
        lista = grupos[pref]
        print(f"  --- {pref}  ({len(lista)}) ---")
        for t in sorted(lista, key=lambda x: x.get("name", "")):
            desc = " ".join(t.get("description", "").split())
            print(f"    {t.get('name', '?'):34s} {desc[:110]}")
        print()

    # lo que importa aqui: sirve o no sirve para un ROM SNES
    print("=" * 72)
    print("  PARA ESTE PROYECTO (ROM SNES de 1 MiB, no es un PE)")
    print("=" * 72)
    utiles = [t.get("name", "") for t in tools
              if any(k in t.get("name", "") + t.get("description", "").lower()
                     for k in ("memory", "memoria", "document", "page",
                               "browser", "runtime", "script", "note"))]
    print(f"  Herramientas que NO necesitan analizador de binarios "
          f"({len(utiles)}):")
    for n in sorted(utiles):
        print(f"    {n}")
    print()
    print("  Las de binarios nativos (disassemble/decompile/analyze) son las")
    print("  que requieren provider, y `rea doctor` da environment_healthy=False")
    print("  con availableProviders=[]: no hay ghidra ni ida instalados, y aun")
    print("  asi el P0 de Windows solo admite PE x86/x86-64, no un ROM SNES.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
