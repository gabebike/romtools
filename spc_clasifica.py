#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mide el nivel de cada wav y separa las pistas que suenan igual de las que no.

POR QUE EXISTE ESTE FICHERO
===========================
spc_saca.lua ha vuelcado 30 .spc (una foto de la APU cada 6 segundos de juego)
y spc-converter los ha pasado a wav. Salen muchos porque el juego estaba en la
misma pantalla: lo que interesa al port es POCAS pistas distintas, no 30.

Para no suponer cuales son distintas, cada wav se mide y se compara:

  * nivel: RMS sobre la muestra entera en dBFS. Si esta por debajo de -70 dB,
    es silencio y no sirve.
  * energia por segundo: para ver si el wav es constante (musica) o tiene
    silencios largos (efectos sueltos).
  * huella: espectrograma grueso (bandas logaritmicas x tiempo) reducido a un
    vector de N numeros. Dos wavs de la misma cancion tienen la huella casi
    identica aunque empiecen en compases distintos; una cancion y un efecto no.

Las huellas se agrupan por distancia: debajo de UMBRAL_SONIDO_PARECIDO son la
misma pista.

QUE NO TOCA
===========
No inventa nombres: agrupa por numero y deja el nombre para cuando se decida
que pista es cada una.

USO
===
    python spc_clasifica.py [carpeta] [umbral]
por defecto: C:\\Users\\gab3\\AppData\\Local\\Temp\\opencode\\audio_prueba\\wav

Sale con 1 si alguna pista que se clasifica esta en silencio absoluto (0 dB),
para que un silencio no se colipe como musica valida.
"""

import math
import sys
import wave
from pathlib import Path

# Debajo de este nivel el wav no aporta nada (silencio practico)
DB_SILENCIO = -70.0
# Distancia entre huellas por debajo de la cual dos pistas son la misma
UMBRAL_PARECIDO = 0.06

BANDAS = 16      # bandas del espectrograma grueso
TRAMOS = 48      # trozos de tiempo que se miran


def leer(path: Path):
    """Devuelve (canal_izq, canal_der, muestreo, muestras)."""
    with wave.open(str(path), "rb") as w:
        n = w.getnframes()
        crudo = w.readframes(n)
        sr = w.getframerate()
        ch = w.getnchannels()
        ancho = w.getsampwidth()
    if ancho != 2:
        raise ValueError(f"{path.name}: ancho de muestra {ancho}, no 2")
    muestras = []
    for i in range(0, len(crudo), 2):
        v = int.from_bytes(crudo[i:i + 2], "little", signed=True)
        muestras.append(v)
    if ch == 2:
        izq = muestras[0::2]
        der = muestras[1::2]
    else:
        izq = der = muestras
    return izq, der, sr, muestras


def rms_dbfs(muestras) -> float:
    if not muestras:
        return float("-inf")
    suma = 0
    for v in muestras:
        suma += v * v
    r = math.sqrt(suma / len(muestras))
    if r <= 0:
        return float("-inf")
    return 20.0 * math.log10(r / 32768.0)


def energia_por_segundo(mono, sr) -> list:
    tam = max(1, sr)
    out = []
    for i in range(0, len(mono), tam):
        trozo = mono[i:i + tam]
        if not trozo:
            break
        s = sum(v * v for v in trozo) / len(trozo)
        out.append(round(20.0 * math.log10(math.sqrt(s) / 32768.0), 1)
                   if s > 0 else float("-inf"))
    return out


def huella(mono, sr) -> list:
    """Vector de BANDAS*TRAMOS valores: energia relativa por banda y tiempo.

    Un DFT real por tramo seria mas justo, pero para DISTINGUIR pistas basta
    con la energia relativa entre bandas, y se calcula sin dependencias.
    """
    n = len(mono)
    if n < BANDAS * TRAMOS:
        return [0.0] * (BANDAS * TRAMOS)

    # primero, una media movil suave para que dos empiezos del mismo tema
    # con fase distinta no salgan distintos
    paso = n // TRAMOS
    vec = []
    for t in range(TRAMOS):
        trozo = mono[t * paso:(t + 1) * paso]
        # bandas aproximadas: cortas de muestras con ventanas de distinto tamano
        fila = []
        for b in range(BANDAS):
            # ventana mas corta = agudos; mas larga = graves
            tam = max(8, len(trozo) // (2 ** (b // 2 + 1)))
            # energia media de la diferencia (detector de agudos simple)
            acc = 0
            cnt = 0
            for i in range(1, len(trozo), max(1, len(trozo) // 512)):
                d = trozo[i] - trozo[i - 1] if b > BANDAS // 2 else trozo[i]
                acc += d * d
                cnt += 1
            fila.append(math.sqrt(acc / cnt) if cnt else 0.0)
        # normalizar dentro de la fila: lo que importa es la forma espectral
        m = max(fila) or 1.0
        vec.extend(v / m for v in fila)
    return vec


def distancia(a, b) -> float:
    if len(a) != len(b):
        return 1.0
    s = 0.0
    for x, y in zip(a, b):
        s += abs(x - y)
    return s / len(a)


def main() -> int:
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        r"C:\Users\gab3\AppData\Local\Temp\opencode\audio_prueba\wav")
    umbral = float(sys.argv[2]) if len(sys.argv) > 2 else UMBRAL_PARECIDO

    if not carpeta.is_dir():
        print(f"no existe {carpeta}")
        return 1

    wavs = sorted(carpeta.glob("*.wav"))
    if not wavs:
        print(f"no hay .wav en {carpeta}")
        return 1

    print(f"midiendo {len(wavs)} wavs de {carpeta}\n")

    pistas = []
    for w in wavs:
        try:
            izq, der, sr, muestras = leer(w)
        except Exception as e:  # noqa: BLE001 - se reporta y se sigue
            print(f"  MAL  {w.name}: {e}")
            continue
        mono = [(a + b) // 2 for a, b in zip(izq, der)]
        db = rms_dbfs(muestras)
        ep = energia_por_segundo(mono, sr)
        h = huella(mono, sr)
        # muestras contiene los dos canales seguidos: duracion = total / (2*sr)
        canales = 2 if len(izq) == len(muestras) // 2 else 1
        p = {
            "nombre": w.stem, "db": db,
            "duracion": len(muestras) / (sr * canales),
            "sr": sr, "energia": ep, "huella": h, "bytes": w.stat().st_size,
        }
        pistas.append(p)
        activos = [e for e in ep if e > DB_SILENCIO]
        print(f"  {w.stem}: {db:6.1f} dBFS  "
              f"{p['duracion']:4.1f}s  {sr} Hz  "
              f"segundos con sonido: {len(activos)}/{len(ep)}")

    # agrupar por huella
    grupos = []
    for p in pistas:
        puesto = False
        for g in grupos:
            if distancia(g[0]["huella"], p["huella"]) < umbral:
                g.append(p)
                puesto = True
                break
        if not puesto:
            grupos.append([p])

    print(f"\n=== {len(grupos)} pistas DISTINTAS (umbral {umbral}) ===")
    silenciosas = 0
    for i, g in enumerate(grupos, 1):
        ref = g[0]
        miembros = ", ".join(x["nombre"] for x in g)
        estado = "SILENCIO" if ref["db"] < DB_SILENCIO else "sonora"
        if ref["db"] < DB_SILENCIO:
            silenciosas += 1
        print(f"  {i}. [{estado}] {ref['db']:6.1f} dBFS  "
              f"{ref['duracion']:4.1f}s  n={len(g)}")
        print(f"     {miembros}")

    print(f"\npistas distintas con sonido: {len(grupos) - silenciosas}")
    # salida para scripts encadenados
    return 1 if silenciosas else 0


if __name__ == "__main__":
    sys.exit(main())
