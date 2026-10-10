#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Coteja dos recortes de audio: ¿son el mismo sonido con un desfase?

POR QUE EXISTE ESTE FICHERO
============================
Los vuelcos salen cada 30-40 frames y un mismo evento (una fanfarria de 7
segundos) se captura N veces, cada vez con la cola un poco mas corta.  spc_segmenta
las agrupa por huella y con eso ya se separan, pero una fanfarria capturada
medio segundo antes y la misma fanfarria capturada medio segundo despues
tienen huellas distintas y acaban saliendo como DOS pistas.  Antes de meter
dos copias del mismo sonido en assets/audio hace falta comprobarlo.

La comprobacion es una correlacion normalizada entre el audio de A a partir
de un desfase y el audio de B desde su principio.  Si los dos son el mismo
sonido y el desfase es el correcto, sale cercana a 1.  Si no lo son, sale
cerca de 0 (y puede salir negativa, que tambien es que no lo son).

USO
===
    python spc_coteja.py a.wav b.wav [desfase_s] [ventana_s]

Si no se da el desfase, se prueba de -4 a 4 s y se imprime el mejor.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spc_segmenta import leer_mono  # noqa: E402


def correlacion(x, y) -> float:
    if not x or not y or len(x) != len(y):
        return 0.0
    mx = sum(x) / len(x)
    my = sum(y) / len(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    dx = sum((a - mx) ** 2 for a in x)
    dy = sum((b - my) ** 2 for b in y)
    if dx <= 0 or dy <= 0:
        return 0.0
    return num / (dx * dy) ** 0.5


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    a_path, b_path = Path(sys.argv[1]), Path(sys.argv[2])

    a, sr = leer_mono(a_path)
    b, sr2 = leer_mono(b_path)
    if sr != sr2:
        print(f"muestreos distintos: {sr} vs {sr2}")
        return 1

    ventana = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    n = int(ventana * sr)

    def recorte(x, desfase):
        """x desde desfase (s), n muestras."""
        i = int(desfase * sr)
        if i < 0:
            return None
        trozo = x[i:i + n]
        if len(trozo) < n // 2:
            return None
        return trozo

    if len(sys.argv) > 3:
        desfases = [float(sys.argv[3])]
    else:
        paso = 0.1
        desfases = [i * paso for i in range(-40, 41)]

    mejor = (-2.0, 0.0)
    for d in desfases:
        # A desplazado d segundos contra B desde el principio
        if d >= 0:
            xa, xb = recorte(a, d), recorte(b, 0)
        else:
            xa, xb = recorte(a, 0), recorte(b, -d)
        if xa is None or xb is None:
            continue
        c = correlacion(xa, xb)
        if c > mejor[0]:
            mejor = (c, d)

    c, d = mejor
    veredicto = ("MISMO SONIDO" if c > 0.9 else
                 "parecido, pero no es lo mismo" if c > 0.5 else
                 "SON DISTINTOS")
    print(f"{a_path.name} vs {b_path.name}:")
    print(f"  mejor correlacion {c:+.3f} con desfase {d:+.1f}s "
          f"(ventana {ventana}s) -> {veredicto}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
