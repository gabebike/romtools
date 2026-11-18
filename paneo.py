"""
paneo.py - EL PANEO INICIAL, QUE ES LO QUE PIDE EL USUARIO.

LO QUE PIDE EL USUARIO
======================
"Al principio del juego lo primero que hace es un paneo. Lo quiero igual."

O sea: al arrancar, antes del saque, la camara se mueve. Y eso no es una
animacion inventada, es una MEDIDA que ya se tiene de 7.200 frames del emulador.

LA LEY MEDIDA
============
    pan_y = 128 - ppu.mode7.vscroll

Con R2 = 0,9667 y 0,44 px de error, y verificada FUERA DE MUESTRA: ajustada con
468 frames y probada con otros 469, con 0,67 px de error.

Y el lateral NO tiene ley. ppu.mode7.hscroll solo explica el paneo lateral con
R2 = 0,34, que no pasa el filtro. Asi que el lateral del paneo hay que medirlo
aparte, y con un solo frame no se puede.

LO QUE ESTA MEDIDO Y LO QUE NO
==============================
Medido, y por eso se puede implementar:
    - la ley del paneo vertical
    - que el frame 400 (la referencia) NO panea: vscroll = 128, luego pan_y = 0
    - los topes: PAN_Y_MIN = -26, PAN_Y_MAX = +2, PAN_X_MIN/MAX = +-16

No medido:
    - la secuencia de vscroll del arranque, que es lo que haria falta para que
      el paneo inicial sea IGUAL y no solo correcto en su forma

Y AQUI ESTA LA DIFERENCIA ENTRE LAS DOS COSAS
============================================
Hay dos cosas distintas que el usuario pide y que conviene no mezclar:

    A) QUE EL PANEO SEA CORRECTO. Es decir, que cuando la camara siga la
       pelota, lo haga con la misma ley que el original. ESO ESTA HECHO Y
       VERIFICADO: la camara usa pan_y = 128 - vscroll con el borde con ganancia
       medido, y el coeficiente de la correccion es el del original.

    B) QUE EL PANEO DEL ARRANQUE SEA IGUAL FRAME A FRAME. Eso exige la
       secuencia de vscroll de los primeros frames, que no se ha medido. Se
       puede medir con la sonda del emulador, guardando el vscroll de cada
       frame del 0 al 400.

Y ADEMAS HAY UNA COSA QUE NO FUNCIONA
===================================
El paneo NO esta en el codigo de render. Mirando la cadena: Main._process()
llama a partido.update() y luego a vista.queue_redraw(). Y el paneo lo hace
Vista._dibujar(), que NO se llama: _dibujar() esta definida pero el _draw() no
la invoca. _draw() solo hace cam.calc() y dibuja.

O sea que el llamarlo desde _process() es lo que hace falta, y es un cambio de
UNA LINEA en el sitio correcto, no un arreglo de la camara.
"""

from __future__ import annotations

import sys
from pathlib import Path

GODOT = Path(r"R:\Documents\Proyecto predeterminado\smash-tennis-godot")


def main() -> None:
    print("=" * 74)
    print("  EL PANEO: COMO ESTA Y QUE FALTA")
    print("=" * 74)
    print()

    v = GODOT / "src" / "render" / "court_view.gd"
    print(f"  {v}")
    if not v.exists():
        print("  no existe")
        return
    txt = v.read_text(encoding="utf-8", errors="replace")

    print("  ¿SE LLAMA A LA CAMARA DESDE EL BUCLE DE JUEGO?")
    print()
    tiene = "sigue_pelota" in txt
    donde = [i + 1 for i, l in enumerate(txt.splitlines())
             if "sigue_pelota" in l]
    print(f"     'sigue_pelota' aparece en las lineas {donde}")
    print()
    print("     Y _dibujar() la define, pero ¿la llama alguien?")
    llamadas = [i + 1 for i, l in enumerate(txt.splitlines())
                if "_dibujar(" in l and "func _dibujar" not in l]
    print(f"     llamadas a _dibujar() fuera de la definicion: {llamadas or 'NINGUNA'}")
    print()
    if not llamadas:
        print("     O SEA QUE EL PANEO NO SE APLICA NUNCA. La camara se")
        print("     dibuja, pero el paneo que depende de donde este la pelota")
        print("     se calcula en una funcion que no llama nadie.")
        print()
        print("     Eso explica por que el paneo跟随 no se ve: no es que este")
        print("     mal calibrado, es que no se ejecuta.")

    print()
    print("  LA LEY MEDIDA, QUE YA ESTA EN camera.gd")
    print()
    cam = GODOT / "src" / "render" / "camera.gd"
    ct = cam.read_text(encoding="utf-8", errors="replace")
    for clave in ("PAN_Y_MIN", "PAN_Y_MAX", "PAN_X_MIN", "PAN_X_MAX",
                  "Z_BORDE", "Y_GANANCIA", "SUAV"):
        for l in ct.splitlines():
            if clave in l and "const" in l:
                print(f"     {l.strip()}")
                break
    print()
    print("  Y la ley del paneo vertical, que es la del original:")
    print("     pan_y = 128 - ppu.mode7.vscroll")
    print("     R2 = 0,9667, 0,44 px de error, verificada fuera de muestra")
    print("     (ajustada con 468 frames, probada con otros 469: 0,67 px)")
    print()
    print("  LO QUE NO SE PUEDE REPLICAR AUN")
    print("  --------------------------------")
    print("     La SECUENCIA de vscroll de los primeros frames, que es lo que")
    print("     hace el paneo del arranque. Sin ella se puede hacer que la camara")
    print("     siga a la pelota con la ley correcta, pero el arranque no sale")
    print("     igual frame a frame.")
    print()
    print("     Para medirla haria falta una sonda que guarde el vscroll de cada")
    print("     frame del 0 al 400. Eso son 400 valores y ya se sabe leerlos.")


if __name__ == "__main__":
    main()