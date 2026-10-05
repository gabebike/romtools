"""
camara_orig.py - CALIBRACION de la camara del original. Medida, no supuesta.

Todo sale de 41 frames de partido en el emulador (romtools/lineas.py,
sondas.py, raros.py). Los datos crudos:

1) Las lineas de la pista son blanco puro (255,255,255).
2) Las verticales de la pista (x=31 y x=224 en y=52) se ajustan a rectas:
       x_izq(y) = 31  - 0.100*(y - 52)
       x_der(y) = 224 + 0.100*(y - 52)
   El centro cae en 127.5 y es una vertical PERFECTA en todo el recorrido:
   no hay punto de fuga horizontal.

3) Las horizontales: la linea de fondo del lado lejano esta en y=50 y va de
   x=3 a x=252 (semiancho 124.5 px); la del lado cercano en y=208.

4) LA RED es una banda GRIS (189,189,189), no blanca, y esta en y=106..110.
   Esto es lo que faltaba para poder distinguir perspectiva de escala falsa.

   Con los tres puntos (y=50, y=108, y=208) se ajusta la proyeccion real:

       y(z) = y_horizonte + C / (u_red - z)

   que da  y_horizonte = -128.4 px,  C = 9000 px*m,  u_red = 38.56 m
   (la camara esta a 38.56 m de la red, con el horizonte 128 px por encima
   de la pantalla). Comprobacion: y(-11.885)=50.0, y(0)=105.0, y(11.885)=209.0

   Escala vertical: 3.54 px/m en la linea de fondo lejana, 6.05 en la red,
   12.65 en la cercana.

4b) CORRECCION IMPORTANTE. La version anterior de este archivo situaba la
   red en y=108 por unos pixeles grises sueltos, y de ahi salia una
   velocidad de profundidad mediana de 24 m/s, que es absurda para un
   partido. La red es la linea BLANCA de ANCHO COMPLETO en y=105
   (256 px de x=0 a x=255). Con y=105 el ajuste es el de arriba.

5) La escala HORIZONTAL no sigue la misma perspectiva. Con z deducido de la
   vertical, las medidas dan:
       z = -11.38 m  ->  23.45 px/m
       z = +10.42 m  ->  26.80 px/m
   o sea 24.5% mas pixeles por metro en el lado cercano, muchisimo menos que
   el 72% que daria la perspectiva real. El juego comprime el eje horizontal
   a proposito. Ajuste lineal:

       px_por_m(z) = 25.20 + 0.1537*z

   Comprobacion independiente: en la red (z=0) predice 25.20 px/m, o sea
   semiancho 103.7 px y laterales en x=23.8 y 231.2. MEDIDO en y=100..108:
   x=26 y 228. Diferencia de 2 px.

Que las dos Escalas sean distintas es lo que hace que la pelota parezca rapida
en vertical y lenta en horizontal, y es justo lo que hay que clonar.

ADVERTENCIA DE RUIDO: la pelota se dibuja en pixeles enteros. En el eje
vertical eso son de 3.5 a 12.6 px/m, o sea que un error de 1 px son entre
4.7 y 17 m/s. Las diferencias frame a frame NO sirven para nada: hay que
ajustar una recta a una ventana de ~10 frames para sacar la velocidad.
"""
from __future__ import annotations

# --- proyeccion vertical (perspectiva real) ---------------------------------
C_VERT = 9000.0           # px * m
U_RED = 38.56             # m de la camara a la red
Y_HORIZONTE = -128.4      # px

# --- proyeccion horizontal (escala lineal, comprimida) ----------------------
PX_M_BASE = 25.20         # px por metro en la red
PX_M_PEND = 0.1537        # px por metro y metro de profundidad

# --- medidas de referencia ---------------------------------------------------
Y_FAR = 50.0              # linea de fondo del lado lejano
Y_RED = 105.0             # la linea blanca de ancho completo: la red
Y_NEAR = 209.0            # linea de fondo del lado cercano
LARGO_M = 23.770
SEMIANCHO_M = 4.115       # lineas de simples
X_CENTRO = 127.5


def z_de_y(y: float) -> float:
    """Profundidad (m desde la red, + hacia el jugador de abajo) desde la fila."""
    return U_RED - C_VERT / (y - Y_HORIZONTE)


def y_de_z(z: float) -> float:
    """Fila de pantalla de una profundidad."""
    return Y_HORIZONTE + C_VERT / (U_RED - z)


def px_por_m(z: float) -> float:
    """Pixeles por metro en horizontal a esa profundidad."""
    return PX_M_BASE + PX_M_PEND * z


def x_de_m(x_m: float, z: float) -> float:
    return X_CENTRO + x_m * px_por_m(z)


def dentro(x: float, y: float, margen: float = 6.0) -> bool:
    if not (Y_FAR - margen <= y <= Y_NEAR + margen):
        return False
    z = z_de_y(y)
    sem = semiancho_m() * px_por_m(z) + margen
    return X_CENTRO - sem <= x <= X_CENTRO + sem


def semiancho_m() -> float:
    return SEMIANCHO_M


def lado(y: float, x: float) -> int:
    """+1 si la pelota esta en el lado cercano, -1 en el lejano, 0 fuera."""
    z = z_de_y(y)
    if abs(z) > LARGO_M / 2:
        return 0
    return 1 if z > 0 else -1


if __name__ == '__main__':
    print('=== proyeccion vertical (perspectiva real) ===')
    print(f'  camara a {U_RED} m de la red, horizonte en y={Y_HORIZONTE}')
    print('     z (m)    y (px)   px/m vert   px/m horiz   semiancho px')
    for z in [-11.885, -6.40, 0, 6.40, 11.885]:
        y = y_de_z(z)
        dv = abs(y_de_z(z + 0.1) - y_de_z(z - 0.1)) / 0.2
        print(f'  {z:7.2f}  {y:7.1f}   {dv:9.2f}   {px_por_m(z):11.2f}   '
              f'{px_por_m(z) * SEMIANCHO_M:12.1f}')

    print()
    print('=== comprobacion contra lo medido ===')
    for y, z_esp, x_izq_esp in [(50, -11.885, 3), (108, 0.0, 24),
                                (192, 10.42, 17), (208, 11.885, 16)]:
        z = z_de_y(y)
        xi = x_de_m(-SEMIANCHO_M, z)
        print(f'  y={y:3d} -> z={z:7.3f} m (esperado {z_esp:7.3f})   '
              f'lateral izq x={xi:6.1f} (medido ~{x_izq_esp})')

    print()
    print('=== velocidad: px/frame -> m/s ===')
    print('  px/frame   lateral a z=0    lateral a z=+10   profundidad a z=0')
    for v in [1, 2, 3, 4, 5, 6, 8, 10, 12, 15]:
        lat0 = v / px_por_m(0.0) * 60
        lat10 = v / px_por_m(10.42) * 60
        prof = v / abs(y_de_z(0.1) - y_de_z(-0.1)) * 60
        print(f'  {v:8d}   {lat0:15.1f}   {lat10:17.1f}   {prof:17.1f}')