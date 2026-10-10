#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recorta el silencio de cada wav y deja SOLO el trozo que suena.

POR QUE EXISTE ESTE FICHERO
============================
Los .spc se vuelcan con spc-converter a 25 segundos (mas 8 de fundido = 33) y
la mayoria de los wavs de partido tienen 1 o 3 segundos de sonido sobre esos
33: entregar el wav entero seria meter 30 segundos de silencio en el juego
por cada efecto de dos segundos.  spc_segmenta.py ya sabe encontrar esos
trozos, pero solo los imprime; este fichero los escribe.

Ademas respeta lo que hay que respetar: el muestreo se queda tal cual
(32000 Hz, que es el del propio SNES, sin remuestrear) y se corta por EL
MISMO indice de muestra en los dos canales, para que no se descuadre el
estereo.

QUE NO TOCA
===========
No inventa nombres de pista y no mete la mano en el audio: solo quita las
muestras por debajo de DB_SILENCIO de los bordes.  Si un wav esta enteramente
en silencio, no escribe nada y lo dice, para que no se cuele un archivo vacio
en assets/audio.

USO
===
    python spc_corta.py [origen] [destino]

por defecto origen:
    ...\\opencode\\audio_prueba\\todos\\wav
destino:
    mismo sitio con sufijo \\cortados

Sale con 1 si hay errores de lectura (no si solo hay wavs en silencio).
"""

import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spc_segmenta import leer_mono, trozos_sonoros  # noqa: E402


def recortar(origen: Path, destino: Path) -> int:
    wavs = sorted(origen.glob("*.wav"))
    if not wavs:
        print(f"no hay .wav en {origen}")
        return 1
    destino.mkdir(parents=True, exist_ok=True)

    errores = 0
    escritos = 0
    silenciosos = 0

    for w in wavs:
        try:
            mono, sr = leer_mono(w)
        except Exception as e:  # noqa: BLE001 - se reporta y se sigue
            errores += 1
            print(f"  MAL  {w.name}: {e}")
            continue

        trozos = trozos_sonoros(mono, sr)
        if not trozos:
            silenciosos += 1
            print(f"  {w.stem}: en silencio, no se escribe")
            continue

        # el trozo mas largo, que es el que trae el sonido de verdad
        ini, fin, db, _ = max(trozos, key=lambda t: t[1] - t[0])

        with wave.open(str(w), "rb") as src:
            params = src.getparams()
            crudo = src.readframes(src.getnframes())

        bpf = params.nchannels * 2          # bytes por muestra (16 bit)
        a = int(ini * sr) * bpf
        b = int(fin * sr) * bpf
        trozo_crudo = crudo[a:b]
        if len(trozo_crudo) < bpf * 16:
            print(f"  {w.stem}: trozo demasiado corto, se salta")
            continue

        sal = destino / w.name
        with wave.open(str(sal), "wb") as dst:
            dst.setparams(params._replace(
                nframes=len(trozo_crudo) // bpf))
            dst.writeframes(trozo_crudo)

        escritos += 1
        dur = (len(trozo_crudo) // bpf) / sr
        print(f"  {w.stem}: {ini:5.1f}-{fin:5.1f}s -> {dur:5.1f}s  "
              f"{db:6.1f} dBFS  {sal.stat().st_size} bytes")

    print(f"\nescritos: {escritos}   en silencio: {silenciosos}   errores: {errores}")
    print(f"destino: {destino}")
    return 1 if errores else 0


def main() -> int:
    base = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\audio_prueba")
    origen = Path(sys.argv[1]) if len(sys.argv) > 1 else base / "todos" / "wav"
    destino = Path(sys.argv[2]) if len(sys.argv) > 2 else origen.parent / "cortados"

    if not origen.is_dir():
        print(f"no existe {origen}")
        return 1
    print(f"recortando {origen}\n")
    return recortar(origen, destino)


if __name__ == "__main__":
    sys.exit(main())
