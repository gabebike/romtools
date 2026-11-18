#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Arregla la cabecera de los .spc que ya ha vuelcado spc_saca.lua.

POR QUE EXISTE ESTE FICHERO
===========================
spc_saca.lua escribio 30 ficheros de 66048 bytes con la RAM, el DSP y los
registros del SPC700 bien leidos, pero con una firma equivocada, y las dos
herramientas de conversion los rechazaron por dos comprobaciones distintas:

  1. spc-converter (loadSpcPlayer.js):
         if (spc.length < 0x10180 || firma[0:27] != 'SNES-SPC700 Sound File Data')
             throw 'Not an SPC file'
     -> solo mira 27 bytes y el tamanio.

  2. spc-tag (spc-id666-tag-editor.js), que es quien lee la etiqueta:
         if (buffer.length >= 66048)
             if (buffer.toString('ascii', 0, 33) != 'SNES-SPC700 Sound File Data v0.30')
                 throw 'Invalid SPC file.'
     -> mira los 33 bytes completos.

La firma buena es la de la wiki del formato
(wiki.superfamicom.org, "SPC and RSN File Format"), que ademas fija el resto
de la cabecera:

    0x00-0x20  33 B  "SNES-SPC700 Sound File Data v0.30"
    0x21-0x22   2 B  26, 26
    0x23        1 B  26 = hay etiqueta ID666, 27 = NO la hay
    0x24        1 B  version menor (30)
    0x25-0x2B        PC, A, X, Y, PSW, SP      <- ya estaban bien
    0x2C-0x2D   2 B  reservado
    0x2E-0xFF        etiqueta ID666            <- la dejamos a 0: sin inventar
    0x100      64 KB RAM de la APU             <- ya estaba bien
    0x10100    128 B  registros DSP            <- ya estaba bien
    0x10180     64 B  sin uso
    0x101C0     64 B  RAM extra ($FFC0-$FFFF)  <- ya estaba bien

POR QUE SE REESCRIBE AQUI Y NO SE REPITE EL VUELCO
==================================================
Dentro de los .spc ya estan las partes caras y ya verificadas: 66048 bytes
exactos y PC/A/X/Y/PSW/SP cuadrando con vuelcos.txt. Cambiar los bytes 0x00-0x24
no toca nada de eso, y sale a 0,1 s en vez de a 65 s.

QUE NO TOCA
===========
El offset 0x23 se pone a 27 ("no hay etiqueta ID666") y 0x2E-0xFF se queda a
cero: no hay titulos, artistas ni duraciones inventados. Los nombres se dan al
convertir a wav.

COMPROBACION (y por que sale con 1 si algo falla)
=================================================
Al final relee cada fichero y comprueba: tamanio 66048, firma de 33 bytes,
marcadores 26/26/27/30 y que el PC del fichero sigue cuadrando con el de
vuelcos.txt, que es la prueba de que no se ha tocado nada de los registros.

USO
===
    python spc_arregla_cabecera.py [carpeta]
por defecto: R:\\Documents\\Mesen2\\LuaScriptData\\spc_saca
"""

import re
import sys
from pathlib import Path

FIRMA = b"SNES-SPC700 Sound File Data v0.30"   # 33 bytes -> offsets 0x00-0x20
TAMANO_ESPERADO = 0x10200                     # 66048
PREFIJO = b"SNES-SPC700 Sound File Data"      # los 27 bytes que mira spc-converter


def pc_de_vuelcos(texto: str) -> dict:
    """numero de vuelco -> PC ($XXXX) que registro spc_saca.lua."""
    pares = {}
    for linea in texto.splitlines():
        m = re.match(r"(\d+)\s+frame=\d+\s+pc=\$([0-9A-Fa-f]+)", linea.strip())
        if m:
            pares[int(m.group(1))] = int(m.group(2), 16)
    return pares


def arreglar(fichero: Path, pcs: dict) -> bool:
    datos = bytearray(fichero.read_bytes())

    if len(datos) != TAMANO_ESPERADO:
        print(f"  MAL  {fichero.name}: {len(datos)} bytes (esperaba {TAMANO_ESPERADO})")
        return False

    antigua = bytes(datos[0:33])

    # 0x00-0x20 firma; 0x21-0x22 = 26,26; 0x23 = 27 (sin ID666); 0x24 = 30.
    # De 0x25 en adelante NO se toca nada: son los registros del SPC700.
    datos[0x00:0x21] = FIRMA
    datos[0x21] = 26
    datos[0x22] = 26
    datos[0x23] = 27
    datos[0x24] = 30

    pc_fichero = datos[0x25] | (datos[0x26] << 8)
    fichero.write_bytes(bytes(datos))

    # comprobacion: releer y validar todo lo prometido
    r = bytearray(fichero.read_bytes())
    numero = int(re.search(r"(\d+)", fichero.stem).group(1))
    ok = (
        len(r) == TAMANO_ESPERADO
        and bytes(r[0:33]) == FIRMA
        and bytes(r[0:27]) == PREFIJO
        and r[0x21] == 26 and r[0x22] == 26 and r[0x23] == 27 and r[0x24] == 30
        and (numero not in pcs or pcs[numero] == pc_fichero)
    )

    marca = "ok " if ok else "MAL"
    print(f"  {marca} {fichero.name}: {len(r)} bytes  PC=${pc_fichero:04X}"
          + (f" (vuelcos.txt dice ${pcs[numero]:04X})" if numero in pcs else "")
          + f"  antes: '{antigua[0:32].decode('latin1')}'")
    return ok


def main() -> int:
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        r"R:\Documents\Mesen2\LuaScriptData\spc_saca")

    if not carpeta.is_dir():
        print(f"no existe la carpeta {carpeta}")
        return 1

    ficheros = sorted(carpeta.glob("*.spc"))
    if not ficheros:
        print(f"no hay .spc en {carpeta}")
        return 1

    pcs = {}
    vuelcos = carpeta / "vuelcos.txt"
    if vuelcos.exists():
        pcs = pc_de_vuelcos(vuelcos.read_text(encoding="utf-8", errors="replace"))
        print(f"vuelcos.txt: {len(pcs)} PC conocidas, para comprobar que no se tocan")
    else:
        print("AVISO: sin vuelcos.txt, no se puede contrastar el PC")

    print(f"arreglando {len(ficheros)} cabeceras en {carpeta}")
    todo_bien = True
    for f in ficheros:
        if not arreglar(f, pcs):
            todo_bien = False

    print("TODO CORRECTO" if todo_bien else "HAY FICHEROS MAL")
    return 0 if todo_bien else 1


if __name__ == "__main__":
    sys.exit(main())
