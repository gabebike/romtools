#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Corta cada wav en los trozos que SUENAN y agrupa esos trozos, no los wavs.

POR QUE EXISTE ESTE FICHERO
============================
spc_clasifica.py mide la huella de un wav ENTERO. Con la musica de partida
medida en HALLAZGOS 11.8 eso no sirve: 43 de los 56 wavs son silencio puro y
los otros 13 tienen entre 1 y 3 segundos de sonido sobre 33.  La huella de
33 segundos en los que 31 estan en negro da lo mismo para todos, y las 13
pistas sonoras salen agrupadas en UN solo grupo aunque sean efectos distintos
(un saque, un golpe y un punto no se parecen en nada).

La solucion es no mirar el wav entero: buscar los segundos con energia por
encima de DB_SILENCIO, juntar los seguidos en trozos, recortar los silencios
de al lado y comparar SOLO esos trozos.  Ademas se queda con el instante en
que empieza cada trozo, que es lo que permite cruzarlo con el diario del
emulador y saber en que momento del partido suena.

QUE NO TOCA
===========
No inventa nombres de pista (queda para cuando se decida que es cada cosa) y
no mide nada que no se pueda medir con la stdlib: todo es wave + math.

USO
===
    python spc_segmenta.py [carpeta] [umbral]

Sale con 1 si hay wavs que no se pueden leer o que no tienen NINGUN trozo
sonoro (para que un wav vacio no se cuele en la entrega).
"""

import math
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spc_clasifica import DB_SILENCIO, distancia, huella  # noqa: E402

# Debajo de este nivel el segundo cuenta como silencio
DB_CORTE = DB_SILENCIO            # -70 dBFS
# Dos trozos seguidos se juntan si el hueco entre ellos no pasa de esto
HUECO_UNIR_S = 0.4
# Y se recortan los silencios de los bordes con este margen
MARGEN_S = 0.05


def leer_mono(path: Path):
    """(mono, sr) en muestras con signo de 16 bits."""
    with wave.open(str(path), "rb") as w:
        n = w.getnframes()
        crudo = w.readframes(n)
        sr = w.getframerate()
        ch = w.getnchannels()
        ancho = w.getsampwidth()
    if ancho != 2:
        raise ValueError(f"{path.name}: ancho de muestra {ancho}, no 2")
    muestras = [int.from_bytes(crudo[i:i + 2], "little", signed=True)
                for i in range(0, len(crudo), 2)]
    if ch == 2:
        return [(a + b) // 2 for a, b in zip(muestras[0::2], muestras[1::2])], sr
    return muestras, sr


def dbfs_rms(trozo) -> float:
    if not trozo:
        return float("-inf")
    s = sum(v * v for v in trozo) / len(trozo)
    if s <= 0:
        return float("-inf")
    return 20.0 * math.log10(math.sqrt(s) / 32768.0)


def trozos_sonoros(mono, sr) -> list:
    """[[inicio_s, fin_s, db_pico], ...] solo donde hay energia."""
    paso = max(1, sr // 10)          # ventanas de 0,1 s
    activos = []
    for i in range(0, len(mono), paso):
        trozo = mono[i:i + paso]
        if not trozo:
            break
        if dbfs_rms(trozo) > DB_CORTE:
            activos.append(i)
    if not activos:
        return []

    # agrupar indices de 0,1 s separados por menos de HUECO_UNIR_S
    grupos = [[activos[0]]]
    hueco = int(HUECO_UNIR_S * sr)
    for idx in activos[1:]:
        if idx - grupos[-1][-1] <= hueco:
            grupos[-1].append(idx)
        else:
            grupos.append([idx])

    margen = int(MARGEN_S * sr)
    out = []
    for g in grupos:
        ini = max(0, g[0] - margen)
        fin = min(len(mono), g[-1] + paso + margen)
        trozo = mono[ini:fin]
        if len(trozo) < 16:
            continue
        out.append([ini / sr, fin / sr, dbfs_rms(trozo), trozo])
    return out


def main() -> int:
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        r"C:\Users\gab3\AppData\Local\Temp\opencode\audio_prueba\wav")
    umbral = float(sys.argv[2]) if len(sys.argv) > 2 else 0.10

    if not carpeta.is_dir():
        print(f"no existe {carpeta}")
        return 1
    wavs = sorted(carpeta.glob("*.wav"))
    if not wavs:
        print(f"no hay .wav en {carpeta}")
        return 1

    print(f"segmentando {len(wavs)} wavs de {carpeta}\n")

    trozos = []          # {"fichero", "n", "ini", "fin", "db", "huella"}
    vacios = []
    errores = []
    for w in wavs:
        try:
            mono, sr = leer_mono(w)
        except Exception as e:  # noqa: BLE001 - se reporta y se sigue
            errores.append(w.name)
            print(f"  MAL  {w.name}: {e}")
            continue
        ts = trozos_sonoros(mono, sr)
        if not ts:
            vacios.append(w.stem)
            print(f"  {w.stem}: SIN SONIDO")
            continue
        desc = []
        for n, (ini, fin, db, trozo) in enumerate(ts, 1):
            trozos.append({
                "fichero": w.stem, "n": n, "ini": ini, "fin": fin, "db": db,
                "huella": huella(trozo, sr),
            })
            desc.append(f"#{n} {ini:5.1f}-{fin:5.1f}s ({fin - ini:4.1f}s, {db:5.1f} dB)")
        print(f"  {w.stem}: " + "  ".join(desc))

    # agrupar TROZOS, no ficheros
    grupos = []
    for t in trozos:
        puesto = False
        for g in grupos:
            if distancia(g[0]["huella"], t["huella"]) < umbral:
                g.append(t)
                puesto = True
                break
        if not puesto:
            grupos.append([t])

    print(f"\n=== {len(grupos)} TROZOS DISTINTOS (umbral {umbral}) sobre "
          f"{len(trozos)} trozos de {len(wavs) - len(vacios)} wavs ===")
    for i, g in enumerate(sorted(grupos, key=lambda x: -len(x)), 1):
        ref = max(g, key=lambda x: x["db"])
        miembros = ", ".join(f"{t['fichero']}#{t['n']}" for t in g)
        print(f"  {i}. n={len(g)}  mejor {ref['db']:5.1f} dBFS  "
              f"dur {ref['fin'] - ref['ini']:4.1f}s  en {ref['fichero']}#{ref['n']}")
        print(f"     {miembros}")

    print(f"\nwavs sin sonido: {len(vacios)}   errores: {len(errores)}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
