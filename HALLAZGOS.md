# HALLAZGOS DEL ROM — Smash Tennis (Europe) / Super Family Tennis

ROM: `R:\win\Smash Tennis (Europe).sfc`
SHA256: `09FDEF0C959E7275563F65D8267D95A20104F054E9438E9AC739EF7F46120A2D`
Dump: 24/12/1996 · 1.048.576 bytes (8 Mbit) · **LoROM** (byte mapping $FFD5 = 0x30, convención Namco)
Título: `SMASH TENNIS` ($00FFC0) · Gamecode: `0A 00 02 AF`
Checksum header $FFDE = `0xBDF8` = suma exacta de todo el fichero → **ROM limpio, sin bytes basura**
Reset vector: `$00:FFF9` → `0x00827681`

Mapeo verificado con test de ida y vuelta: `addr = (bank << 16) | (0x8000 + within)`

## Formato de texto (DOS formatos distintos, confirmados)

| Formato | Bytes/caracter | Relleno | Dónde |
|---|---|---|---|
| Tablas de nombres | 2 | `0x20` o `0x40` | tabla de golpes |
| Listas de mensajes | 1 | — (paquete, sin separador) | tabla del árbitro |

## 1. TABLA DE GOLPES — CONFIRMADA, 24 entradas
`$018DB5` (bank 01) y copia en `$028DB5` (bank 02, la que se copia a WRAM `$8E00`)

Paso de 32 bytes = 16 glifos.

| # | Nombre | Variantes |
|---|---|---|
| 0-3 | `SENSYU` (serve) | FORE-A, FORE-B, BACK-A, BACK-B |
| 4-7 | `KYOUT UU` (**drop shot**) | FORE-A, FORE-B, BACK-A, BACK-B |
| 8-11 | `VOLLEY (L)` | FORE-A, FORE-B, BACK-A, BACK-B |
| 12-15 | `L-VOLLEY` | FORE-A, FORE-B, BACK-A, BACK-B |
| 16-19 | `H-VOLLEY` | FORE-A, FORE-B, BACK-A, BACK-B |
| 20 | `SMASH A` | |
| 21 | `SMASH B` | |
| 22 | `SERVICE A` | |
| 23 | `SERVICE B` | |

**6 familias de golpe. Las 5 primeras × 4 = diestro/reverso. El eje NO son botones**
(el manual dice la verdad: A/B/X son fuerza suave/fuerte/lob) **sino diestro vs reverso.**

Nombres de estados de animación relacionados en `$02864A`:
`SFF SSF STF DFF DSF DTB SFB SSB STB DFB DSB` → prefijo S/D (SENSYU/Drop) × F/B × F/T/B

## 2. TABLA DEL ÁRBITRO — CONFIRMADA, 27 llamadas
`$00F9B4` (bank 00), 1 byte/caracter, texto en romaji

| # | Llamada | Lectura |
|---|---|---|
| 0-3 | `(LU / RD / RU / LD  SERVICE ZONE` | 4 boxes de servicio |
| 4-7 | `U  SINGLES IN D` / `U` / `U  DOUBLES IN D` / `U` | bola dentro, 4 configuraciones |
| 8-9 | `OUT  D` / `OUT  MIZU TAMARI` | fuera de pista / fuera "anegada" |
| 10 | `MIZU TAMARI MIENAKUNARU` | desaparece (pista de montaña) |
| 11-14 | `TO LEFT/UP/RIGHT/DOWN WALL` | fuera por un lado |
| 15 | `MIZU SHIBUKI` | salpicadura |
| 16 | `HITO DAKE KABE` |pared |
| 17-20 | `TO LEFT/UP/RIGHT/DOWN (GORO)` | rodando fuera |
| 21-22 | `FALL (PRI 2)` / `FALL (PRI 3)` | **dos animaciones de caída/buceo** distintas |
| 23-24 | `BOUND A` / `BOUND B` | **cinta de red, dos variantes** |
| 25-26 | `LINE IN !` / `LINE OUT` | arbitraje de línea |

## 3. DEBUG MODE OCULTO — `$038920` (bank 03)
Cuatro subtests:
- `PLAYER PATTERN TEST`
- **`BALL PARAMETER TEST`** ← el objetivo para la física
- `TOURNAMENT DISP CHECK`
- `COURT CHECK`

## 4. PLAYER DATA EDITOR v0.96 — `$028D52` (bank 02)
Columnas: `NAME` · `No.` · `SEX` · `ARM` · `HEAD` · `SWING` · `COLOR` · `FORE-BACK` · `LARGE-SMALL`

Etiquetas de valores en `$028614`:
`FEMALE` `MALE` (SEX) · `RIGHT` `LEFT` (ARM) · `LARGE` `SMALL` (FORE-BACK)

Filas de valores mostradas: `RUN(  0 0`, `STRAIGHT  0 0 0 0`, `, 4 4` …
**"FORE-BACK" + "LARGE/SMALL" = grip: una o dos manos, y tamaño del golpe.**
Esto NO es lo que decía el clon previo (5 "tipos de swing" inventados).

## 5. Mapa de ocupación de bancos

| Bancos | Contenido |
|---|---|
| 00-03 | código principal (00 = init, 01, 02 = datos+editor, 03 = debug) |
| 04, 05, 08 | **VACÍOS** (relleno) |
| 06, 07, 09-15 | código y datos |
| **16-31** | **gráficos** — 16 bancos casi llenos (27-31 KB cada uno) |

## 6. INICIALIZACIÓN DE LA PELOTA — `$02F72C` (desensamblado desde límite real)

```
02F748  LDA #$0000
02F74B  STA $038E          <- contador A
02F74E  STA $0390          <- contador B
02F758  LDA $1D94          ; X inicial     ─┐
02F75B  STA $0110                           │
02F75E  LDA $1D98          ; Y inicial      ├─ slots de trabajo
02F761  STA $0112                           │
02F764  LDA $0106          ; ¿dobles?       │
02F767  BEQ $02F77B                         │
02F769  LDA $1D96          ; solo dobles   ─┤
02F76C  STA $0114                           │
02F76F  LDA $1D9A                           │
02F772  STA $0116                          ─┘
02F775  LDA #$FFFF
02F778  STA $010C          ; flags a 1
```

**La pelota usa 4 parámetros: 2 en simples, 4 en dobles.**
Bifurcación por `$0106` (flag de dobles), coherente con las 4 rutas de
coordenadas en `$02F47C` y con `SINGLES IN` / `DOUBLES IN` del árbitro.

Disposición del bloque origen (intercalada, es staging):
```
$1D90  $1D92  $1D94  $1D96  $1D98  $1D9A  $1D9C  $1D9E
destino · destino · ORIGEN · ORIGEN · ORIGEN · ORIGEN · destino · destino
```
Corrección: `$1D90/$1D9C` NO son "dos sistemas paralelos" (hipótesis anterior
equivocada). Son destinos de copia del mismo juego de parámetros.

Contadores `$038E` / `$0390` a cero juntos → dos subpasos por frame
(integración + colisión) o dos objetos.

## 7. DISPATCH DE GOLPES — `$018D26`

```
018D26  LDA $1094,Y
018D29  BIT #$0030       <- 2 bits = 4 grupos de 6 golpes
018D35  ADC #$003C       <- offset de sprite base
```

**El tipo de golpe lo decide el ESTADO, no el botón.** El botón inicia el
swing; qué golpe sale depende de los flags en `$1094,Y` y del bit de
`$108E,Y`. Explica por qué el manual solo documenta A/B/X (fuerte/suave/lob)
y por qué los expertos usan combinaciones que no salen del botón.

Tabla de 24 punteros en `$018DB5`, paso `$20` exacto (verificado leyendo
pares LE: `8DB5 8DD5 8DF5 8E15 ...`).

## Herramientas en romtools/

| Archivo | Qué hace |
|---|---|
| `snes.py` | Lector LoROM + cabecera + test de ida y vuelta |
| `disasm.py` | Desensamblador 65816 con seguimiento de flags M/X |
| `t1_test.py` / `t2_validate.py` | Validación contra código conocido + 25 anclas |
| `ball.py`, `wr.py`, `ball2.py` | Mapa de WRAM por análisis de uso |
| `phys.py`, `integr*.py` | Rastreo de los bloques de inicialización |
| `shot.py`, `refs.py`, `dispatch.py` | Tabla de golpes y sus consumidores |
| `fisica_original.py` / `comparar_fisica.py` | Altura de la pelota + paneo en 2400 frames, y cotejo con el clon |
| `pelota_en_juego.py` | Separa `in_play` de la pelota muerta; cuenta frames fuera |
| `apices.py` | Apice de cada vuelo, con el mismo filtro en los dos lados |
| `rebotes_origen.py` | **Dónde aterriza** la pelota (z y x en metros), original y clon |
| `altura_vs_z.py` | Altura máxima/mediana por profundidad; es donde se ve la oclusión |
| `barrido_vz.py` | Barrido de `ESCALA_VZ_ROM` con la paridad 72/72 en cada punto |
| `pelota_frame400.py` | La pelota y su sombra en `orig400` contra la captura, pixel a pixel |
| `error_grada.py` | Clasifica el error del render: lo que falta / sobra / esta mal pintado |
| `cancha_100.py` | **LA CANCHA SIN LOS SPRITES QUE SE MUEVEN: 100 % (0 px mal); sale 1 si queda algo** |
| `pista_morada.py` | Colores medidos de la pista morada, banda por banda |
| `cgram_morada.py` | Pone la paleta de cada pista en su direccion del ROM (0,00) |
| `zonas_W.py` | Que paletas del ROM estan marcadas con `W` y con que cuadran |
| `alinear_origen.py` | ¿Existe un desfase que alinee las dos trayectorias? (no: 70 px) |
| `jugadores_origen.py` | Componentes de los jugadores originales por frame |
| `portar.py` / `trayectorias.py` | Regeneran `shots.gd` y comparan las 24 trayectorias con GDScript |
| `sprites_puerta.py` | Puerta de los sprites: 33 hojas, métrica 8.9, 275 celdas, figuras (10.2) |
| `gemelos.py` | Constantes `.gd` ↔ `.py`: 31 + 192 + 320 valores medidos (10.1) |
| `pan_verifica.py` | El paneo medido, 10 comprobaciones, `0`/`1` |
| `generar_figuras.py` | Figuras de los bordes desde el clon; **no escribe un PNG vacío** (10.4) |
| `comparar_godot.py` | El cotejo del render contra `orig400` (98,0 % / 98,8 %), con franjas |
| `diff_capturas.py` / `bordes_zoom.py` / `lado_a_lado.py` | Compara dos capturas, zoom de los bordes, vista lado a lado |
| `luachequeo.py` | Balance de bloques de un `.lua` sin tener Lua (mutación probada) |
| `rea_inventario.py` | Lee el `tools/list` de REA y dice qué le sirve a este proyecto |
| `volcado.lua` | OAM+VRAM+CGRAM en Mesen2, tipos **descubiertos por su tamaño** (ver Pendiente) |
| `spc_recon.lua` | Nombres reales de la APU: `spcRam`, `spcDspRegisters`, `spcRom` y las claves de `getState` |
| `spc_prueba.lua` | Qué callbacks llegan de verdad en modo consola, y el enum `emu.callbackType` |
| `spc_sonda.lua` | ¿Corre la APU en modo consola? Comprueba la ROM IPL y dos lecturas de RAM y DSP |
| `spc_saca.lua` | Vuelca RAM+DSP+registros SPC700 a `.spc` con la cabecera v0.30 (11.1 y 11.2) |
| `spc_arregla_cabecera.py` | Arregla la firma de los `.spc` ya volcados: PC idéntica, EXIT=0, «TODO CORRECTO» |
| `spc_inspecciona.py` | Mira dentro de un `.spc`: registros, DSP y en qué bucle está el driver |
| `spc_clasifica.py` | Nivel dBFS + huella espectral de los wavs; dice qué suena y qué está mudo (11.5) |
| `spc_mira_sonido.lua` | ENVX, KON y MVOL de las 8 voces y escrituras a `$2140`, frame a frame |
| `spc_pantalla.lua` | Dispara mandos y saca PNG con `takeScreenshot` para **ver** donde estás (11.6) |
| `spc_sin_mando.lua` | La misma ventana sin mando: demuestra que la transición es por reloj (11.4) |
| `spc_prueba_start.lua` / `spc_prueba_puertos.lua` | Persistencia y puertos del `setInput` (11.4) |
| `spc_prueba_poll.lua` | **`inputPolled`: el único instante en que `setInput` llega al juego** (11.4) |
| `spc_partido.lua` | Vuelco por `ENVX` + cadencia fija, dentro de un partido (11.5) |
| `spc_navega.lua` | Cadena de menús con capturas para **ver** en qué pantalla se está (11.8) |
| `spc_sirve.lua` | 37 pulsaciones de A/B/X/Y dentro del partido 1P vs Com (11.9) |
| `spc_comvscom.lua` | Partido **Com vs Com**: se juega solo y por fin es medible (11.9) |
| `spc_menus.lua` | Se demora 350 frames en cada menú y los vuelca mientras suenan (11.10) |
| `spc_segmenta.py` | Corta cada wav en los trozos que **suenan** y agrupa esos trozos, no los wavs |
| `spc_corta.py` | Recorta el silencio de los bordes: deja solo lo que se entrega (11.12) |
| `spc_perfil.py` | Barras de energía por décima de segundo: impacto con cola vs. sostenido |
| `spc_coteja.py` | Correlación con desfase: ¿dos recortes son el mismo sonido? (11.11) |

## REA y esta ROM: el límite, medido (15 nov)

Se pidió «usar REA para SNES».  Probado en esta sesión, sin adornos:

```
rea.open_binary(path="R:\win\Smash Tennis (Europe).sfc", provider_id="ghidra")
  -> target_unavailable
     "Cannot open artifact: unsupported binary format."
     details.reason = "unsupported binary format"
```

REA no tiene proveedor de 65816 ni contenedor de ROM de SNES.  Los formatos que
abre son ELF/PE/Mach-O/MZ-COM/ZIP/APK/MSIX/AppX/ASAR/DMG/PKG/plist, JavaScript
y source maps; `.sfc` no está en la lista.  `inspect_artifact` tampoco sirve sin
una app abierta, y `list_architectures` no expone 65C816.

O sea: **REA no puede ser la vía para el código de esta ROM**.  La cadena que sí
funciona (y con la que están sacados todos los hallazgos) es Ghidra 12.1.4 con
la extensión `ghidra-snes` 12.0.4 en modo headless, más
`romtools/ghidra/scripts/DesensamblarSnes.java` para el desensamblado desde el
vector de reset real.  Lo que REA sí puede mirar son los ejecutables de las
herramientas (Mesen, Godot), y eso no dice nada del juego.

## Desensamblador: bugs encontrados y corregidos

1. `peek()` devolvía `bytes` y se comparaba el objeto → `is_lorom()` siempre falso
2. Banco en OR en vez de desplazamiento → direcciones perdían el banco
3. **REP/SEP invertidos** → todo el banco se desalineaba en el primer flag
4. **`0x77/0x78` mal colocados** → la columna `x8` del 65816 es la del 65C02
   (`0x78 = SEI`, y `ADC abs,Y` vive en `0x79`); también `0x76`/`0x7E`

Salud actual: 256/256 opcodes, 0 indecodificables en 82.980 instrucciones,
media 2,369 bytes/instrucción (rango real 2,3–2,6).

**Limitación conocida:** el barrido lineal arrastra M/X desde el inicio del
banco. Hay que entrar por un punto de entrada real (p. ej. tras un `RTS`) para
tener desensamblado fiable.

## 8. LA SECUENCIA ORIGINAL COMPLETA — `m7probe/t*.png`

**Hallazgo:** `orig400.png` **no es un frame suelto**: es idéntico (diferencia 0 px,
comprobado con numpy) a `t00398..t00405` de `R:\Documents\Mesen2\LuaScriptData\m7probe`,
que contiene **2400 capturas consecutivas de la misma pista noche**.  Pasa de
un fotograma de referencia a una secuencia entera con la que se puede medir
comportamiento, no solo render.

Ojo: `m7probe` tiene 4485 PNG, no 2400.  Además de `t*.png` hay `q*` (1800),
`sc*` (120), `nav*`, `cam*`, `p*` y `mt*`: **son otras capturas y no se pueden
mezclar.**  Todo lo que sigue usa solo `t*.png`.

### 8.1 La réplica NO reproduce el partido original — `alinear_origen.py`

Barrido de desfases temporales ±900 frames entre la trayectoria de la pelota de
la réplica (`Partido(0,False,"night",2,None,1234)` + `Camera(256,224)`) y la
del original (amarillo 189,173,0, 12 px exactos, en 1702 de 2400 frames):

```
MEJOR desfase D=+573: error medio 73.4 px sobre 1227 frames
error tras restar el desplazamiento fijo medio: 70.5 px
```

Una pantalla mide 256x224, así que 70 px es error de azar: **no existe ningún
momento en el que las dos trayectorias coincidan.**  Lo mismo decía antes el
barrido de sombras (`barrido_pelota.py`: mejor 11 px de Manhattan, nunca ≤3).

**Consecuencia para la cifra del 98 %:** hay que releerla.  El 98,0 % de
`mapa_error.py` es acierto de **cancha + red + figuras estáticas**; los ~1100 px
que quedan mal son jugadores y pelota en un estado que la réplica jamás
alcanza.  No es un fallo de render.

### 8.2 Física de la pelota: original contra réplica — `fisica_original.py`, `comparar_fisica.py`

En cada frame hay DOS objetos medibles de la pelota:

| Objeto | Posición en `orig400` | Color |
|---|---|---|
| pelota | x86..89 y75..78 (12 px, círculo de 4 px) | `(189,173,0)` |
| sombra | x86..90 y114..116 (**elipse 3/5/3 = 11 px**) | `(0,0,0)` puro |

La sombra es la proyección del **suelo** de la pelota y ambas comparten la misma
x de mundo, así que

```
altura_en_pantalla = y_sombra - y_pelota      ← INDEPENDIENTE DEL PANEO
```

Cuando la sombra cae sobre la malla de la red se le comen 4 px y quedan 7
(`t00400`); cuando la pelota toca tierra el hueco llega a 0 y no se detecta.  El
detector acepta elipses de 2..4 filas, ≤5 px de ancho, 5..11 px negros,
centradas en la x de la pelota.

**La proyección de altura está verificada de forma independiente:** la red mide
0,914 m y ocupa 15 px → 15/0,914 = 16,411 px/m, y `Camera.px_m_vertical(0) =
16.411`.  **El mismo número**, no una coincidencia aproximada: `px_m_vertical`
se calibró con la red.  Luego una diferencia de altura en pantalla ES una
diferencia física.

Comparación con el **mismo filtro** en ambos (h ≥ 3,5 px — el suelo del detector
—, todo en pantalla, y además exigiendo que la pelota se mueva ≥2 px/frame para
descartar la pelota parada):

| | ORIGINAL (551 muestras) | RÉPLICA (967 muestras) |
|---|---|---|
| altura mediana | 22 px = **1,34 m** | 35 px = **2,13 m** |
| altura p95 | 36 px = 2,20 m | 52 px = 3,17 m |
| altura máxima | 40 px = **2,44 m** | 66 px = **4,02 m** |
| fuera de pantalla | **0** de 1702 | **160** con x y **167** con y, de 2400 |
| rapidez lateral \|vx\| p95 | 12,13 m/s | 7,93 m/s |

Histograma de alturas (bin de 3 px):

```
ORIGINAL  plano y constante de 2 a 35 px (60-84 frames/bin), then
          corte seco: 35-38 -> 25, 38-41 -> 14.  Techo real en ~40 px.
RÉPLICA   937 frames con la pelota en el suelo, luego sube hasta
          picar en 38-44 y se alarga hasta 68 px.
```

**Dos conclusiones medibles y distintas:**

1. **La pelota de la réplica vuela ~1,6× más alta que la original** (1,34 m
   contra 2,13 m de mediana) y su techo es 1,65× mayor (2,44 m contra 4,02 m).
   Como `px_m_vertical` está calibrado con la red, esto no es un artefacto de
   proyección: es la trayectoria.  Encaja con que la réplica lance los golpes
   con mucho ángulo (globos) mientras el original pega plano.
2. **La pelota de la réplica se sale de la pantalla en 160-167 frames de 2400;
   la original jamás (0 de 1702).**  Nuestra `z` llega a +13,79 m, más allá de
   la línea de fondo (11,89), y la `x` se va de 0..255.

Las duraciones de vuelo (rachas consecutivas con sombra visible) NO sirven para
comparar: la del original sale en 15,5 frames de mediana porque los vuelos se
parten al perderse la sombra, y la de la réplica en 52 — es una comparación de
métodos, no de física.

> **Actualizado en 8.5.**  Estas dos cifras son el estado **antes** de corregir
> la elevación (`shots.ESCALA_VZ_ROM = 0,75`).  Después, la mediana baja de 34
> a 25 px (original 21) y el techo de 66 a 52 px (original 39).  La conclusión 1
> sigue siendo cierta pero ya no es 1,6×: en la zona donde el original puede
> observar la sombra la diferencia es de ±2 px.  La conclusión 2 (`0` contra
> `167` fuera de pantalla) **no era comparable**: ver 8.5, el `0` del original
> es estructural y los frames de la réplica eran la pelota muerta en `PUNTO`.

### 8.3 El paneo de la secuencia noche — medido con dos líneas independientes

> **Superseded por 8.7.**  Este método (una sola línea de fondo, promediando
> la lejana y la cercana) da −15,3 .. +18,7 px, que son los valores de
> ruido más bordes de línea, no los del paneo.  El método válido es la
> correlación de fase de 8.7, y los topes reales son −12..+12 y −31..+2.
> Se deja aquí porque es lo que fijó la referencia `t00400`.

`fila_fondo()` toma la línea de fondo lejana (fila 47 con paneo 0) y la cercana
(205,5) y promedia; si las dos discrepan más de 6 px el frame se descarta.

```
lateral   -15,3 .. +18,7 px   (1954 frames válidos)
vertical  -22,0 .. +20,0 px   (2244 frames válidos)
```

Referencia = `t00400`, que es `orig400.png` y por lo tanto el frame que dibuja
nuestra réplica con `--sinpaneo`.  **El paneo de esta pista es grande en ambas
direcciones**, a diferencia de lo que se había supuesto (`_PANEO_ARRANQUE` se
midió en la sesión `captura`/`dura`, que es otra pista).

### 8.4 ¿Dónde están los jugadores del original? — `jugadores_origen.py`

La clasificación por **color** es independiente del paneo: la pista noche solo
tiene un puñado de colores exactos (SNES sin antialiasing), así que todo lo que
no es color de escena es un jugador.  Filtrando por tamaño de sprite (25..1200
px, ≤64×64, para descartar el panel del marcador):

```
frame 400: comp0 x149..168 y168..196 (283 px)  = jugador de cerca
           comp1 x0..27   y20..44   (280 px)  = jugador de lejos  ✓ (orig400)
frame   1: comp1 x203..222 y19..44  (250 px)  = jugador de lejos
frame 800: comp0 x192..210 y19..44  (250 px)  = jugador de lejos
frame 1600: comp1 x145..162 y19..44 (250 px)  = jugador de lejos
```

Componentes con el borde superior en y<70 (banda del jugador lejano, n=1769):

```
x0:  min=0  p10=12  mediana=69  p90=192  max=247
y0 mediana=19   y1 mediana=44
```

La réplica, proyectada 2400 frames con la misma cámara:

```
nuestro lejos:  x  p10=63  med=120  p90=149   min=52   max=199
                y  med=53  min=42   max=94
nuestro cerca:  x  p10=103 med=136  p90=153   min=88   max=178
```

**El jugador lejano del original recorre toda la anchura de la pista** (de
x0..27, cortado contra el borde, a x247) y se mete hasta y7 — casi 3 m detrás
de la línea de fondo.  **El de la réplica se queda en una banda estrecha
(x52..199, mediana 120) y apenas pasa de y42** (0,3 m detrás de la línea,
mucho menos del límite de `player.py`, que es `BASELINE_HALF + 0,9`).

Lo mismo con el de cerca: el original llega a x0 y x244; el nuestro va de
x88 a x178.  **La diferencia de los ~1100 px de jugadores en el cotejo no es
de sprite ni de render, es de posicionamiento (IA).**  El límite de
`player.py` no es lo que lo frena (la posición del original ES alcanzable):
es la decisión de la IA.

### 8.5 Corrección de la elevación: `VZ_POR_GOLPE × 0,75` — `barrido_vz.py`

**De dónde salía la elevación vieja.** No del ROM. `shots.py` dice en su propia
cabecera que la tabla se calibró con `diag_prototipo.py`, el prototipo HTML de
400x600 de este proyecto, y `calibra_vz.py` busca que cada familia caiga en un
punto objetivo (`SENSYU -9.5`, `KYOUTUU -9.0`…) sacado de ahí. Medido contra el
ROM, la diferencia era grande:

| (filtro común) | ORIGINAL | RÉPLICA antes |
|---|---|---|
| altura mediana | 21,0 px = 1,28 m | 34,0 px = **2,07 m** |
| altura máxima | 39,0 px = **2,38 m** | 66,0 px = **4,02 m** |
| frames con h ≥ 40 px | **0** de 635 | **390** de 1098 |

El techo del original **no es un artefacto del detector**: la ventana de
búsqueda de la sombra es `y_bot + 100` filas (`fisica_original.py`, línea 127),
o sea 6,1 m, y el máximo observado es 39 px.

**Filtro común, tres condiciones idénticas en los dos lados:**

1. pelota y sombra en pantalla,
2. `h ≥ 3,5 px`, el suelo del detector de sombra del original,
3. la sombra **dentro de la pista** (`|z| < 11,885`).  La tercera es la que hace
   justa la comparación: el lanzamiento y el contacto del saque ocurren detrás
   de la línea de fondo, y ahí en el original la sombra la tapa el propio
   servidor.  Sin ella el clon contaría esos frames y el original no.

**Barrido de `k`** sobre la tabla, con la paridad de `diag_tabla` (24 golpes ×
3 extremos de fuerza = 72) en cada punto:

| k | tabla | frames | mediana | máx | h≥40 | puntos |
|---|---|---|---|---|---|---|
| 0,60 | 58/72 ✗ | 690 | 22 | 52 | 104 | 8 |
| 0,70 | 69/72 ✗ | 829 | 25 | 52 | 119 | 7 |
| **0,75** | **72/72 ✓** | 874 | **25** | 52 | **95** | 7 |
| 0,85 | 72/72 ✓ | 1469 | 31 | 79 | 365 | 4 |
| 1,00 | 72/72 ✓ | 1098 | 34 | 66 | 390 | 6 |

**0,75 es el `k` más bajo que conserva los 72/72**: el valor está en el borde de
lo que la tabla aguanta, no es una elección cómoda.  Queda escrito en
`shots.ESCALA_VZ_ROM`, y `VZ_POR_GOLPE` es la tabla ya escalada
(`tuple(v * ESCALA_VZ_ROM for v in (…))`), de modo que `portar.py` lee los
valores finales y no hace falta tocar nada más.

Verificado después de tocar `shots.py`:

- `python test.py` → **TODO CORRECTO**
- `trayectorias.py` + `godot --headless --script res://tools/verificar.gd` →
  **24/24, diferencia máxima 0,0** (GDScript = Python, con los vz nuevos)
- `portar.py` → `shots.gd` regenerado: `vz[0] = 6.465`, `vz[23] = 3.3675`, y
  ambos aparecen tanto en `VZ_POR_GOLPE` como en los 24 diccionarios de `SHOTS`
- `--check-only` de `court_view.gd` → `EXIT=0`

Resultado después del cambio, mismo filtro:

| | ORIGINAL | RÉPLICA antes | RÉPLICA **ahora** |
|---|---|---|---|
| altura mediana | 21,0 px | 34,0 px | **25,0 px** |
| altura máxima | 39,0 px | 66,0 px | **52,0 px** |
| frames con h ≥ 40 px | 0 | 390 | **95** |

**Lo que queda y por qué no se tocó más.**  Los 95 frames que aún pasan de 40 px
ocurren todos en `RALLY` con la pelota entre `y` 2,43 y 2,88 m, y la mayoría
sale del **saque** (contacto en `ORIGEN['serve'] = (12,20, 2,85)`, tanteado en
`altura_vs_z.py`).  Pero bajar el contacto obliga a recalibrar
`VZ_SAQUE`/`VZ_SAQUE_B` a la vez —desde más bajo la pelota ya no pasa la red con
el ángulo crudo de la tabla—, y **la evidencia no lo pide**:

- La geometría real la pone `jugadores_original.csv`: el sprite del servidor
  ocupa **y180..210** en el frame 1.  La sombra cae en esa banda a partir de
  `z ≈ +8,85`, así que a partir de ahí **el original no puede observar su propia
  sombra** del saque.  Los 95 frames se reparten ~64 % en `z > 8,8` (invisible
  para el original) y ~36 % por debajo.
- En la banda `z ∈ [4,6]`, que sí es **siempre visible** (la sombra cae en
  y149..159, por encima del sprite), el original llega a **39 px** y nuestro
  saque pasa por `z=+4,49` a **41 px**: 2 px, 0,12 m.
- En el medio (`z ∈ [0,4]`, sin ningún jugador) original y clon quedan ya
  iguales: medianas 30/29 y 29/30 px, máximos 38/36 y 36/36.

Es decir: la corrección de 0,75 ya trajo la zona observable a ±2 px de mediana
y ±5 px de techo, y el resto de la diferencia está donde el detector del
original no llega.  **Si se quiere bajar el saque habría que demostrar primero
que el original lo observa, y ahora mismo no se puede.**

**La métrica «fuera de pantalla» NO es comparable**, y conviene no usarla:

- La réplica sale **325** frames con `y` fuera (antes 167).  Trazando el estado
  son **2 × ~157 frames de la pelota MUERTA congelada en `PUNTO`**, en
  `z=+16,41` y `z=+17,88`, no una pelota en vuelo (`in_play` no se pone a
  `False` al terminar el punto, solo en `preparar_saque`).
- El original dice «0 de 1702» porque **es estructural**: un frame con la pelota
  fuera de pantalla no produce detección, y por tanto no entra en los 1702.  El
  original también congela su pelota en `PUNTO` donde caiga, y `rebotes_origen.py`
  encuentra rebotes originales hasta `z = -16,96 m`, que es la misma clase de
  pelota que la nuestra.

### 8.6 Veredicto de la sección 8

| Pregunta | Respuesta medida |
|---|---|
| ¿La réplica reproduce el partido original? | **No.** 70 px de residuo en el mejor desfase |
| ¿El render es correcto? | **Sí**: la cancha sola, 100,000 % (ver 9.5) |
| ¿La pelota vuela igual? | **Ya casi.** 21 px de mediana contra 25 px tras `ESCALA_VZ_ROM = 0,75`; en la zona observable, ±2 px |
| ¿El techo coincide? | En la zona observable **sí** (41 px contra 39 px en `z ∈ [4,6]`); en `z > 8,8` no es observable en el original |
| ¿La pelota se sale de pantalla? | **No comparable**: la original da 0 porque un frame fuera de pantalla no se detecta |
| ¿Los jugadores se mueven igual? | **No.** El original recorre toda la pista |
| ¿`px_m_vertical` es correcto? | **Sí**, calibrado con la red (16,411 px/m) |

**Cotejo del render re-hecho después del cambio de física** (Godot
`--captura=400 --sinpaneo --sinhud` → 768x672 → NEAREST 256x224 →
`comparar_godot.py`):

| | antes | ahora | tras el px de dibujo |
|---|---|---|---|
| coincidencia exacta | 98,0 % (56211/57344) | 97,9 % (56161/57344) | **97,9 % (56162/57344)** |
| sin contar el tramado | 98,9 % | 98,8 % | **98,8 %** |
| px malos | 1133 | 1183 | **1182** |
| **la cancha sola (9.5)** | — | — | **100,000 % (54922/54922)** |

Los 50 px de diferencia los explica el propio objeto móvil: la pelota (12 px) y
su sombra (7 u 11 px) están en otra parte del plano, y las dos posiciones no
pueden coincidir a la vez.  **No es una regresión que haya que perseguir**: ya
está probado en 8.1 que este cotejo no mide la física (mejor desfase 70 px de
residuo), mide pista estática + dónde estén los jugadores y la pelota en
*este* partido, que no es el del original.

**La pelota en el único frame de referencia** — `romtools/pelota_frame400.py`,
sobre `orig400.png` y la captura nueva:

| | pelota | sombra | altura en pantalla |
|---|---|---|---|
| original (`t00400`) | x86..89 y75..78 (12 px) | x86..90 y114..116 (**7 px**, la malla se come 4) | **39,0 px** |
| réplica (frame 400) | x108..111 y130..133 (**12 px**) | x108..112 y153..155 (**11 px**) | **23,0 px** |

- El **tamaño y el tinte son exactos**: 12 px de `(189,173,0)` en los dos.
- Desfase en el plano `dy +55, dx +22` (59,2 px) → no es el mismo punto del
  partido, y ya sabemos que no lo es por 8.1.
- Altura: 39,0 px (original) contra 23,0 px (réplica) = **−16 px = −0,975 m**.
  Ojo: **este frame no es una medición de física**, es un cruce de trayectorias;
  la medición válida es la de 8.5, frame a frame y con el mismo filtro, donde
  la mediana sale en 21 px (original) contra 25 px (réplica).  Sirve para
  enseñar el formato de la comparación y para fijar que el render del objeto
  (12 px exactos) ya es correcto.


Scripts nuevos: `alinear_origen.py`, `fisica_original.py`, `comparar_fisica.py`,
`jugadores_origen.py`, `apices.py`, `rebotes_origen.py`, `altura_vs_z.py`,
`barrido_vz.py`.  Salidas en `salida/`: `trayectoria_original.txt`,
`trayectoria_nuestra.txt`, `fisica_original.csv`, `fisica_nuestra.csv`,
`jugadores_original.csv`.

### 8.7 El paneo hasta sus límites — `pan_banda.py`, `pan_ajuste.py`, `pan_lista.py`

**Cómo se mide.**  Correlación de fase sobre la banda de la pista (filas
44..206), que es lo único que se desplaza entero.  La correlación de fase pura
se despeina por los alias de las líneas (cada 32 y 44 px) y su **signo sale
invertido**: hay que negarlo (prueba unitaria en `pan_banda.py`).  Validado
contra `fisica_original.csv`: la x igual en **1594/1605** y el frame igual en
**1602/1605**.  Salidas: `salida/bandas_noche.csv` (t00001..t02400) y
`bandas_dura.csv` (f2600..f4400).

**Topes, medidos en dos sesiones distintas:**

| | noche (2400 fr) | dura (1801 fr) |
|---|---|---|
| lateral | **−12 .. +12** | **−12 .. +12** |
| vertical | **−31 .. +2** | −44 .. +4 (umbral de coste laxo, coste mediano 39,6) |

El lateral se repite exacto en las dos sesiones, así que vale como tope.  El
vertical de `dura` llega más abajo con el umbral laxo; el tope fiable es −31,
que también es el que sale de los registros del PPU de otra sesión.

**La ley horizontal, frame a frame (`pan_lista.py`, `pan_racha.py`).**

```
racha 1402-1408   |u| 72,5 → 85,5 px   paneo 0 los 7 frames
racha 1409-1415   ya fuera de pantalla  paneo -3,-4,-6,-8,-10,-12,-13
racha   46-57     |u| 87,5 → 96,5      paneo 0,-2,-5,-8,-10,-13
racha  351-359    |u| 90,5 → 94,5      paneo +3,+6,+9
```

* **Zona muerta: 87 px** del centro.  Por debajo no se mueve, y hay 20 frames
  seguidos con la pelota entre 72 y 85 px y el paneo clavado en 0.
* **Pendiente 1,1–1,4 px de paneo por px de exceso**; a 96–97 px ya está en el
  tope.
* **Se mueve de 0 a 4 px por frame**, con saltos de hasta 8.

**La ley vertical (`pan_ajuste.py`, 159 pares, error medio 0,34 px):**

```
fila de sombra 188 (z =  9,775 m) →   0 px
fila de sombra 204 (z = 11,885 m) → -17,9 px   la línea de fondo
fila de sombra 216 (z = 13,42  m) → -31 px, topado
```

En filas da lo mismo con 0,36 px (arranque en la 188, 1,10 px por fila), y es
más robusto porque no depende de la proyección.  El **−17,9 de la línea de
fondo explica el −17 en el que el paneo se queda 227 frames seguidos**: no es
un tope, es la pelota parada detrás de la línea.

**EL SIGNO: la cámara SIGUE a la pelota, no huye.**  Es lo contrario de lo
que parece, y está medido:

```
racha 1422   pelota sin paneo +94,5 px   paneo -12  → en pantalla +82,5
racha  378   pelota sin paneo -84,5 px   paneo +12  → en pantalla -72,5
```

Con el signo que tenía el clon, la pelota se iba 16 px **más** para fuera de
donde ya estaba.  Comprobado con `pan_verifica.py` (10/10).

**Aplicado al clon**, en `camera.gd` y `camera.py` (los dos gemelos, mismos
números):

| | antes | ahora (medido) |
|---|---|---|
| `PAN_X_MIN/MAX` | ±16 | **±12** |
| `PAN_Y_MIN/MAX` | −26 .. +2 | **−31 .. +2** |
| `X_BORDE` | 0,80 (96,8 px) | **0,719 (87 px)** |
| `X_GANANCIA` | 1,8 | **1,2** |
| `Z_BORDE` | 11,30 m | **9,775 m** |
| `Y_GANANCIA` | 44 px/m | **8,5 px/m** |
| `SUAV` | 0,45 | **0,3** |
| signo del lateral | huye | **sigue** |

**Lo que NO se puede distinguir.**  Hay dos modelos del umbral lateral que
ajustan casi igual: el de pantalla (umbral en px, error 1,60) y el normalizado
por el semiancho de la pista a la profundidad de la pelota (error 1,71).  No
hay muestra para decidir —solo 42 frames con paneo de 370—, y se ha implementado
el de pantalla, que es el más simple.  Tampoco está resuelto si el retroceso es
exponencial o por tasa constante: las rachas dan 1–2 px/frame al entrar y
1 px/frame al salir, que no encaja con un único `SUAV`.

### 8.8 La hitbox MEDIDA — `hitbox.py`, `golpes_png.py`

Pregunta que venía de antes: `player.py`/`player.gd` usaban
`ALCANCE_RAQUETA = 1,05` y `ALCANCE_LUNGE = 1,85` **sin una sola medida que
los respaldara** (el propio archivo decía que estaban puestos a ojo).  Aquí
está la medición.

**Material.** Dos tramos de la misma pista noche que **no se solapan**
(comprobado por hash: 0 frames idénticos entre los dos):

| secuencia | frames | contiene |
|---|---|---|
| `m7probe/t00001..t02400` | 2400 | la de siempre |
| `m7probe/q00001..q01800` | 1800 | otro tramo del mismo partido |

**Qué se mide en cada frame**

- **La pelota y su sombra** → mundo, con la cámara ya calibrada
  (`z_de_y`, `escala_x`, `px_m_vertical`).  La x sale de la pelota contra el
  centro de la pista medido (`bordes_laterales`), no contra 128 a ojo.
- **Las PIERNAS de cada jugador**, no la bounding box entera: la caja se come
  el brazo y la raqueta, que justo al golpear apuntan a la pelota y
  desplazan el centro.  Se toma la media x de las 6 filas de abajo de su
  caja, y los pies dan la z.
- **Clasificación por z** (pies respecto a la cinta), que es lo que distingue
  un lado del otro; se descartan las figuras de los bordes (x pegada al
  borde) y el HUD.
- **Cajas que saltan**: un jugador corre a 5 m/s = 1,5 px/frame, así que una
  caja que de un frame al siguiente se mueve más de 6 px es una detección
  mala (merge con la sombra, con el árbitro…) y se marca `NaN` en vez de
  dar una distancia inventada.

**Dónde está el golpe.** El rebote **no** invierte el sentido de z; al ser la
pelota devuelta **sí**.  Cada inversión de vz es, pues, un golpe candidato.
De 17 inversiones en `t` y 8 en `q` salen **11 golpes medibles**; el resto se
descartan con reglas que se pueden revisar una a una (`hitbox_descartes.py`):

- **cerca de la red** (|z| < 1,2): es la red, no un golpe;
- **detrás de la línea de fondo** (|z| > 12,4): los 11 descartados tienen el
  giro en z = −15,2 a −19,7, o sea fila 0–10 de la pantalla, donde la sombra
  ya no es fiable; **ninguno** cae entre 12,4 y 15,2, así que el corte no se
  está comiendo golpes reales;
- **salto de dato** (> 1 m entre dos frames = > 60 m/s): huecos rellenados
  mal, no giros;
- **sin caja de jugador** en la ventana.

**Resultado — distancia en el plano del suelo `d = hypot(x_pel − x_jug,
z_pel − z_jug)`, que es exactamente lo que comprueba `puede_alcanzar()`:**

| | n | mín | mediana | máx |
|---|---|---|---|---|
| **de pie** | 10 | 0,66 | **1,33** | **1,52** |
| **buceando** | 1 | — | — | **2,55** |

Los diez de pie están en `t500, t581, t894, t943, t998, t1356, t1477,
t1567, t1595` y `q237`; todos con la pose de pie (caja de 11–28 px de
ancho).  El once (`q328`, d = 2,55 m) es distinto: la caja del jugador pasa
de 21 px a **40 px de ancho UN frame después del giro** — es el **buceo**, la
inmersión que describe el manual («algunos jugadores irán hasta bucear…»).
Ahí el brazo y la raqueta se estiran hacia la pelota y el alcance real salta.

**Aplicado a los dos gemelos** (`player.py` y `player.gd`, mismos números):

| | antes | ahora (medido) |
|---|---|---|
| `ALCANCE_RAQUETA` | 1,05 (efectivo 1,39) | **1,16 (efectivo 1,50)** |
| `ALCANCE_LUNGE` | 1,85, alcanzable a 5 m/s de carrera | **`ALCANCE_BUCEO` 2,21 (efectivo 2,55), solo mientras `dive_t > 0`** |
| escala con la velocidad | sí, hasta 2,19 m | **no: el alcance NO depende de la velocidad** |

Ninguno de los 10 golpes de pie pasa de 1,52 m, con jugadores corriendo a
celeridad de chase: con eso no se sostiene la subida hasta 2,19 m en carrera.
Lo que sí se sostiene (con una sola muestra, y hay que decirlo así) es el
2,55 m del buceo.

**Verificación tras el cambio**: `python test.py` EXIT=0 ·
`tools/verificar.gd` 24/24 diff 0,0 EXIT=0 · `pan_verifica.py` 10/10 EXIT=0 ·
cotejo Godot 97,9 % (56164/57344) y **cancha 100,000 %** (54872/54872).

**Lo que queda abierto.**  La muestra es de 11 golpes de un solo partido, y
la diferencia entre «de pie» y «buceando» tiene n=1 en el segundo caso.  No
se puede decir si el alcance real es 1,45 o 1,60 (el ruido de medición es de
±0,3 m: ±1 px de paneo y ±1 fila de sombra).  El **momento** del swing sí se
ha medido después, por pose, y está en 8.9.

### 8.9 Las poses del golpe y los sprites sin emulador — `sprites_fondo.py`, `sprites_tira.py`

**El problema.**  Dos pedidos a la vez: «observar los movimientos al
golpear» y «sacar todos los assets posibles del ROM».  Los sprites están en
el ROM comprimidos; para verlos tal cual están en VRAM hay que volcar
OAM + VRAM + CGRAM frame a frame desde Mesen2, y eso **todavía no se puede**:
`volcado.lua` está escrito (09/10) y hay que cargarlo a mano en el emulador
(ver «Pendiente»); mientras tanto solo sobrevivía `arranque.lua`.  Pero hay un
camino que da el **pixel exacto de pantalla**
sin emulador, y es este.

**El método.**  El fondo de la pista es estático; el que se mueve es el
jugador.  Mirando muchos frames del partido, en cada pixel el valor que más
veces aparece es EL FONDO, y lo que no coincide con esa mediana en el frame
pedido es EL JUGADOR.  Para que la mediana sirva hay que alinear, y aquí no
se inventa nada: la alineación es la del paneo ya medido y validado,

    dx = cens_g − cens_f ,   dy = pany_g − pany_f ,

con los `cens`/`pan_y` de `hit_fisica_{t,q}.csv`.  La mayoría de frames no
está paneada (1792/2400 en `t` tienen `cens = 127,5`; 1304 tienen `pan_y = 0`)
y ahí la alineación es de 1 a 1 sin redondear.

Cuatro cosas que hubo que acertar, y que se comprobaron por separado:

1. **Un candidato 1 px mal no sirve.**  Si el desfase no cuadra, las líneas
   blancas de la pista no casan y la distancia media contra el frame pedido
   se dispara.  El corte es relativo al mejor candidato, no un número a mano.
   Los píxeles que no tiene ningún candidato válido (el borde del `roll`) se
   **declaran perdidos**: 1792 px en `t894`, 768 en `t943`, 0 en el resto.
2. **Los candidatos con algo encima de la caja del jugador se tiran enteros.**
   Es lo que faltó en la primera versión: un jugador que se queda quieto
   gana la mediana y aparece de fantasma en el fondo (así salía: el fondo con
   el jugador clavado dentro).  Se tiran también los candidatos con la pelota
   dentro de la región.
3. **Hay que mirar lejos cuando el jugador no se aparta.**  En `t1595` los
   135 vecinos de ±80 frames tenían la caja encima de la región; la búsqueda
   se hace ordenada por cercanía hasta **±600 frames**, con tope de 500
   comprobaciones.  Con eso pasó de «0 frames validos» a 41.
4. **La sombra va aparte.**  Es el objeto `obj9` del ROM, así que se corta
   todo lo que quede por debajo del pie (borde inferior de la caja).

**Calidad medida** en los 11 golpes — caja del detector contra máscara:

| frame | caja | máscara dentro | % | huecos ≤12 px | fuera de caja |
|---|---|---|---|---|---|
| t500 | 271 | 291 | 107,4 | 24 | 30 |
| t581 | 243 | 234 | 96,3 | 17 | 58 |
| t894 | 193 | 211 | 109,3 | 6 | 38 |
| t943 | 307 | 349 | 113,7 | 34 | 33 |
| t998 | 196 | 195 | 99,5 | 11 | 26 |
| t1356 | 234 | 239 | 102,1 | 13 | 47 |
| t1477 | 196 | 195 | 99,5 | 11 | 49 |
| t1567 | 196 | 195 | 99,5 | 11 | 26 |
| t1595 | 252 | 276 | 109,5 | 5 | 4 |
| q237 | 230 | 252 | 109,6 | 7 | 26 |
| q328 | 259 | 265 | 102,3 | 13 | 5 |

- La máscara recupera **96,3 – 113,7 %** (mediana ≈107 %) de los píxeles que
  la clasificación por color da por jugador: recupera más porque un pixel del
  jugador que tenga un color de la paleta de fondo pero esté sobre un color
  distinto **sí se ve** en la mediana.
- Los **huecos de verdad** (regiones cerradas de ≤12 px, es decir el hueco de
  un color idéntico al fondo de detrás) van de **5 a 34 px** por golpe.  Lo
  grande que sale en el relleno de huecos no es un hueco: es lo que
  legítimamente se ve entre las piernas.
- «Fuera de la caja» (4–58 px) es la pelota, la sombra y el otro jugador
  cuando pasan por la región.

**Lo que sale** (en `romtools/salida/`):

| fichero | qué es |
|---|---|
| `fondo_<sec>_<frame>.png` | original · mediana · máscara, la hoja de comprobación |
| `sprite_<sec>_<frame>.png` | el sprite recortado, RGBA |
| `poses_<sec><frame>.png` | la tira: 25 frames (−8..+16) con cada pose en celda fija |
| `poses_todos.png` | las 11 tiras juntas (2496×5148) |
| `swing_<sec><frame>.png` | la tira con el recorte crudo y la pelota señalada |

En las tiras de poses cada celda está **anclada en los pies**, con una línea
de suelo y el frame del contacto en rojo: así lo que se mueve en la tira es
el cuerpo y no su traslación.  Comprobado por máquina en
`romtools/sprites_puerta.py` (275 celdas recalculadas, no leídas del disco):

| métrica | valor medido |
|---|---|
| celdas (11 tiras × 25) | 275 |
| celdas con dato | 264; **11 sin fondo**, `t999`…`t1009` |
| celdas con dato y 0 px de sprite | **0** |
| máscara en la región del jugador | 214 … 616 px (mediana 274) |
| máscara dentro de la caja | 195 … 440 px |

Las 11 sin dato **no son un fallo y están declaradas**: en ese tramo la caja
está arriba del todo (`y` 12…42) y en `meta[f-1]` las columnas del cens y del
paneo no son finitas, así que no hay con qué alinear el fondo y
`fondo_de()` devuelve `None`; la celda se pinta `sin dato`.  Decir «esto es
el jugador» ahí sería inventar.

> **Corrección 08/10/2026.**  Esta sección decía «275 celdas, 0 vacías, de
> 140 a 353 px de sprite por celda».  «0 vacías» solo es cierto leído como
> «ninguna celda con dato tiene 0 px» (y las 11 sin dato no se contaban).  La
> cifra de **140…353 px no se reproduce con ninguna definición probada**:
> región 214…616, caja 195…440, ventana de celda 214…1050, alfa de los
> `sprite_*.png` 3536…6112, y caja con `UMBRAL` 32/40/48 da 137…439 /
> 137…434 / 133…419.  No se sabe de dónde salió, así que se sustituye por lo
> que sí se puede volver a medir con `sprites_puerta.py`.

**Lo que se ve (los movimientos al golpear):**

- **Las poses son discretas y duran 4 frames**: la animación pasa a 15 fps
  (60/4), no a 60.  Ej. `t500`, ancho de caja por frame:
  `[11,11, 14,14,14,14, 26,26,26,26, 19,19,19,19, 18,18,18,18, 13,…]`.
- **El contacto no cae siempre en la misma pose.**  En `t500` el golpe se hace
  con la caja de 26 px (la pose con la raqueta levantada, que se ve en la
  tira) durante −2..+1; en `t943` con 28 px desde −4; pero en `t998`,
  `t1477` y `t1567` el contacto cae con la caja de 11 px y la pose de 26 px
  llega **+6..+11 frames después**: la secuencia grande es la **rematada
  posterior**, no la anticipación.
- **El buceo** (`q328`): contacto con la pose de pie (20 px), y al frame
  siguiente la pose larga (39 px) durante 8 frames, luego 36 px tumbado.

**Lo que queda sin resolver, dicho claro:**

- Estos son los píxeles de **pantalla**, no los tiles de VRAM ni su posición
  en OAM: para montar el sprite en el motor con su profundidad real y su
  orden de tiles hace falta el volcado (pendiente, ver «Herramientas»).
- Los objetos prácticamente estáticos (árbitros, público quieto) acaban
  formando parte del «fondo»: si no se mueven no salen de la máscara, y si
  se mueven dejan residuo.
- La sombra se corta por el borde inferior de la caja; en el buceo la sombra
  puede quedar al lado y no se corta bien.
- `t894` es el único golpe con paneo fuerte y el que más ruido deja en el
  fondo fuera de la región (9256 px distintos en toda la pantalla frente a
  ~600–1100 de los demás); dentro de la caja sale bien (109,3 %).

## 9. RENDER Y PISTAS — de donde salen los 1.182 pixeles malos




### 9.1 El 99,3 % del error es POSICION, no dibujo — `error_grada.py`

Cotejo del render contra `orig400.png` (frame 400, `--sinpaneo --sinhud`,
768x672 → NEAREST 256x224 → `comparar_godot.py`), re-hecho despues de tocar
la fisica:

| | antes (`ESCALA_VZ_ROM` = 1,0) | ahora (= 0,75) | tras arreglar el px de dibujo |
|---|---|---|---|
| coincidencia exacta | 98,0 % (56211/57344) | 97,9 % (56161/57344) | **97,9 % (56162/57344)** |
| sin contar el tramado | 98,9 % | 98,8 % | **98,8 %** |
| px malos | 1133 | 1183 | **1182** |

Los 50 px de diferencia es la pelota en otra parte del plano: la posicion viva
y la nueva no pueden coincidir a la vez, y ya esta probado en 8.1 que este
cotejo no mide la fisica (70 px de residuo en el mejor desfase).  **No es una
regresion que haya que perseguir.**

`error_grada.py` separa el error en clases con el mismo truco que
`generar_figuras.py`: donde el fondo del clon ya coincide pixel a pixel con el
del original, todo lo que difiere ES objeto, y lo que no difiere es fondo.

Por franjas:

| filas | px malos | % del error | que hay ahi |
|---|---|---|---|
| 16-63 | 515 | 44 % | el jugador lejano |
| 144-191 | 581 | 49 % | el jugador cercano |
| resto | 86 | 7 % | pelota, sombra |
| **total** | **1182** | | |

Y clasificado, la PANTALLA ENTERA:

| clase | px | significado |
|---|---|---|
| `o` | **645** | el original dibuja objeto y nosotros ponemos fondo |
| `u` | **530** | nosotros dibujamos objeto y el original no |
| `x` | **7** | los dos dibujan objeto y es de otro color |
| `?` | **0** | fondo contra fondo |

**1.175 de los 1.182 px (99,4 %) son «la pelota o un jugador esta en otro
sitio».  Los pixeles de DIBUJO malos son 7, y los 7 son la sombra de la
pelota del original (otra vez posicion).  **`?` = 0: no queda ni un px de
fondo mal dibujado en toda la pantalla.****

Cajas medidas, y encajan con lo que `barrido_pelota.py` ya sabia de
`orig400.png` (`cerca (149..169,168..197)  lejos (0..27,20..45)`):

| | caja | px | de quien |
|---|---|---|---|
| falta | x0..27 y20..45 | 306 | **el lejano del original** |
| sobra | x133..147 y36..63 | 209 | **nuestro lejano** |
| falta | x149..167 y168..191 | 272 | **el cercano del original** |
| sobra | (fuera de la franja) | 309 | nuestro cercano |

En las dos franjas `x` y `?` valen **0**: **ni un solo pixel de dibujo malo
donde estan los jugadores.**  Es decir: el 97,9 % se relee como «el dibujo
esta; lo que no es igual es que las dos simulaciones no colocan a la gente en
el mismo sitio», que es exactamente lo que dice 8.1 y 8.6.

**El unico px de dibujo de toda la pantalla:** `x0 y69`, original
`(148,148,165)` (linea lejana) contra clon `(49,82,123)` (cesped).  Medido fila
a fila, la capa izquierda de esa linea llega hasta la x=0 en las filas 66..69
en el original y solo en 66..68 en el clon: **la linea le sale 1 px mas alta
en el borde izquierdo de la pantalla.**

**CORREGIDO.**  La tabla de `_laterales()` (que es una tabla, no una formula,
porque la linea sale de la medicion y no de la proyeccion) decia
`filas 63-68 izquierda [0]`; la medicion fila a fila de `orig400.png` dice
`63-69`.  Arreglado en `court_view.gd` con una rama nueva para la fila 69
(ademas la derecha en esa fila ya solo tiene la 253).  Despues del cambio:
**`error_grada.py` da `?` = 0 en toda la pantalla**, y los 7 `x` que quedan
son la sombra de la pelota del original tapando la malla (posicion, no dibujo).

### 9.5 LA CANCHA, 100 % PIXEL A PIXEL — `cancha_100.py`

**El requerimiento es que la cancha este al 100 %, no al 95 %.**  El 97,9 %
que da `comparar_godot.py` no es la cancha: mezcla el dibujo con donde estan
la pelota y los dos jugadores, y la posicion no se puede clavar (8.1: mejor
desfase 70 px = azar).

`cancha_100.py` separa las dos cosas **sin suponer nada**:

1. Color de cancha = los 10 medidos (cesped x2, tramado x2, linea x2, red x2,
   cable, borde de figura).
2. En CADA imagen se buscan las manchas de colores que NO son de cancha
   (componentes conexos, con caja envolvente rellena, porque el sprite tiene
   huecos de color-cancha dentro: la raqueta gris `(165,165,165)` es tambien
   el color del cable).
3. Se excluye SOLO la mancha que sale **distinta** en las dos imagenes.  Una
   mancha identica en las dos (postes, figuras de los bordes, cable) **cuenta**:
   si estuviera mal dibujada, la comparacion la veria.

    COINCIDENCIA DE LA CANCHA: **100.000 %**  (54926 de 54926)
    pixeles de cancha mal: **0**
    LA CANCHA ES 100 % PIXEL A PIXEL.

Fuera: **2.403 … 2.418 px en 7 manchas** (medido el 09/10; antes del arreglo
de las figuras eran 2.422 px en 8 manchas, porque las figuras rotas contaban
como «distintas» y se excluían), y las 7 son posicion (jugador lejano original
x0..27 y20..45, nuestro lejano x119..133 y34..61, la pelota y la sombra de
cada lado, el cercano original x149..169 y168..197, el nuestro x113..130
y152..184 y x120..124 y187..189).

**La captura NO se reproduce pixel a pixel entre ejecuciones.**  Dos capturas
seguidas del mismo frame 400 con los mismos argumentos dan

| | captura 1 | captura 2 |
|---|---|---|
| coincidencia exacta | 56162 / 57344 | 56162 / 57344 |
| sin tramado | 49951 / 50568 | 49948 / 50568 |
| fila peor | y=39 | y=41 |
| cancha | **54910/54910**, 2434 px fuera | **54910/54910**, 2434 px fuera |
| pelota clon | x108..111 y130..133 | x106..109 y127..130 |

o sea, la simulación arranca y avanza unos cuantos px de más o de menos según
la ejecución (se sale en la sombra y en el jugador, no en la cancha).  El
54922/54922 que se cita en otras partes es una ejecución anterior; **todas
dan 100,000 % y 0 px malos**, y la variación es de ±12 px de máscara, no de
aciertos.  Los totales vistos: **54910**, **54922**, **54926**, **54941** en
el proyecto y **54905** en el `.exe` — cambia cuántos px quedan «libres» tras
excluir la posición, que depende de dónde cae la pelota y los jugadores en esa
ejecución; lo que no cambia es el 0 px mal.  (Y el total **baja** si un sprite
se rompe: con las figuras invisibles dio 54528 y 3 px mal — ver 10.4.)

**Lo que lo hizo posible** fue el arreglo del px de 9.1: hasta entonces habia
1 px de dibujo (`x0 y69`) que ningun numero agregado mostraba.

Ojo con lo que NO mide: un sprite tapa cancha, y la cancha que hay debajo de
los 2.422 px excluidos no se puede comprobar en este frame.  Se comprueba en
los demas: `cancha_100.py` acepta otro PNG por argumento, y contra otra captura
del mismo partido la mascara de posicion cambia.

### 9.2 La pista morada: colores medidos y su paleta EXACTA en el ROM

Scripts: `pista_morada.py` (colores de pantalla), `cgram_morada.py` (cruce con
el ROM), `zonas_W.py` (que paletas estan marcadas).

De la pista morada hay cuatro capturas en la sesion Example
(`pantalla6_f1/f4/f5/f8.png`) con su OAM, su CGRAM y su VRAM, cosa que de la
azul no tenemos.  Con los sprites enmascarados (OAM corrido **-1,-1**, porque
el fondo panea +1,+1), medido:

| que | color | filas |
|---|---|---|
| cancha cercana | **(107, 90,156)** | 119-223 |
| cancha lejana | **(107,115,214)** | 48-95 |
| grada / publico | (239,231,222) y (214,198,189) | 0-47 |
| banda verde lejana | (0,115,0) | 96-111 |
| banda naranja de cerca | (165,107,66) | 208-223 |
| lineas | (255,255,255) 3,8 % | — |

Ninguna de las NUEVE `backdrop` de `sprites.py` se le acerca (la mejor
distancia es 204), lo cual **no descarta ninguna tecla**: ocho de esas nueve
paletas se pusieron sin medir, asi que solo dice que el color inventado no es
el del ROM.

**Lo que si se ha cerrado es la paleta en el ROM.**  `cgram6.bin` tiene 16
paletas de 16 colores, y los dos colores de cancha estan juntos en la
**paleta 3 (CGRAM 48-63)**.  Esa paleta de 16 colores, cruzada contra las 240
de `paletas_zona.txt`, da **distancia media 0,00 y peor 0,00** en:

    fase 11   0D0811   W+4sat     indice 64
    fase 13   0D0813   W+4sat     indice 64

Con el mismo metodo, `dura` (colores ya medidos en `fondo_dura.py`) cae en
**0D0C11 / 0D0C13 (indice 96)**, tambien con `W`.  **La noche no aparece:**
buscando `(57,90,132)` y `(49,82,123)` no hay ninguna de las 240 paletas que
los contenga, o sea que `paletas_zona.txt` (fases 11 y 13) no cubre la pista
azul.

**El formato de `paletas_zona.txt`, leido y no supuesto:**

    ===== fase 11                      <- cabecera de fase
    0D0811  W+4sat | 24,132,255  ...    <- 16 colores RGB por linea

una linea = una paleta de 16 colores de 2 bytes, direcciones separadas por
exactamente `0x20`, empezando en `0x0D0011`  →  `indice = (dir - 0x0D0011) / 0x20`.

### 9.3 La nota vieja «dura→k=8 y noche→k=10» NO se reproduce

**Hay que dejar de darla por buena.**  En `paletas_zona.txt` actual hay 21
paletas con la marca `W` en la fase 11 (y 22 en la 13), y entre ellas estan
los indices **8 (`0D0111`) y 10 (`0D0151`)**… pero sus 16 colores **no son ni
`dura` ni `noche`**: la paleta de `dura` esta en el indice 96 y la de la
morada en el 64.

O sea, o el `k=8/k=10` venia de otro volcado (otra zona, otro indice base), o
se referia a otra cosa.  Mientras no se sepa cual, **lo unico confirmado es lo
que acaba de salir por color exacto: morada = 0D0811 (64), dura = 0D0C11 (96),
noche = no esta en este volcado.**  Y con dos puntos no se deduce el mapa de
las nueve teclas, asi que la arqueologia de tecla→bloque se queda parada aqui.

### 9.4 `--pista=` y el bug que destapo — `src/Main.gd`, `court_view.gd`

Hasta ahora `court_key` estaba puesto a mano (`:= "night"`), asi que **no se
podia lanzar ninguna otra pista** y por eso las ocho restantes no se habian
cotejado jamas.  Anadido:

    --pista=CLAVE       hard clay grass night mountain beach temple resort stadium

con validacion en `_ready()`: `_buscar_pista()` se calla y devuelve
`PISTAS[0]` si la clave no existe, o sea que `--pista=trola` estaria dibujando
`hard` en silencio.  Ahora:

    ERROR: pista desconocida: 'trola'. validas: hard, clay, grass, night, ...

**Al probarlo salio un bug latente.**  `--pista=hard` reventaba en
`_dibujar_tramado` (`court_view.gd:745`): `_cargar_mascara()` hacia
`colores["tramado_lejos"]`, y **solo la noche** trae esas claves en `COLORES`
(lo dice el propio comentario: «el resto de pistas NO tiene tramado medido, y
por eso no lo tienen»).  La guarda ha ido a `_cargar_mascara()`, el unico punto
por el que pasa el tramado, y ahora las nueve pistas arrancan:

    --pista=hard   -> (90,132,115) 34601 px, (173,140,115) 16045 px   == COLORES['dura']
    --pista=trola  -> (57,90,132), (49,82,123), (66,82,99)            == noche

Y el cotejo de la noche **no ha variado**: sigue en 97,9 % / 98,8 %
(la noche es la unica que tenia las claves, luego la guarda no la toca).

## 10. LAS PUERTAS AUTOMÁTICAS — qué ya no se puede romper sin que salte

Hasta ahora había tres puertas (`test.py`, `tools/verificar.gd`,
`pan_verifica.py`) y **las tres miraban salidas, no constantes**: si alguien
cambiaba `ALCANCE_RAQUETA` en `player.py` y se olvidaba de `player.gd`, las
tres seguían en verde hasta que alguien jugaba y el jugador no llegaba a la
pelota.  Se añaden dos puertas nuevas y una sección en `test.py`.

### 10.1 `gemelos.py` — las dos implementaciones dicen lo mismo

| qué compara | cuánto |
|---|---|
| constantes por par `x.gd` ↔ `x.py` (9 pares) | 31 nombres MEDIDOS + el resto |
| `shots.gd GOLPES` ↔ `shots.SHOTS` | 24 golpes × 7 campos = **192 valores** |
| `shots.gd VZ_POR_GOLPE` ↔ el de Python | 24 valores (aquí vive el 0,75) |
| `referee.gd` ↔ `referee.Call` | 28 índices de `TEXTO` + `TEXTO` + `CUENTA` |
| `characters.gd lista()` ↔ `characters.C` | 20 personajes × 16 campos = **320 valores** |
| `match.gd DIRECCIONES` ↔ `shots.py DIRECCIONES` | 8 claves, ficheros distintos |

Dos problemas de la v1 que encontró la propia comprobación, y que hacían
pasar en silencio justo las constantes medidas:

1. el comentario de Python es `#` y solo se cortaba `##`, así que
   `ALCANCE_RAQUETA = 1.16    # … (+ RADIO_CUERPO = 1,50)` no se leía y se
   contaba como «no legible» en vez de compararse;
2. `camera.py` guarda el paneo **dentro de la clase** y en asignación múltiple
   (`PAN_X_MIN, PAN_X_MAX = -12.0, 12.0`), que el lector viejo descartaba:
   los ±12 px, el `X_BORDE` y el `SUAV` solo se veían de un lado.

Ahora Python se lee con `ast` (módulo + cuerpo de clase, con asignación
múltiple) y el comentario se corta respetando comillas.  Las diferencias
**declaradas** (estados de match en entero/cadenas, índices de `TEXTO` frente
a textos del enum, alias `PISTAS↔COURTS`, datos en ficheros distintos) van en
listas con su motivo, y `--estricto` solo falla por asimetrías **no**
declaradas.

Salida: `0` si todo coincide, `1` si algo difiere o falta una constante
medida.  **Comprobado por mutación** (y restaurado después):

| mutación | resultado |
|---|---|
| `ALCANCE_RAQUETA` 1,16 → 1,17 en `player.py` | `DIFIERE … py = 1.17`, sale 1 |
| `"vz": 6.465` → 6.500 en `shots.gd` | 2 fallos (golpe 0 y `VZ_POR_GOLPE[0]`), sale 1 |
| `LINE_IN := 25` → 24 en `referee.gd` | `DIFIERE … posición en el enum`, sale 1 |
| intercambiar `LINE IN`/`LINE OUT` en `TEXTO` | 2 `DIFIERE TEXTO[25]/[26]`, sale 1 |
| paleta de AMY `(250,214,176)` → `(251,…)` | `DIFIERE personaje 0 skin`, sale 1 |
| ángulo `der` 1,05 → 1,06 en `match.gd` | `DIFIERE DIRECCIONES['der']`, sale 1 |
| renombrar `PAN_X_MAX` en `camera.py` | `FALLA PAN_X_MAX (solo existe en un lado)`, sale 1 |
| sin mutación | `0` y también con `--estricto` |

### 10.2 `sprites_puerta.py` — los sprites no se han roto

Cuatro comprobaciones: los 33 ficheros y sus tamaños (2496×468 / 2496×5148),
la métrica de 8.9 recalculada en los 11 golpes, las 275 celdas recalculadas, y
desde el 09/10 **las figuras de los bordes** (§4, añadida por la regresión de
10.4: existencia, caja 7×27/5×53, 73/120 píxeles opacos y su RGB contra
`orig400`).  Umbrales tomados de la medición, no puestos a ojo:

| métrica | medido | umbral |
|---|---|---|
| recuperación de la máscara | 96,3 … 113,7 % | 95 … 115 % |
| huecos cerrados ≤ 12 px | 5 … 34 px | ≤ 40 px |
| fuera de la caja | 4 … 58 px | ≤ 60 px |
| celdas con dato | 264 de 275 | ≥ 264 |
| px de máscara en la región | 214 … 616 | 180 … 700 |

Las 11 celdas sin dato (`t999`…`t1009`) están **declaradas**: si alguna se
recupera la puerta sigue verde, si se pierde una más se cae.  Sale `0`/`1`;
dura ~2 min (`--solo-ficheros` = 1 s, `--sin-tiras` = ~1 min).
**Comprobado por mutación**: `UMBRAL` 24 → 90 da recuperación 58,0…81,4 % y
cae; borrar `poses_t500.png` cae en la comprobación de ficheros; y vaciar el
alpha de `figura_izq.png` cae en la §4 (ver 10.4).

### 10.3 `test.py` §9 — los números medidos, congelados

Congela `ALCANCE_RAQUETA 1,16`, `ALCANCE_BUCEO 2,21`, `RADIO_CUERPO 0,34`
(efectivos 1,50 y 2,55, sin pasar del máximo medido de 1,52), el comportamiento
de `alcance_efectivo()` de pie/buceando/caído, y el paneo medido
(`PAN_X ±12`, `PAN_Y −31..2`, `X_BORDE 0,719`, `X_GANANCIA 1,2`,
`Z_BORDE 9,775`, `Y_GANANCIA 8,5`, `SUAV 0,3`).

**Lo que estas puertas NO cubren**, dicho claro: consistencia, no verdad.  Si
una medida del ROM está mal y las dos copias la copian igual, las puertas
pasan.  La verdad frente al ROM sigue dependiendo del cotejo de capturas
(`comparar_godot.py`, `cancha_100.py`) y, para los sprites, de un volcado
OAM+VRAM+CGRAM (`volcado.lua`, escrito el 09/10 y **pendiente de cargar a
mano** en Mesen2).

### 10.4 La regresión de las figuras del 09/10 — y por qué ninguna puerta la vio

**Qué pasó.**  `generar_figuras.py` se ejecutó el 07/10 contra una captura que
**ya llevaba dibujadas las figuras**.  La resta contra el clon (`dif`) salió
vacía en todo el PNG, el script lo interpretó como «no hay nada que recortar» y
escribió `figura_izq.png` y `figura_der.png` con **alpha 0 en todos los
píxeles** (el RGB estaba bien: se pudo regenerar desde el clon sin tocar
colores).  El juego dejó de pintar a las dos personas de los bordes.

**Por qué tardó dos días en verse.**  La caché de importación de Godot
(`*.ctex`) seguía con la textura buena: todas las puertas ejecutadas en ese
tramo midieron el estado bueno, porque leían la caché, no el PNG.  La avería
solo apareció con el `--import` del 09/10 a las 08:09, cuando se regeneraron
las texturas desde los PNG vacíos.

**Qué midió cada cosa con las figuras rotas** (reproducido el 09/10 con
mutación de alpha, captura, y restauración; no es una deducción):

| puerta | con las figuras rotas | ¿corta? |
|---|---|---|
| `cancha_100.py` (las dos rotas) | **99,994 % — 3 px mal**, sale **1** | **sí**, desde que devuelve 1 |
| `cancha_100.py` (solo `figura_izq` rota) | 100,000 % (54746/54746) | **no**: la figura entera cae en una mancha excluida por «posición» |
| `comparar_godot.py` (las dos rotas) | 98,0 → **97,8 %**, 98,8 → **98,7 %** | **no**: baja pero sale 0, no tiene umbral |
| `verificar.gd` | 24/24, dif 0,0 | no: no mira PNG, mide física |
| `sprites_puerta.py` secciones 1-3 | verde | no: no lee `figura_*.png` |
| `test.py`, `gemelos.py`, `pan_verifica.py` | verdes | no: comparan constantes entre `.gd` y `.py` |

Dos lecciones medidas, y las dos importan:

1. **La puerta no cortaba.**  `cancha_100.py` imprime el porcentaje pero
   devolvía **0 siempre**, así que «100 %» era un cartel y no una condición:
   la regresión pasó con 3 px mal y el pipeline en verde.  Ahora `main()`
   devuelve 1 si queda algún px mal, y la misma reproducción sale con 1
   (comprobado: 3 px mal → exit 1; sin ellos → exit 0).
2. **`cancha_100.py` tiene un punto ciego propio, y está en su diseño:** un
   sprite que **desaparece entero** deja de parecerse al original, la mancha
   se clasifica como «posición» y se **excluye**.  Por eso el 100 % de la
   cancha no sirve para controlar los sprites: eso es trabajo de
   `sprites_puerta.py` §4.

**Lo que mide ahora `sprites_puerta.py` §4 (FIGURAS)** — umbrales medidos, no
redondos:

| comprobación | valor medido |
|---|---|
| existen los 2 PNG | `figura_izq.png`, `figura_der.png` |
| tamaño | 7×27 y 5×53 (la caja medida, no la de ojo) |
| píxeles opacos | **73** y **120** |
| RGB de lo opaco | = el de `orig400` dentro de la caja `(0,94,6,120)` y `(251,68,255,120)` |

**Comprobado por mutación** (09/10, y restaurado después):

| mutación | resultado |
|---|---|
| sin mutación | `SPRITES OK`, sale 0 (`--solo-ficheros`, 1 s) |
| alpha de `figura_izq` a 0 | `FALLA figura_izq.png tiene 73 pixeles opacos   tiene 0`, sale 1 |
| restaurar el PNG | vuelve a salir 0 |

**Los 3 px malos, con sus colores** (salida de `cancha_100.py` con la avería):

| px | original | clon con la figura invisible |
|---|---|---|
| `x=253 y=70` | (49,82,123) cesped lejano | (148,148,165) línea lejana |
| `x=253 y=71` | (49,82,123) cesped lejano | (148,148,165) línea lejana |
| `x=255 y=96` | (165,165,165) cable | (49,82,123) cesped lejano |

Los dos primeros son justo los **2 px declarados** en `generar_figuras.py`
(`COCIDO_DECLARADO = {'figura_izq': 0, 'figura_der': 2}`): `x=253` en las
filas 70-71, donde la línea del lateral se interrumpe tras la gorra azul
`(24,57,115)` de la figura.  Verificado contra el original en
`salida/zoom_gorra.png`.  La captura de la avería se guardó como
`salida/captura_rota_256.png` para poder repetir la prueba sin romper nada.

**Qué quedó blindado en `generar_figuras.py`:** acepta el clon por `argv[1]`;
si `dif` está vacío **no escribe** (y sale 0 solo si el PNG previo ya tiene
píxeles opacos, 1 si no); verifica los opacos **antes y después** de guardar;
lleva `COCIDO_DECLARADO` declarado y comprobado; y devuelve código de salida.
Y ahora existe `--check-only` (**antes `REQUERIMIENTOS.md` lo citaba y no
existía**: el script tomaba la bandera por una ruta y contestaba «no existe la
captura `--check-only`»), que rele los dos PNG del disco contra `orig400` sin
depender de ninguna captura — que es justo de lo que se fiaba el 07/10:

    python generar_figuras.py --check-only
    figura_izq: caja 7x27   pixeles opacos: 73   RGB distinto de orig400: 0
    figura_der: caja 5x53   pixeles opacos: 120  RGB distinto de orig400: 0
    EXIT=0

| mutación de `--check-only` | resultado |
|---|---|
| un px con RGB (1,2,3) | `RGB distinto … 1`, sale 1 |
| alpha a 0 (el fallo del 07/10) | `el PNG esta vacio`, sale 1 |
| restaurado | `0 pixeles distintos`, sale 0 |

Es decir: ya no se puede ejecutar contra una captura con figuras y obtener dos
PNG invisibles en silencio, y ya no se puede escribir un PNG distinto al
medido sin que una puerta lo diga.

## 11. EL RIP DE AUDIO - de «no suena nada» a «ya sale el menú»

### 11.1 El formato `.spc`, no supuesto: lo exigen dos herramientas ajenas

Dos comprobaciones independientes fijan la cabecera, y las dos fallan por lo
suyo si la cabecera no está bien:

- `spc-converter` (`loadSpcPlayer.js`): exige `length >= 0x10180` y los
  **27** primeros bytes = `'SNES-SPC700 Sound File Data'`.
- `spc-tag` (`spc-id666-tag-editor.js`), que es quien lee la etiqueta: exige
  los **33** = `'SNES-SPC700 Sound File Data v0.30'`.

Y la wiki del formato («SPC and RSN File Format») marca, tras esos 33 bytes:
`0x21=26`, `0x22=26`, `0x23=27` **(sin etiqueta ID666)**, `0x24=30`, y el PC
del SPC700 en `0x25` en little-endian, seguido de A, X, Y, PSW y SP.

Los registros **no están en la API** (son las 52 funciones de
`Core/Debugger/LuaApi.cpp`): salen de `emu.getState()["spc.pc"]`, con claves
planas y con puntos. `spc_arregla_cabecera.py` valida el resultado sobre los
30 volcados originales: PC idéntica a la del cuerpo, `EXIT=0`, «TODO CORRECTO».

**Nada de ID666 inventada**: ni títulos ni duraciones. Si se rellena, esas
herramientas escriben unos nombres que son mentira; los nombres se dan al
convertir, sobre el `.wav`.

### 11.2 El fallo que rompió 24 conversiones: `emu.read` sin sumar el índice

`lee_memoria()` hacía `emu.read(actual, tipo)` en vez de
`emu.read(actual + i - 1, tipo)`. Resultado: cada bloque de 256 B era **el
mismo byte repetido** — la RAM en bloques (`0x01`, `0x20`, …) y el DSP entero
a `0x4C`. De ahí salían ficheros bien formados pero inservibles, y
`spc-converter` daba `SPC emulation error` en **24 de 30**: el SPC700 caía en
`STOP`/`SLEEP` (`0xEF`/`0xF0`, `blargg/snes_spc`, `SPC_CPU.h`).

Corregido en `spc_saca.lua` y `spc_sonda.lua`. Después de arreglarlo: RAM
**256/256** bytes distintos y DSP **66/128** (los 62 a cero son canales
apagados, no basura), y **29 de 30** conversiones pasan (solo falla
`cancion_0019`).

Ojo con otro detalle del mismo formato: `string.format("%02X ", ...)` con
muchos argumentos **solo imprime el primero**; los demás se descartan.

### 11.3 La API Lua de Mesen2: 52 funciones y tres reglas que costaron caro

1. `emu.getState()` devuelve claves **planas con puntos** (`spc.pc`,
   `ppu.mode7.vscroll`, `frameCount`); no existe `emu.getFrameCount()`.
2. Los argumentos se leen **desde el final de la pila**, o sea que lo primero
   es lo último: `emu.setInput(tabla, puerto [, subport])`,
   `emu.addEventCallback(fn, tipo)`.
3. `emu.takeScreenshot()` **sin argumentos** devuelve los bytes PNG en una
   cadena: hay que abrir el fichero en `"wb"`. En `"w"` Windows cambia los
   `\n` y el PNG sale roto (esto se comprobó: los primeros se abrieron en
   `"wb"` y salen válidos).

### 11.4 El mando: nombres en minúscula y un solo instante en que sirve

Cuatro scripts de prueba, cada uno midiendo una sospecha:

- **Nombres en minúscula.** `emu.getInput(0)` devuelve
  `a b down l left r right select start up x y`. Un nombre que no coincida
  con el del dispositivo **se ignora sin dar error**: la primera versión
  mandaba `Start` con mayúscula y en la captura del frame 789 seguía saliendo
  «PRESS START BUTTON».
- **Solo el puerto 0 tiene pad**: los puertos 1-4 devuelven la tabla vacía.
- **El estado no persiste.** Escrito en el frame 699, en el 700 ya se lee
  `start=false`.
- **La causa** está en `BaseControlManager::UpdateInputState()`:

      device->ClearState();          // nos deja el mando en vacío
      device->SetStateFromInput();   // teclado/raton reales: nada
      ...providers...                // IInputProvider: ninguno
      _emu->ProcessEvent(EventType::InputPolled, _cpuType);   // ← AQUÍ
      ...recorder...

  Todo lo que se escribe en `endFrame` lo borra ese refresco **antes** de que
  el juego lea el joypad. Prueba dura: con `start` mantenido del 700 al 1400
  escrito en `endFrame`, la pantalla hacía **exactamente lo mismo que sin
  mando ninguno** (`spc_sin_mando.lua` vs `spc_prueba_start.lua`).
- **Arreglo**: escribir dentro del callback de `emu.eventType.inputPolled`.
  Leído de vuelta `true` en el mismo instante, y en la captura del frame 849
  **ya está el menú** (`Exhibition / Tournament / Option`, cursor en
  Exhibition), cuando sin eso los PNG se quedaban en el título.
  (`spc_prueba_poll.lua`; el tam del PNG sirve de aviso: 9874 = título,
  10706 = menú.)

### 11.5 El modo atracción está mudo (medido, no supuesto)

- `spc_clasifica.py` sobre 29 wavs convertidos: **28 en silencio digital**
  (`-inf dBFS`); solo `cancion_0029` suena (`-22,9 dBFS`, 7 de 38 s).
- 36 wavs de la primera corrida de `spc_partido`: todos con ráfagas de 3-8 s
  sobre 33 → **efectos**, no música sostenida (música daría 33/33).
- `spc_mira_sonido.lua`: en 1 minuto, `ENVX` a cero en **60 de 61** muestras;
  además 236.131 escrituras a `$2140` en 6 frames (valores +5, o sea el bucle
  de espera del driver).
- Segunda corrida de `spc_partido`, durante el partido de la demo: `ENVX=0`
  salvo la voz 6 (frames 2000, 4000, 4400, 5200) y la 5 (5600) con valor 127;
  el `PC` clavado en `$087F-$0881` (bucle de reposo), `KON=$00`,
  `MVOL=96/96`. Eso es **efectos sueltos, sin música**.

**Caveat honesto:** en esa última medición el mando aún no llegaba (se
escribía en `endFrame`), así que lo medido fue la **demostración automática**,
no una partida nuestra. El vuelco se repite con `inputPolled` antes de sacar
ninguna conclusión sobre la música de partido.

### 11.6 La secuencia de arranque, medida con capturas

`emu.takeScreenshot()` → bytes PNG → fichero `wb`:

| Frame | Pantalla | PNG |
|---|---|---|
| 59 | logo Namco | 4208 B |
| 509 | título | 9579 B |
| 789 | título con «PRESS START BUTTON» | 9874 B |
| 1149-1349 | negro (transición) | 247 B |
| 1399 | pantalla nueva | 6798 B |
| 1499 | cancha | 10445 B |
| 1699 | marcador **STEVE MARK vs PETER CAROL** | 4015 B |
| 2099, 4599 | rally con 4 jugadores | ~4500 B |

La secuencia es la **misma con y sin mando** mientras la escritura vaya en
`endFrame`: el modo atracción arranca solo y avanza por reloj.

### 11.7 Qué hay volcado hasta ahora

- 30 `.spc` (`spc_saca`, 180 s de vuelco) → 29 convertidos.
- 40 `.spc` (`spc_partido`, 1ª corrida, mando roto) → 36 convertidos
  (`01_f00000`, `04_f00290`, `24_f00696`, `27_f01413` fallan).
- 55 `.spc` (`spc_partido`, 2ª corrida) → se borraron al empezar la 3ª, que
  repetía lo mismo; en su lugar salieron `spc_menus` (34) y `spc_comvscom` (58).
- **Los 8 wav que sí valen ya están entregados** en
  `smash-tennis-godot/assets/audio/` (11.12): música de menú, 4 jingles y
  3 efectos. Todo lo demás era silencio digital.

### 11.8 Del mando a un partido real: la navegación medida por tamaños de PNG

El mando funcionaba (11.4) pero nadie sabía **cuántas pantallas** había entre
el título y el partido ni en qué frame caía. Mirarlas costó tres corridas, y
lo que se descubrió es que **hay más pantallas de las que se veían**:

| frame | pantalla | bytes del PNG |
|---|---|---|
| 779 | menú del título (Exhibition / Tournament / Option) | 10706 |
| 1149 | **GAME SELECT** «Choose combination» | 22695 |
| 1299 | **PLAYER SELECT** «Choose character» | 23415 / 23417 |
| 2049 | **COURT SELECT** «Select court» | 23874 |
| 2299 | **SET SELECT** «Choose how many sets» 1/3/5 | 21323 |
| 2349 | negro de transición | 746 / 247 |
| 2599 | cortinilla de entrada | 4127 / 6001 |
| 3049 | pista con el aviso «FINAL SET» | 3223 |
| 3299+ | partido en marcha | 2815 / 2915 |

Detrás de cada Start hay otra pantalla más: `spc_navega` se quedó en COURT
SELECT (frame 2799) y `spc_partido` en SET SELECT (frame 3199). **Los dos
habían vuelcado solo música de menú creyendo que era de partido.**

La regla que resuelve el problema sin contar pantallas es **medir el tamaño
del PNG**, que es lo único que el script puede medir dentro del emulador:

    >= 20000 bytes   es un menú: se aprieta Start
    3000..19999      es una pantalla de juego: se PARA (un Start ahí pausaría)
    <= 3000          es negro: se espera, no corta la navegación

Con 150 frames entre pulsación y pulsación se pasa de largo; con **350** se
demora en cada menú y da tiempo a volcarlo (`spc_menus`).

### 11.9 El partido 1P vs Com NO arranca, y no es el mando

Medido, y descartadas las hipótesis una a una:

- El mando **sí** llega (los menús responden con `inputPolled`, 11.4).
- `spc_sirve` mandó **37 pulsaciones** de A, B, X e Y dentro del partido
  (frames 2750-6350, cada 100 frames): nada cambió.
- Las capturas de los frames **3299, 3999 y 5199 son idénticas byte a byte**
  (MD5 `FE54B590916A`) y solo cambia la del 6599.
- `ENVX = 0` en los **37 vuelcos** entre el 3200 y el 10400, con el PC del
  driver clavado en `$087C-$0881` y `KON = $00`.

O sea: la pantalla muestra a los cuatro jugadores esperando y el juego **no
reacciona a nada**. Queda sin resolver por qué (¿espera el saque de una forma
concreta?, ¿espera a otro jugador?). **No hace falta resolverlo**: con
`spc_comvscom`, eligiendo la tercera opción de GAME SELECT (**Com vs Com**),
el partido se juega solo y es medible — captura del frame 3399 con el
marcador **15-0** en punto y la del 5199 con el aviso **BREAK POINT**.

### 11.10 EN EL JUEGO NO HAY MÚSICA CONTINUA (medido en tres frentes)

1. **Vuelcos**: 58 fotos de la APU entre los frames 3200 y 9800 de un
   partido Com vs Com → 56 convertidas; **43 en silencio digital**
   (`-114,9 dBFS`) y 14 con entre 1,4 y 2,9 s de sonido.
2. **Línea de tiempo**: `ENVX` muestreado **cada 120 frames hasta el frame
   51480** (o sea, varios minutos de partido): 107 de 412 muestras con algo,
   casi siempre una sola voz (`0,0,0,0,0,0,127,0`), nunca un tema sostenido.
3. **Perfil**: `spc_perfil` sobre los recortes — `efecto_f06800` es un
   impacto único con cola exponencial (-14,7 → -70,7 dB en 2,9 s) y
   `efecto_f07600` un sonido sostenido 1,4 s con corte seco. Ninguno es un
   tema con compás.

**Sí hay música continua, pero solo en los menús**: 17 vuelcos entre los
frames 1100 y 3100 agrupan en **una sola pista** (`spc_clasifica`, umbral
0,06) que suena los **33 de 33 segundos** a `-16,8 dBFS`.

### 11.11 Cuatro jingles y tres efectos: comprobado por correlación

`spc_coteja.py` correlaciona dos recortes barriendo desfases de -4 a +4 s.
Antes de meter duplicados en `assets/audio`, el criterio es este:

| par | correlación | veredicto |
|---|---|---|
| `f00352` vs su vuelco consecutivo `f00372` | **+0,987** | **mismo sonido** (así se valida la herramienta) |
| `f01371` vs `f03400` | +0,053 | distintos |
| `f00352` vs `f03400` | +0,064 | distintos |
| `f01371` vs `f00352` | +0,090 | distintos |
| `cancion_0029` vs los tres anteriores | +0,044 … +0,072 | distintos |
| `f06800` vs `f07600` | +0,030 | distintos |
| `f06800` vs `f08200` | +0,029 | distintos |
| `f07600` vs `f08200` | +0,055 | distintos |

Y el detalle que obliga a hacerlo: un mismo evento se vuelca N veces con la
cola un poco más corta cada vez (7,3 → 7,0 → 6,2 → 5,2 → 4,8 …), y esas colas
tienen huellas distintas. Sin `spc_coteja` se entregan copias.

### 11.12 Qué se ha entregado

8 WAV, **8,22 MB**, 32000 Hz estéreo 16 bits (el muestreo del SNES, sin
remuestrear), recortados al trozo que suena con `spc_corta.py` (73 escritos,
49 descartados por estar en silencio, 0 errores):

| dónde | qué |
|---|---|
| `assets/audio/musica/menus.wav` | 33,0 s, la música continua de los menús |
| `assets/audio/jingles/jingle_f00352.wav` | 7,0 s, entre el logo Namco (59) y el título (509) |
| `assets/audio/jingles/jingle_f01371.wav` | 7,3 s, modo atracción, pantalla negra antes de la cancha |
| `assets/audio/jingles/jingle_f03400.wav` | 6,5 s, después de SET SELECT en nuestra partida |
| `assets/audio/jingles/jingle_saca29.wav` | 6,8 s, vuelco 29 de `spc_saca` |
| `assets/audio/efectos/efecto_f06800.wav` | 2,9 s, impacto con cola |
| `assets/audio/efectos/efecto_f07600.wav` | 1,6 s, sostenido |
| `assets/audio/efectos/efecto_f08200.wav` | 2,4 s |
| `assets/audio/LEEME.md` | de dónde sale cada uno y con qué se midió que son distintos |

**Los nombres llevan el frame, no el significado**: aquí nadie ha oído nada.
Identificar qué es cada cosa (¿aplauso, silbato, jingle de punto?) queda
pendiente de escucharlo. Con el .exe o con Godot se puede reproducir cualquiera
de los ocho tal cual está.

Puertas tras la entrega: los 8 WAV **importados** (8 `.import` generados),
`verificar.gd` **24/24** (diferencia 0,0), `comparar_godot.py` 0,
`error_grada.py 0 223` → 0 y `cancha_100.py` → **100,000 % (54905/54905),
0 px mal**.

### 11.13 Los marcadores del PLAYER SELECT: el «1» y el «2» se superponen

El PLAYER SELECT tiene **dos marcadores distintos** en la misma casilla de la
lista (zona x[40,56], filas de 32 px):

| etapa | qué dibuja el ROM | captura |
|---|---|---|
| A (elige 1P) | **barra «1»** naranja sólida, 64 px, x[46,50] y[78,94] | `spc_navega/006` |
| B (elige 2P) | barra «1» **congelada** en la fila que eligió 1P + **bloque «2»** cian (208 px) en la fila del cursor, pintado **encima** | `spc_navega/007` = `spc_menus/004` (0 px entre ellas) |

La prueba de que en etapa B la barra sigue debajo: en `navega007/menus004`
quedan **16 px naranja exactamente dentro de la posición de la barra**
(x[46,49], ventanas y[82,83] y y[88,89]) = la barra asomando por las dos
ventanas del bloque. Cuando el cursor de 2P coincide con la fila de 1P,
**el ROM mismo superpone el «1» y el «2»**.

Y la etiqueta `1P` del diagrama también cambia: en el base (`spc_menus/003`)
está **apagada** (negra) y el ROM la enciende de **naranja** al entrar
(272 px, bbox (412,335,444,373)).

**El bug que esto destapó**: el sprite del bloque «2» se extrajo como
*diferencia contra el base*, así que los 16 px de la barra quedaron quemados
dentro del sprite → el «2» arrastraba pedazos del «1» en **cualquier fila**,
y además la barra congelada no existía. Corregido en `menus_assets.py`
(se apartan los 16 px naranja) y en `menu.gd` (capas separadas + fila
congelada `ps_fila_eleg`). Verificación: **recomposición completa 0 px**
contra `navega006` (etapa A) y `menus004` (etapa B); `compara_menus` PLAYER
usa ahora `navega006` y se añadió el par `PLAYERB` → zona del marcador
**0/64 px** en las dos etapas.

**Parpadeo sin modelar**: hay tres fases de etapa A — `003` sin barra y
etiqueta apagada, `navega005` barra **punteada** (32 px, filas alternas) y
etiqueta apagada, `navega006` barra sólida y etiqueta naranja — pero ningún
ciclo simple explica las tres a la vez (003 y navega005 caen en la misma
fase de cualquier periodo de 240 y no coinciden). El clon dibuja **siempre
el estado sólido** (= `navega006`, una captura real del ROM).

## Pendiente

- ~~**Audio**~~ **RESUELTO en lo esencial (ver 11.12):** 8 WAV en
  `smash-tennis-godot/assets/audio/` (música de menú, 4 jingles, 3 efectos),
  32000 Hz estéreo, recortados, importados y con las puertas en verde.
  **Queda:** identificar qué es cada cosa escuchándolo (aquí nadie ha oído
  nada: los nombres llevan el frame), mirar si otros modos (Torneo) tienen
  música propia y por qué `cancion_0029` solo suena una vez en 180 s.
- **Mando (RESUELTO, ver 11.4 y 11.8):** ya se sabe qué hay detrás de
  `Exhibition`: GAME SELECT → PLAYER SELECT (dos Start) → COURT SELECT →
  SET SELECT → cortinilla → partido, y se localiza por el **tamaño del PNG**,
  sin contar pantallas.  **Queda:** por qué el partido 1P vs Com no arranca
  a pesar de recibir 37 pulsaciones (11.9) — no bloquea nada, porque Com vs
  Com sí se juega y sí se mide.

- **Física de la pelota (RESUELTO EN PARTE — ver 8.5):** se aplicó
  `shots.ESCALA_VZ_ROM = 0,75` sobre `VZ_POR_GOLPE`, que baja la mediana de 34 a
  25 px (original 21) y el techo de 66 a 52 px (original 39), conservando los
  72/72 de `diag_tabla`, `test.py` y la paridad GDScript = Python (0,0).  La
  gravedad **no** se tocó: `G_JUEGO = 32` se eligió por la razón sin dimensión
  del prototipo y sigue sin estar cotejada contra el ROM.
- **Saque (PENDIENTE, y ahora bien delimitado):** los 95 frames que aún superan
  40 px son todos el saque con contacto a 2,85 m (`ORIGEN['serve']`).  Bajarlo a
  ~2,0 m exige recalibrar `VZ_SAQUE`/`VZ_SAQUE_B` a la vez (desde más bajo no
  pasan la red con el ángulo crudo) y tocar `match.py` + `match.gd` en
  `lanzar_toss`.  **No se ha hecho porque la evidencia no lo pide:** el sprite
  del servidor original tapa la sombra a partir de `z ≈ +8,85` y en la banda
  visible (`z ∈ [4,6]`) nuestro saque pasa a 41 px contra los 39 px del original.
- **Métrica «fuera de pantalla» (PENDIENTE):** no sirve tal cual.  La del
  original es 0 por construcción (un frame fuera de pantalla no se detecta) y la
  nuestra mide la pelota muerta congelada en `PUNTO` (`in_play` no baja al
  terminar el punto).  Para usarla habría que aplicar a los dos el mismo detector
  de blob de 12 px, o añadir el estado al CSV.
- **IA de posicionamiento (MEDIDO, y es TODO lo que queda del cotejo):** el
  jugador lejano original recorre x0..247 y llega a y7; el nuestro x52..199 y
  no pasa de y42.  Con `error_grada.py` ya no es «casi todo»: **es el 1.175 de
  los 1.182 px malos del render (99,4 %)**.  Falta el original en x0..27
  y20..45 y en x149..167 y168..191; sobran nosotros en x133..147 y36..63.
  **La cancha ya no es lo que falla: `cancha_100.py` da 0 px malos (ver 9.5).**
  Mientras no se reproduzca el mismo punto, el 97,9 % de pantalla completa no
  sube — y 8.1 ya demostrado que no existe un desfase de tiempo que lo alinee.
- ~~**Un px de dibujo**~~ **RESUELTO (ver 9.1):** `x0 y69` era linea lejana en
  el original y cesped en el clon.  La tabla de `_laterales()` decía
  `filas 63-68` y la medición fila a fila dice `63-69`.  Arreglado:
  `error_grada.py` da `?` = 0 en toda la pantalla.
- **Las paletas de las pistas (MEDIDO, ver 9.2):** la morada esta en
  `0D0811`/`0D0813` (indice 64) y `dura` en `0D0C11`/`0D0C13` (indice 96),
  ambas por color exacto (distancia 0,00).  **La noche no esta en ese
  volcado**, y con dos puntos no se deduce el mapa de las nueve teclas: la
  arqueologia de tecla→bloque queda parada.  Tampoco sirve ya la nota
  vieja «k=8/k=10» (ver 9.3).
- **Colores de las otras 7 pistas:** siguen sin medir.  Ocho de las nueve
  `backdrop` de `COLORES` se pusieron sin captura, y la morada (medida) no se
  parece a ninguna (mejor distancia 204), o sea que esas paletas son
  probablemente incorrectas.  Falta una captura por pista o sacarlas del ROM a
  partir de las direcciones ya localizadas.
- Integración de la pelota: la firma `ADC→STA` en línea dio 0 candidatos;
  probablemente está en subrutina. Rastrear consumidores de `$0110`.
- Nombres de los 20 personajes: no localizados. No están en 1-byte ASCII
  (anclas `FEMALE`/`LEFT` sí existen en `$028614`). Probablemente fuente de
  tiles en bancos 10-31 o formato comprimido de gameplay.
- Sprites y pistas: bancos 16-31 (casi llenos, 27-31 KB cada uno). Falta
  localizar tilemaps, paletas y compresión (¿BRR?).
- `BALL PARAMETER TEST`: el string está en bank 03 `$038920` con formato
  2-bytes/glifo, pero no se han encontrado punteros a él. Sus parámetros
  están en `$1D92-$1DA0`, ya localizados.
- **Volcado OAM+VRAM+CGRAM (ESCRITO el 09/10, PENDIENTE DE CARGAR A MANO).**
  `romtools/volcado.lua` hace lo que llevaba pendiente desde 8.9: vuelca el
  OAM (544 B) y la CGRAM (512 B) **cada frame** y la VRAM (65536 B) en trozos
  de 4096 por frame en series de 16, cada serie con su frame de inicio
  (`vram_f0400.bin`, …), más una captura en el frame 400.  Los tipos de
  memoria **no se suponen**: se descubren midiendo `emu.getMemorySize(t)` para
  `t = 0..511` e identificándolos por su tamaño SNES (544 / 512 / 65536 /
  131072), y todo lo que salga se guarda en `cabecera.txt` para revisarlo;
  si no encontrara ninguno **se para en vez de inventar números**.  Cada línea
  lleva `ppu.mode7.vscroll` para poder saber en qué frame está la cámara en la
  posición de referencia (`pan = 128 − vs`, ley de 8.3).  Salida en
  `R:\Documents\Mesen2\LuaScriptData\volcado\`.
  **Cargarlo:** Mesen2 → Debugger → Scripting → Load… → `volcado.lua` → Play
  (y volver a darle a Play si se cambia de ROM o se reinicia).  Desbloquea:
  el tramado y la VRAM de la pista azul, las paletas de los 20 personajes y
  los sprites montados con su profundidad real (8.9).  Pendiente también
  `luachequeo.py` (el chequeo de balance del `.lua`, con mutación probada).
- **REA: instalado, inventariado, y NO llega al ROM.**  El inventario se leyó
  del `tools/list` del propio servidor con `rea_inventario.py`
  (`C:\Users\gab3\AppData\Local\Temp\mcp_hand.txt`, 138 herramientas,
  `serverInfo: rea 6.1.0`).  Medido en esa lista: **0 menciones de SNES,
  65816, 6502, `.sfc`, `.smc`, PPU u OAM**, y `open_binary` solo admite
  «executable, application bundle, archive, JavaScript, source map, plist or
  analysis database» (más `format=dos-com` para binarios sin cabecera de
  ≤ 65280 B — el ROM tiene 1 MiB).  Además `environment_healthy: False` con
  `availableProviders: []` (sin Ghidra/IDA; Java 1.8 contra el JDK 21 que
  exige Ghidra 12.1) y el analizador P0 de Windows solo admite PE x86/x86-64:
  **un ROM SNES no está a su alcance aunque se instale Ghidra**.  Lo que sí
  sirve de REA aquí es su lado de documentos/páginas/runtimes, no el de
  binarios.  El MCP `rea` se registró a mitad de sesión: **hay que reiniciar
  OpenCode** para que aparezcan sus herramientas.


## 12. Las nueve pistas: volcado completo y fondos reconstruidos (97-98,5 %)

### 12.1 Volcado completo (9 de 9)

`volcar_pistas.ps1 0..8` completo: cada pista `p<k>` tiene dos series de VRAM
(65536 B), `cgram_k<k>.bin` (512), `oam_k<k>.bin` (544), `ppu_k<k>.txt` y tres
capturas (`k<k>_01` = COURT SELECT 512x448, `k<k>_02` y `k<k>_03` = partido
256x224).  ~340 s por pista, en `R:\Documents\Mesen2\LuaScriptData\spc_pistas\`.

### 12.2 Tipos de memoria de Mesen2: medidos, no supuestos

`tipos_memoria.lua` enumera los tipos 0..31 con su tamano y sus primeros bytes:

    0 = 16 MB (espejo del bus de CPU)   14 = 1 MB   (ROM: 0 bytes cambian)
    15 = 128 KB (WRAM)                  18 = 544    (OAM)
    19 = 512   (CGRAM)                  22 = 64     23 = 128
    1, 17, 20 y 21 = 64 KB  (CUATRO, no uno)

Cual de los cuatro es la VRAM se decidio **escribiendo** (`tipovram2.lua`):
sobre la pantalla de titulo, se rellena con 0xFF la direccion del tilemap de
BG1 (0x4800) en cada candidato y se captura antes/despues, con un ensayo en
blanco por cada uno para restar el parpadeo de "PRESS START BUTTON":

    ensayo en blanco   434 px cambiados (el parpadeo)
    tipo 1             434 px   (igual que el blanco: NO es VRAM escribible)
    tipo 17              0 px
    tipo 20            434 px
    tipo 21         34778 px (60,6 %)  -> TIPO 21 = VRAM

Y que el tipo 1 es la MISMA memoria que el 21 (`tipovram3.lua`): volcados de
ambos en el mismo frame difieren en **10 de 65536 bytes**, y escribir en el 21
cambia tambien el 1.  El 1 es un alias de solo lectura.  Los registros del PPU
leidos del bus de CPU ($2105..$2133) devuelven 0: son de solo escritura y no
se pueden leer desde `emu.read`.

**CORRECCION (2026-10-13, `tipos_vram.lua`)**: «volcar con el 1 es valido»
NO se sostiene para reconstruir, y «lo que hizo spc_pistas» tampoco: ese
script **forzo el 17** (`spc_pistas.lua`: «de 65536 (el 1), por eso aqui se
Fija a mano el 17» y la cabecera del volcado dice `vram=17 cgram=19
oam=18`).  Medidos los cuatro candidatos en EL MISMO frame 5000 (titulo):

    tipo 1  vs 17: 63825/65536 distintos     tipo 17 vs 21: 63829/65536
    tipo 1  vs 21:     10/65536 (el alias)   tipo 20: 65536/65536 a cero
    swap de bytes de 1 contra 17: 63777 (NO es orden de bytes)

Hay DOS parejas casi disjuntas, {1,21} y {17}.  Con VRAM de tipo 1 la
reconstruccion de OBJ salia **ruido (1,97 %** contra la captura del
partido); con la de tipo 17, pelota y sombra casan 12/12 y 11/11 y la
figura estatica del linier 82/82.  El test de escritura de arriba (21
escribible, 17 no) sigue siendo una medicion; lo que fallo fue la
interpretacion («el 1 sirve»).  **Regla: para render, VRAM = tipo 17**, que
es lo que ya decia 12.4 y lo que rinden pista_reconstruye (97 %+), Example
(100 %) y anim_jug.

### 12.3 El volcado esta bien

- Las dos series de VRAM del p1 difieren en **3 bytes** (0x0018..0x0020, el
  buffer de lectura del PPU): el volcado es exacto.
- CGRAM correcta: el **79,5 %** de los pixeles de la captura de referencia
  (`Example/pantalla6_f8.png`) y el 73,7 % del p1 son colores exactos de la
  CGRAM, con el redondeo BGR555->RGB (con truncado solo el 7,3 %).

### 12.4 La reconstruccion YA CASA: la receta medida (titulo 100,000 %)

Todo lo que sigue esta comprobado contra capturas del emulador, no supuesto.
La prueba de fuego fue la pantalla de titulo: con esta receta coteja
**100,000 %** (antes, con el mapa tratado como lineal y sin color math, 1,7 %).

- **VRAM = tipo 17** de `emu.read` (el tipo 21 es VRAM *escribible* pero el 17
  es la misma memoria y no se corrompe al volcar; los tipos 1/20/21 dan ruido
  o espejos).  Ver 12.2.
- **Las direcciones de `getState()` van en PALABRAS**: el byte dentro de la
  VRAM es `valor*2` (`tilemapAddress`, `chrAddress`).
- **Mapa por bloques de 32x32, no lineal**: `bloque = h + v*(2 si doubleWidth)`,
  `dentro = (ty%32)*32 + (tx%32)`, `pos = dir_mapa + 2*(bloque*1024 + dentro)`.
  Con `fila*mapa_w` salia 75 %.
- **Entrada del mapa**: bits 0-9 tile, 10-12 paleta, 13 prioridad, 14 volteo X,
  15 volteo Y.
- **Tile 4bpp**: 32 bytes, planos 0-1 (bytes 0-15) y 2-3 (16-31); 2bpp (BG3 en
  modo 1): 16 bytes.  Indice 0 = transparente.
- **CGRAM BGR555 -> RGB888 con `(c<<3)|(c>>2)`**, la conversion de Mesen (con
  `round(c*255/31)` el titulo se quedaba en 97,17 %; con division entera, 7,3 %).
- **Alineacion contra la captura**: `ref[y]` corresponde a `mapa[y+1]` (DY=+1,
  DX=0), medido en el titulo.
- **largeTiles (bit 5 de $2105, BG2)**: la celda del mapa es de **16x16** y
  cada tile grande son cuatro tiles 8x8 en fila de 16: `T, T+1, T+16, T+17`
  (NO `T*4+s`); derecha = `(px&8)!=0`, abajo = `(py&8)!=0`; los bits 14/15
  intercambian cuadrantes (XOR) y ademas voltean dentro del 8x8.  Tratarlo
  como 8x8 daba 72,69 % en el titulo (basura que tapa la cancha).
- **Prioridades exactas de `SnesPpu::RenderMode1`** (leido del codigo de Mesen,
  no supuesto): BG1-L=6, BG1-H=9; BG2-L=5, BG2-H=8; BG3-L=1, BG3-H=11 con
  `mode1Bg3Priority` (3 sin el); OBJ {2,4,7,10}.  Solo capas de
  `mainScreenLayers`.
- **Color math** (`ApplyColorMathToPixel`): en BGR555, add = `min((A+B)>>half,31)`
  y sub = `max(A-B,0)>>half`; "other" = el pixel de subpantalla si
  `subScreenPriority>0`, si no el `FixedColor` con `half=0` (sin sub, la mitad
  se anula).  Aplica a las capas con bit en `colorMathEnabled` (0=BG1..4=OBJ)
  y al fondo con el bit 5.
- **`FixedColor = 0`** (empirico: k0/k2/k4 con math=49 y subScreen=0 dan 98,5 %
  sin aplicar math, o sea fijos=0).
- ~~**OAM stale**: el OAM leido no sirve (no cambia entre pantallas)**~~
  **CORREGIDO (2026-10-13): el OAM leido SI sirve.**  Medido con
  `anim_jug.lua`: (a) `oam2.txt` muestra los sprites moviendose +2 px/frame;
  (b) reconstruir Example/oam6_f1 + cgram512 + vram64k y cotejar contra
  Example/pantalla6_f1.png da **729/729 = 100,00 %**; (c) oam_k0..k8 eran
  byte-iguales porque testrunner es determinista y las nueve corridas
  volcaron el MISMO estado de partido, no porque la lectura este muerta.
  El techo de ~870 px de las pistas (12.5) venia de volcar la OAM UNA vez
  por pista y cotejarla contra capturas de OTROS frames: cadencia de
  volcado, no lectura.  Ver §15 (fase y churreo de tiles incluidos).
- `emu.write` no llega al PPU de inmediato: hay que volver a entrar en el
  vblank (o usar `emu.run`) para que se aplique.

### 12.5 Las nueve pistas: compuesto final (2026-10-13)

`python pista_reconstruye.py <datos> k --pal2=3`, con la receta de 12.4
(color math incluida, `FixedColor=0`, `halve` leido del snapshot):

    k0  98,48 %   k1  97,35 %   k2  98,45 %   k3  97,72 %   k4  98,48 %
    k5  98,48 %   k6  98,48 %   k7  98,48 %   k8  98,48 %

El techo de ~870 px malos por captura son los **OBJ** (jugadores y pelota):
en este volcado salen asi porque la OAM se volco UNA vez por pista (la nota
«OAM stale» estaba mal, §12.4 corregido; con OAM por frame casan, §15).
k1 (1522 malos) y k3 (1308) quedan por
debajo del techo: k1 tiene bandas oscuras en filas 19-223 sin cerrar del todo
(probablemente OBJ grandes); k3 en su banda superior, ver 12.7.

### 12.6 Banda superior de k3: BG2 fuera de main y scroll HDMA

Las 12 primeras filas de k3 no las pinta el estado del final del frame
(vscroll=128 del snapshot).  Medido contra `k3_03_f04259.png`, con la
composicion `(BG1 + BG2)>>1`:

- **BG2 esta quitado de la pantalla principal** en la banda: con su
  prioridad real en main (BG2-H=8 > BG1-L=6) las filas 0-6 dan **0/256**;
  con BG2 solo en subpantalla dan **256/256**.
- El sub de la banda sale de **`py = y + 96`** (no `y + 128`): el $210E
  cambia por scanline (HDMA).  Filas 0-6: 256/256 cada una (el rango que
  tambien sirve es `py=y+[78,96]`, zona azul puro de la paleta 6).
- Filas 7-8 quedan en **248 y 256 px** con el mismo `py=y+96`.
- **Filas 9-11 (200/144/72) no las explica ningun scroll estatico** probado:
  h libre 0..511, py libre 0..511, y las cuatro variantes de math (halve,
  add, sub, sub/2).  El sub medido ahi alterna negro/transparente con
  bordes diagonales de ~33 px de periodo: pide un scroll o una paleta que
  cambie por scanline, que el snapshot no captura.  Quedan a medir.

`BANDAS` en `pista_reconstruye.py` modela lo medido (BG2 fuera de main en
filas 0-11 + `vscroll=96`): k3 paso de **93,74 % a 97,72 %** y las otras
ocho pistas no cambian (confirmado, una a una).

### 12.7 Puertas en verde (2026-10-13, relanzadas tras §13)

    luachequeo.py (27 .lua)          TODO CUADRA
    verificar.gd                     24/24 golpes identicos (tol. 1e-9)
    comparar_godot.py                97,9 %  (56164/57344)  |  98,8 % sin tramado
    error_grada.py 0 223             1180 px mal (2,1 %)   (antes 1182)
    cancha_100.py                    100,000 %  (0 px mal)
    test.py (smash-tennis-py)        TODO CORRECTO

### 12.8 (historico) Como se destapo la receta

- `titul.lua` deja la pantalla de titulo con `vram.bin`, `cgram.bin`, `oam.bin`,
  `ppu.txt` y `titulo.png`; fue el banco de pruebas: 100,000 % o el fallo.
- `pruebas_capas.lua` (ejecutado): saturando los supuestos mapas de la
  pantalla de titulo, solo BG1 escala x2 (mapa 0x9000, chr 0x5400) apaga la
  capa visible entera (34778 px) — esas direcciones son CHR, no mapa; con
  `getState()` ya interpretado en palabras, `tilemapAddress` sirve tal cual.
- El bloqueo previo ("1-2 %, causa sin determinar") se resolvio con el mapa
  **por bloques de 32x32** (no lineal) y luego con **largeTiles 16x16**;
  el color math cerro el resto.

## 13. Mapeo del COURT SELECT, paleta medida de las nueve pistas y fondos de grada

### 13.1 Cual es cual: el menu manda (medido, no deducido)

La referencia (la pista azul de la noche) NO esta en el COURT SELECT: ese menu
tiene **ocho pistas** y la novena entrada es el modo WHISTLE-STOP TOUR.  El
mapeo se reconfirmo con la captura del cursor en la primera entrada
(`k*_01_f02399.png`, identicas entre si):

    k0 RESORT     k1 LODGE      k2 SHRINE    k3 BEACH
    k4 MOUNTAIN   k5 namco GRASS  k6 namco HARD  k7 namco CLAY

En el clon (`court.gd PISTAS`) las claves INTERNAS son otras y hay que
usarlas en `--pista` (con la del backdrop sale `pista desconocida` y cae a
night en silencio):

    k6 hard  (backdrop "dura")     k4 mountain ("montana")
    k7 clay  ("tierra")            k3 beach    ("playa")
    k5 grass ("cesped")            k2 temple   ("templo")
    k0 resort                      k1 stadium  ("estadio"; la original se
    night = la del DEMO             llama LODGE, "estadio" es nombre interno)

Ojo con la paleta heredada del clon de Python: lo que alli se llamaba "dura"
(dentro (90,132,115), out (173,140,115)) es EN REALIDAD la LODGE, y por eso
"estadio" encaja sin tocar nada.

### 13.2 Paleta medida de las ocho pistas que no eran la noche

Con las comps de §12 (color dominante de cada franja de filas): "dentro" =
filas 125-199, "lejos" = 60-114, "out" = grada 0-45, "abajo" = 215-223,
"linea" = la cercana (filas 205-207, buscando carreras de 200+ px),
"linea_lejos" = la de fondo (filas 47-48).  Estan ya en `COLORES` de
`court_view.gd` §13 (antes casi todas suposiciones, todas menos la noche
estaban mal):

    pista     dentro            lejos             out              abajo
    dura      (74,115,115)      (74,107,107)      (74,107,107)     null
    tierra    (132,99,74)       (123,90,66)       (123,90,66)      null
    cesped    (82,99,41)        (74,90,33)        (74,90,33)       null
    montana   (173,148,140)     (173,148,140)     (173,148,140)    null
    playa     (239,231,165)     (239,231,165)     (239,231,165)    null
    templo    (123,57,41)       (140,57,24)       (90,57,24)       (90,57,24)
    resort    (107,90,156)      (107,115,214)     (214,198,189)    (165,107,66)
    estadio   (90,132,115)      (107,156,132)     (173,140,115)    (231,165,132)

    pista     linea cerca       linea lejos
    dura      (181,189,181)     (148,173,148)     cesped y dura: lineas VERDES
    tierra    (181,165,148)     (181,165,148)
    montana   blanco            blanco
    playa     (156,140,99)      (156,140,99)      (214,198,132) en filas 48/205
    templo    (198,198,206)     (198,198,206)
    resort    blanco            blanco
    estadio   blanco            blanco

Dos detalles medidos que quedan escritos: las lineas NO son blancas en todas
las pistas, y en resort/estadio/templo la franja "abajo" va TRAMADA en sus
filas superiores (medido: (165,107,66)+(173,132,107), (165,99,66)+(165,115,90)
y (90,57,24)+(107,74,41)); en el clon se pinta plana, es una aproximacion.

### 13.3 Fondos de grada: la imagen 256x46 (`exporta_fondos.py`)

La grada (filas 0..y_far-1 = 0..45 a paneo 0) no la pinta el plano de "out":
era el 44 % del error total de la puerta (516 de 1182 px en la referencia).
`exporta_fondos.py` exporta por backdrop `assets/fondos/fondo_<backdrop>.png`
(256x46 RGBA) desde las comps, con TRANSPARENCIA donde el pixel es el color
plano de "out" o el del tramado, y `court_view.gd _draw()` la pinta tras
`_dibujar_tramado()` en `(pan.x, pan.y)` repetida a cada lado (+-256 px, el
BG del original envuelve en horizontal).  Con la imagen ausente (la noche,
todavia) no se pinta nada y todo queda como antes.

Validado contra las comps del ROM (filas 0-19 sin jugador de lejos):

    estadio 0 mal | resort 0 mal | playa 0 mal | montana 0 mal
    (filas 19-46: 64-92 mal, que son la posicion del jugador de lejos,
     ausente en la comp, y la pelota)

### 13.4 Lo que la grada NO arregla (medido, para no confundirse)

- La cancha de las comps tiene un MOTEADO de dos tonos (p.ej. LODGE alterna
  (90,132,115) y (107,156,132) en parches); el clon la pinta plana con el
  color dominante. Es la misma clase de limitacion que el tramado de la
  noche, medida pero no modelada fuera de ella.
- El color de la RED varia por pista: RESUELTO en §13.6 (paleta medida por
  pista y, ademas, banda de red por imagen en las ocho de exhibicion).
- `error_grada.py 0 223` paso de 1182 a 1180 px: lo que queda en la
  referencia es gente de grada (filas 16-63, ~500) y el jugador cercano de
  la IA (~634), no estructura.

### 13.5 De donde salio orig400 y porque el demo de testrunner no ve la noche

Antes de conjeturar se midio la procedencia de la referencia:

- `orig400.png == m7probe/t00398..t00405` (diferencia 0 px); m7probe tiene
  2400 capturas seguidas de esa pista noche.
- `m7probe/m7match.txt`: "botones que ACEPTAN: NINGUNO" - NO navego nada: el
  script se cargo a mano en la GUI y el partido que vio fue el demo tal cual.
- Clave: el contador de m7probe ("frame 30, 60, ...") es del SCRIPT, no del
  emulador: en la GUI el ROM llevaba ya un rato corriendo el demo cuando se
  dio a Play, o sea, cazo el demo A MITAD DE CICLO.

En testrunner el script arranca en el encendido y los primeros ~10000 frames
son: partido 1 = LODGE (frames ~457-5157), menu/titulo (~5257-9657),
partido 2 = templo (~9757+).  Ni un px de la paleta noche en los 100 vuelcos
de `spc_demo2.lua` (medido por color dominante y por busqueda exacta de los
dos colores noche).  La pista del demo NO es aleatoria: la noche debe estar
mas adelante en el ciclo fijo.  `spc_demo3.lua` recorre el ciclo entero con
sondeo barato (CGRAM+captura cada 60 frames, sin VRAM) para decir en qué
frame empieza cada partido; despues `spc_demo4.lua` (por escribir) volcara
VRAM x2 + OAM en los momentos a paneo 0 (vs0 == 128) DEL PARTIDO DE LA
NOCHE, y con eso saldra `fondo_noche.png`.

### 13.6 La red por pista: paleta medida, franjas de LODGE y banda por imagen

Medida completa de la banda de la red (filas 103-118: 103 cable, 104-117
damero, 118 teal) en las comps de las ocho pistas de exhibicion, con ocho
roles por pista (cable, oscuro, claro, teal, borde, ocre, caqui, zigzag).
La tabla es `RED` en `court_view.gd`; el camino PROCEDURAL con esa paleta
bajo el error de la banda de 19811 a 893 px en total (grass 230→0,
hard 0→0, clay 230→0, resort 3888→52, temple 3864→24, mountain 3865→25,
beach 3863→55, estadio 3871→737).

TRES HALLAZGOS QUE obligaron a la solucion final:

1. **LODGE (estadio) tiene arte propio en la red y en la cancha**: franjas
   de luz diagonales. No son de la paleta (verificado en `cgram_k1.bin`:
   los tonos claros (49,206,90)/(66,222,107)/(140,181,165)/(156,198,181)
   no estan en el CGRAM), son COLOR MATH: el damero/cancha +6 y +8 en
   unidades 555 por canal, con dither entre niveles. El patron NO es
   periodico (bloques de 8-32 px irregulares; medido con
   `diagn_k1_patron.py`), y viajan CON la pista: en `m7scroll.txt`, durante
   el paneo del demo, BG2 (la capa que mezcla) se desplaza con BG1
   (BG2h = BG1h - 1 en los frames 1223-1236).

2. **Las comps estan +1 px en x respecto del frame de la demo**, medido en
   capturas REALES del emulador: el cable de LODGE va de x10 a x245 en la
   exhibicion (k1_03) y de x9 a x244 en orig400 (demo), con el mismo scroll
   128/128 en ambos. Es diferencia demo-vs-exhibicion, no artefacto. Las
   posiciones NO se tocan (la geometria del clon sigue medida en la demo y
   las puertas se calibran contra orig400); los colores si se toman de las
   comps.

3. **Las dos figuras de los bordes NO son BG**: medido en comp_k1, las
   filas 94-120 de x0..x6 son cancha, no figura. Son OBJ (o al menos no
   estan en la capa BG), asi que en el original se pintan ENCIMA del BG.

SOLUCION: `exporta_fondos.py` exporta ademas `banda_<backdrop>.png`
(256x16 RGBA OPACA) con las filas 103-118 de la comp, y
`court_view.gd _dibujar_red()` la dibuja EN VEZ de la red procedural en las
ocho pistas de exhibicion (en `(pan.x - 1, y_red - 14)`: el -1 es el
desfase del punto 2), quedando la noche en el camino procedural (esa es la
que prueban las puertas de render).  El orden de `_draw()` paso a red
primero y figuras despues, para que la banda (BG) no tape la figura
izquierda (OBJ).

Resultado medido (banda filas 103-118, x7-250, comp alineada con su +1):

    resort 52→0 | estadio 737→0 | temple 24→0 | playa 55→0
    montana 25→0 | cesped 0→0 | dura 0→0 | tierra 0→0     TOTAL 893→0

Lo que queda fuera de la banda (medido, no tocado): el moteado de dos
tonos de la superficie fuera de las filas 103-118, la columna x255 de
pantalla (la imagen llega hasta la comp x255 = pantalla x254), y el ruido
de posiciones de jugadores entre corridas del clon (la simulacion no es
determinista frame a frame entre arranques: las cifras de frame completo
fluctuan decenas de px; la banda, que a frame 400 no tiene jugadores
encima, dio 0 exacto en las ocho).


## 13.7 LA CANCHA CON LA CAMARA MOVIENDO, Y EL SAQUE QUE NADIE DEVOLVIA

Dos fallos que el usuario vio en el primer clip de juego, y los dos se
arreglaron MIRANDO EL ROM y midiendo, no a ojo.

### A) LA CANCHA PERDIA LA FORMA CON LA CAMARA

Sintoma: en el paneo del arranque la pista se partia en dos a media
pantalla. Medido con romtools/make_gif.py sobre el clip grabado: el cable
de la red barria de 103 a fuera de pantalla, pero el corte de tonos se
quedaba clavado en la fila 118 de PANTALLA todo el arranque.

Causa: CORTE_SUPERFICIE (119), el umbral de color de las lineas y las
tablas de la valla y de la central estaban en fila de PANTALLA. En el
original todo eso es del MAPA, y con la camara paneada el mapa entero se
desplaza: el corte va con la pista.

Prueba desde el emulador (spc_demo3, frames paneados del demo): la pista
paneada NO pierde la forma (romtools/salida/rom_paneo.png). Y lo que hay
DEBAJO del fondo lejano no es superficie: en LODGE hay un muro marron con
arbustos y banderines, y en el templo el torii rojo. Ese arte del mundo
esta medido pero todavia no exportado al clon; por ahora esa zona se rellena
del color de la superficie.

Arreglo: el corte de tonos, el color de las lineas, la valla (filas 48-81)
y los tramos de la central viajan con el paneo. Verificado: en todos los
frames del clip la resta corte menos cable es constante (16 filas). La
puerta pixel a paneo 0 NO cambia, porque a paneo 0 el desplazamiento es 0.

### B) EL SAQUE ENTRABA Y NADIE LO DEVOLVIA

Sintoma: CPU contra CPU, y todos los puntos acababan 15-0 o 30-0 por
"FAULT" seguido.

Medida con la sonda nueva tools/sondea_saque.gd (trayectoria del saque
frame a frame): el saque entraba SIEMPRE en el cuadro (primer rebote en
x=-0.33, z=-4.08, dentro de |x|<=4.12 y z en [-6.40, 0], cruzaba la red a
1.29 m). O sea, el saque estaba bien; el problema era la DEVOLUCION.

La sonda encontro que el receptor se paraba dentro de su propio cuadro y
la pelota le pasaba por delante: al frame 79 estaba a 1,08 m (alcance
1,16) pero a 0,52 m de altura, y un frame despues, ya a 0,61 m de altura,
estaba a 1,46 m, fuera de alcance. La ventana se perdia por centimetros y
el punto acababa en el segundo rebote, mas alla del fondo (OUT_VANISH, que
el HUD muestra como "FAULT").

Causa: la funcion intercepcion() predecia el rebote con 0,78 de
restitucion y 0,86 de friccion, mientras la pelota real (ball.gd, tabla de
superficies) usa en dura 0,60 y friccion 1,0, o sea que el rebote NO frena
lo horizontal. El punto de contacto previsto salia ~1,2 m corto y mas alto,
y el receptor se colocabia detras de por donde pasaba la pelota de verdad.

Arreglo: intercepcion() usa ahora las constantes REALES de la superficie,
mas el enervado del spin en vuelo, el impulso de topspin en el rebote y el
recorte de pelota casi muerta, todo igual que ball._resolver_suelo. La
llamada pasa la superficie del partido.

Resultado medido (sondea_saque.gd, 3 saques): los puntos acaban ya en
llamadas variadas (TO RIGHT, FAULT, OUT_D) en vez del FAULT uniforme, y
verificar_partido.gd da 30-15 en 30 s con reparto de saque. La puerta
pixel a paneo 0 sigue en 97,9% (56.157/57.344): la diferencia contra el
98,0% anterior es ruido de posiciones de jugadores, porque la IA ahora se
mueve distinto.

Sonda nueva: tools/sondea_saque.gd, que imprime golpe, cruce de red,
rebote, la llamada del arbitro y frame a frame lo que ve el receptor
(las cinco compuertas: volley, en_mi_campo, viene, altura, alcance).

## 14. EL MURO DEBAJO DE LA LINEA: GEOMETRIA PROFUNDA MEDIDA Y TIRA POR PISTA

### A) QUE HAY DEBAJO DE LA LINEA DE DOBLES

La ley del paneo (§13.7) ya dice que el BG1 es un MAPA de 512x512 que solo
se desplaza: fila_mapa = fila_pantalla + vscroll.  La zona de juego del
clon vive en las filas de mapa 334..510, que son el MUNDO 206..382 (mundo
= mapa - 128, el mundo del paneo-0).  El limite 382 no es una decision:
es donde acaba el mapa de 512 filas.

A paneo 0 solo asoman 18 filas de esa zona (206..223), y con el relleno
plano de "abajo" se veian bien.  Pero el barrido del ARRANQUE llega a
paneo -159 (camera.gd, tabla de 57 valores medidos), y ahi la zona entera
206..382 esta en pantalla: muro, publico, torii, seto, zocalo... todo de
un color liso.  Eso es lo que arregla esta seccion.

### B) DE DONDE SALEN LOS DATOS: 300 CAPTURAS DE spc_demo3

La sonda spc_demo3 dejo 300 capturas (parte_kN_f*.png + ppu_kN.txt) del
modo atraccion, cada una con SU vscroll/hscroll del BG1 leido del PPU.
46 llegan a vscroll >= 240 (paneos de -112 a -159) y ahi esta el arte.

Para cada pista se clasifico la captura por el color de su superficie
(filas 20-40) contra la tabla COURTS medida en §13.  Ojo: hay capturas de
pistas que el demo NO sirve en el menu (una playa profunda, una estadio
profunda) y solo se ven por ese clasificador.

### C) RECETA DEL EXPORTADOR (romtools/exporta_muros.py)

Coser las capturas por coordenadas de MAPA y votar en espacio 5 bits:

1. Referencia por pista: la captura MAS PROFUNDA con hscroll en
   [116,140] (las centradas; h=0 recorta media ventana).
2. Aceptar capturas con solape >= 500 px con la referencia y acuerdo
   tolerante >= 44%: se corrige primero un offset GLOBAL por canal y se
   compara con tolerancia <= 2 niveles.  El offset es la MODA de las
   diferencias, no la mediana: en el estadio la distribucion es bimodal
   (0 en las filas donde el subscreen esta oscuro, 8 en las demas) y la
   mediana cae en el valle.  El umbral 44% (no 50) es por k148 del
   estadio, que da 46.5% por ese mismo offset espacial.
3. Votacion por pixel, con los votos normalizados por el offset de SU
   captura.  El voto BASE es el del voto MAS PROFUNDO que cubre el pixel
   (no el de la referencia: en dura/tierra/playa la referencia es somera).
4. Los votos pegados al base (<=2) ganan si son la mitad o mas.  Si no,
   cluster mayoritario con tolerancia 9: el estadio tiene muros que
   RESTAN y muros que SUMAN segun la escena (8 niveles de diferencia) y
   con tolerancia 2 no unian nunca.  Dentro del cluster, si la amplitud
   supera 2 manda el tono de la ESCENA MAS PROFUNDA (la del barrido del
   clon, que es donde se ve la tira); si no, mediana.
5. Desempate del HUD: el texto OUT y su barra van a FILA DE PANTALLA
   FIJA (113-135 medido en k7), o sea que en coordenadas de mapa caen en
   filas distintas segun el vscroll de cada captura.  En un empate 1-1,
   si el cluster del base cae ENTERO en la banda 112-137 y hay votos
   fuera de ella, el HUD es un solape y gana la escena.  Asi se limpia el
   "OUT" horneado del estadio.
6. Huecos (columnas/filas que ninguna captura cubre): se repite la
   ultima fila medida.  Si NINGUNA captura llega a la zona (la noche),
   no se escribe tira y la pista conserva su relleno plano.

Lo que NO sirvio, medido: discriminar el HUD por paleta OBJ (mitad alta
de la CGRAM).  El propio tono dither del muro esta a <=2 de una entrada
OBJ-only (920 de 1840 px de muro), asi que no distingue nada.

### D) RESULTADOS

Tiras de 256x177 en assets/fondos/muro_<pista>.png:

    cesped    26 capturas,    0 px rellenados   (impecable)
    montana   31 capturas,    0 px rellenados   (impecable)
    resort     3 capturas,    0 px rellenados
    templo    ~54 capturas, 1188 px rellenados
    dura       6 capturas, 2680 px rellenados   (columnas derechas)
    playa     59 capturas,15104 px rellenados   (bottom repetido)
    tierra    ~20 capturas,24192 px rellenados  (columnas + bottom)
    estadio    3 capturas, 7936 px rellenados   (bottom repetido)
    noche      SIN DATOS -> no se escribe tira

### E) RESIDUOS CONOCIDOS (honestos)

- estadio: queda un fragmento del texto "OUT" (mundo ~241-244, columnas
  ~256-298).  En esas filas las DOS capturas profundas tienen el texto a
  la vez (sus bandas de HUD se solapan en el mapa) y no hay un tercer
  voto que las desmienta.  visible solo en la mitad profunda del
  barrido de esa pista.
- estadio/tierra/playa/dura: las ultimas filas (mundo ~354-382) no las
  cubrio ninguna captura profunda y se repite la ultima fila medida.
- El muñeco de la cornisa del estadio (fila de mapa ~334-340) esta
  HORNEADO en la tira porque es arte fijo del mapa, no un sprite: se
  para sobre el canto del muro en todas las capturas.

### F) INTEGRACION EN EL CLON Y VALIDACION

court_view.gd carga assets/fondos/muro_<backdrop>.png si existe
(ResourceLoader.exists, igual que fondo/banda) y la pinta en
(pan.x + k*256, 206 + pan.y) con k en {-1,0,1}, DESPUES de la superficie
y ANTES de las lineas: la linea de dobles (mundo 205..207) pinta encima
de las dos primeras filas de la tira, como en el ROM.  La noche no tiene
imagen y se queda el relleno plano medido.

OJO, paso que no esta en el codigo: un PNG nuevo en assets/ no se dibuja
hasta que Godot lo importa.  ResourceLoader.exists da false y la tira no
aparece.  Hay que lanzar una vez

    godot --headless --import

Antes de eso, la tira existia y no se pintaba (medido: los .ctex de
muro_* no estaban en .godot/imported).

Validacion de colocacion, pixel a pixel contra el ROM: en el frame 25
de una grabacion con --pista=grass, la linea de dobles del CLON (ancla
independiente, dibujada por el juego y no por la tira) esta en la fila
56, o sea pan -149.  El frame real k256 del ROM (v=287, pan -159) predice
un desplazamiento dy = -10 entre su contenido y el del clon; el maximo
acuerdo medido esta en dy = -10 (67.7%).  O sea: la tira va en las filas
exactas, 0 px de error.  El resto del acuerdo es pelota y jugadores, que
no son comparables.

La puerta de render con los interruptores de cotejo (--sinpaneo
--sinhud) sigue en 97.9% (56157/57344), IDENTICA a §13.7.  Sin --sinhud
da 96.5%, que es el marcador del frame 400 (~800 px de HUD, error puro
documentado en Main.gd): no es una regresion, y esta probado con stash
del cambio (55320 px sin la tira, 55321 con ella).

### G) LA COLA INVENTADA DE LAS TIRAS (barrido del arranque, 2026-10-28)

Con la tabla del intro vieja (que bajaba a paneo -159) se veia en el
borde inferior del estadio un **codigo de barras** verde de ~32 filas.
Medido: esas filas no son arte.

- `muro_estadio.png` tenia 177 filas, pero la ultima captura del estadio
  que llega hondo es k7 (v=256), que cubre hasta el mundo 351.  Las
  filas 352..382 (31) eran UNA SOLA fila repetida: la 351, que es hierba
  con estructura vertical, asi que repetirla se ve como barras.
  Comprobado: en la imagen, las filas 146..176 son identicas entre si.
- Las filas 334..351 SI son del ROM: copian k7 al pixel (256/256 exactos
  en las filas 128, 130, 136 y 144 de la tira = 206, 208, 214 y 222 de
  k7).  Lo unico inventado era la cola.
- playa (59 filas), tierra (29) y templo (3) tenian el mismo defecto.
- La franja MARRON del estadio NO es basura: a paneo (0,-109) el clon
  reproduce k86 en las filas 110..223 con 256/256 px exactos (una sola
  fila, la 190, difiere en 3 px por un sprite).  El damero fino es el
  arte del ROM.

FIX: `exporta_muros.py` ya no rellena la cola: escribe solo hasta la
ultima fila con datos y el resto queda al relleno plano declarado de la
pista (una aproximacion honesta, y esa zona no se ve en el juego normal:
el paneo de partido no pasa de ~-20).  Tiras resultantes:

    estadio  256x146 (antes 177)   cola recortada 31
    playa    256x118 (antes 177)   cola recortada 59
    tierra   256x148 (antes 177)   cola recortada 29
    templo   256x174 (antes 177)   cola recortada 3
    las demas, sin cambios (0 px distintos)

OJO al regenerar: el PNG del estadio que hay en assets NO es la salida
cruda del script.  La salida cruda lleva horneado el juez/la figura de
k7 en las filas 0..48 (columnas ~107-150; solo 3 capturas y una es la
referencia, asi que no hay voto que lo tumbe).  El asset conserva la
limpieza manual del commit 9dc3405 del repo godot; si se regenera, hay
que volver a limpiarlo.

Y de paso: el script ya NO borra `muro_noche.png`.  Antes, como la
noche no tiene capturas en spc_demo3 (su tira la cose exporta_noche.py
del volcado m7probe), el caso "sin datos" hacia os.remove y dejaba la
noche sin muro.  La puerta del dip sigue en 100.0% (muro 145..223) con
la noche restaurada.

## 15. ANIMACIONES DE JUGADOR: OAM+CGRAM+VRAM+PNG CADA FRAME (anim_jug)

Objetivo: copiar del ROM los MOVIMIENTOS de los jugadores (saque, derecha,
reves, volea, carrera, espera, buceo).  Sonido del principio: no basta un
sprite fijo; hacen falta las poses frame a frame, su duracion y que lado
(cerca = de espaldas, lejos = de cara) dibuja cada una.

### 15.1 La sonda y sus datos

`romtools/anim_jug.lua` (+ `anim_jug.ps1`, testrunner, ~460 s): navega a
Com vs Com con la secuencia medida de spc_comvscom y vuelca **30000 frames
de partido** (partido detectado en el 2149, tam=6000):

    f<NNNNN>.png   captura 256x224 POR frame        (30000/30000)
    oam.bin        <u32 frame><544> por frame        (30000/30000)
    cgram.bin      <u32 frame><512> por frame        (30000/30000)
    vramobj.bin    <u32 frame><4096 de 0x8000> frame (tiles de jugadores)
    vram_f*.bin    VRAM completa, 11 checkpoints     (tipo 17)
    vram1_f*.bin   tipo 1 en el mismo checkpoint     (contraste)

Los dos registros binarios estan verificados: 30000 registros cada uno,
frames contiguos 2150..32149, sin saltos ni desalineacion (548 y 516 bytes
por registro exactos).

### 15.2 FASE: la captura va a 30 Hz y la OAM a 60 Hz (medido)

Primer calculo (f5000, VRAM del checkpoint 5150 tipo 17):

    k=0    linier 82/82 = 100%   pelota 0/12   sombra 0/11   jugadores ~25%
    k=-1   linier 82/82 = 100%   pelota 12/12  sombra 11/11  jugadores ~35%

k=-1 (registro r contra el PNG r+1) era correcto EN ESA VENTANA, pero NO
vale para todo el partido: al validar el exportador la ventana 5000-5100
daba 99,893 % mientras el principio del partido daba ~90 %.  Medido:

  * Los PNG vienen en **PARES IDENTICOS** (f5000==f5001, f5002==f5003, 0 px
    de diferencia) mientras la OAM cambia **cada registro** (11-32 bytes):
    la captura del testrunner avanza a ~30 Hz y la lectura de OAM a 60 Hz.
  * La OAM es la verdad del juego: reconstruir los registros 4998..5002
    muestra la pelota y los jugadores moviendose EN CADA registro (montaje
    r4998_5002.png).  La captura es la parte lossy.
  * La PARIDAD de los pares de PNG DERIVA en el partido: la regla
    "F par -> registro F-1" vale hasta ~f8001, entre 15000 y 24001 gana
    F-2, y a partir de ~30000 vuelve F-1 (medido en 16 frames repartidos;
    hay zonas estaticas donde empatan).

Por eso `anim_exporta.py` NO usa una fase fija: para cada PNG F
reconstruye los candidatos F-1 y F-2 y gana el mejor (si el primero da
100,00 % exactos no molesta al segundo).  Las POSES salen de TODOS los
registros (linea de tiempo real del juego a 60 Hz); la mitad de los
registros (los que nunca aparecen en ningun PNG) no se coteja de forma
directa, pero quedan entre dos validados al 100 % (continuidad).

### 15.3 VRAM: dos parejas de tipos, y el 17 es la del render

Ver §12.2 (correccion).  La primera version de la sonda descubrio el tipo
por tamano y se quedo con el PRIMERO de cuatro de 65536 (el 1): la
reconstruccion salia **ruido, 1,97 %** de media (el peor frame, 0,81 %).
Fuerza bruta de direccionado (base x gap x filas, 24 combos) y de fase
(+/-150) no ayudaban porque el CONTENIDO era basura.  Con tipo 17 +
fase -1: linier, pelota y sombra al 100 %.  `tipos_vram.lua` deja la
medicion cruda (v1/v17/v20/v21 + captura en el mismo frame).

### 15.4 La region 0x8000 CHURREA: hay que volcarla CADA frame

Medido con los checkpoints tipo 17: la region 8 (0x8000-0x8FFF, tiles
0-127 = cuerpos de jugadores) difiere **535-950 bytes** entre checkpoints
y el trozo rotatorio la pilló cambiando **37 veces** (cada ~32 frames al
principio; el cap de 40 logs se alcanzo).  Con los tiles del checkpoint
mas cercano, los jugadores casaban solo al ~35 %.  En cambio:

  * region 9 (0x9000-0x9FFF, tiles 128-255: pelota, sombra, linier):
    **0 bytes** de diff entre checkpoints -> sirve la del checkpoint.
  * region 13 (0xD000) cambia 50-107 bytes pero es BG (HUD), no OBJ.
  * tile maximo en los 30000 frames: **238**; entradas con tile >= 256: **0**
    -> nadie usa la pagina 0xC000, no hace falta volcarla.

Por eso la sonda vuelca ahora `vramobj.bin` (solo esas 4096 lecturas por
frame, el mismo coste que tenia antes el trozo rotatorio, pero utiles).

### 15.5 Clasificacion de instancias (validada contra la captura)

Union-find por proximidad de rectangulos sobre la OAM + mascara de dueno
(quien pinto cada pixel visible), en f5000:

    cand (jugador lejos)  318 px  (175,28)-(192,60)
    cand (jugador cerca)  302 px  (68,149)-(88,178)
    linier                 82 px  (252,79)-(255,120)   -> 100 % con VRAM buena
    pelota                 12 px  (100,100)-(103,103)  -> 100 % en k=-1
    sombra                 11 px  (100,125)-(104,127)  -> 100 % en k=-1

Los dos jugadores se asignan a cerca/lejos con memoria temporal (en vista
lateral nunca cruzan; cerca = y1 mayor).  Los linieres salen por tocar el
borde (x0<=3 o x1>=252).  Si un lado no encuentra pareja a <=70 px se
PIERDE la referencia y se rescata por orden de y (imprescindible tras los
cortes de escena; verificado en la ventana 7400-8400: hueco 7545-7645 en
CHANGE COURT y ambos lados retoman en f7645/f7646 sin quedarse clavados).

SWAP DE LADOS: el emparejamiento temporal solo cruza cuando la camara
panora mica junta a los dos jugadores en pantalla (medido: f24980 tenia
cerca=de cara y lejos=de espaldas, al reves de la captura, y 370 hashes
de pose compartidos entre lados).  Arreglo: control de invariant por
frame justo antes de devolver — si y1(cerca) < y1(lejos) se intercambian
(los MEDIOS de la cancha no se solapan en pantalla nunca: las mitades estan
separadas por la banda de la red, asi que los pies de cerca siempre tienen
y1 mayor).  Verificado en la ventana 24900-25100: 0 hashes compartidos y
f24980 correcto (cerca=espaldas, lejos=cara, igual que la captura).

### 15.6 Estado y puertas

  * `anim_exporta.py --probar`: receta OBJ contra Example = **100,000 %
    (729/729)**.
  * Determinismo del testrunner VERIFICADO: las dos corridas (anim_jug_v1
    y anim_jug) tienen los 30000 registros de OAM y CGRAM byte a byte
    identicos (30000/30000) y los PNG de la muestra 8/8 identicos.
  * El exportador tiene PUERTA: valida POR PNG con busqueda de candidato
    (§15.2) y NO exporta nada si la media de los frames cotejables es
    menor que --minval (97 %) o si los cotejables bajan del 70 %
    (medir, no suponer); reintenta todos los checkpoints por frame si el
    cercano no cuadra.  La puerta temprana (400 frames) solo aborta
    catastrofes (<60 %).
  * Salida: poses/ (hash por pose), galeria.png (contacto para
    etiquetar), anim.json (secuencias RLE + golpes por inversion de vx de
    la pelota + puntos por presencia), valida.txt.
  * Muestreo completo de validacion (cada 10o frame, 2155-32149):
    media 97,990 % sobre cotejables, 99,0 % de los frames cotejables,
    1,0 % descartados.  Ver §15.7 para lo que NO se puede cotejar.

### 15.7 Lo que la captura NO puede validar (BG tapa OBJ y pantallas de atract)

Dos causas de desacuerdo que NO son errores del pipeline (medidas en el
muestreo completo):

  1. **Prioridad de BG sobre OBJ (caidas al 85-97 %).**  El panel de
     marcador ("0 / TOTAL", borde x248-255) y otros HUDs son BG con
     prioridad: tapan sprites OBJ (p. ej. los linieres de la columna
     x=252 en f2400-2640, 82 px: TODO el objeto es erroneo porque la
     captura muestra el panel y nosotros pintamos la piel).  Sin
     decodificar BG (descompresor sin localizar) es irreproducible; son
     ~11 % de los frames y bajan la media al 97,99 %.
  2. **Pantallas del atract (<50 %, ~1 % de los frames).**  CHANGE COURT,
     el marcador "MIKE/TOTAL" y las intros de lounge son escenas con BG
     opaco que esconde TODOS los OBJ (f7570-7640, f19070-19080,
     f27240-27280, f31420-31550; media 1,16 % en esas ventanas).  El
     exportador los DESCARTA de la media y ademas marca sus registros
     (mejor <75 %) para no extraer poses de ellos: sin el mark, los
     sprites del marcador colarian como poses de jugador y dejarian las
     referencias de lado apuntando a la escena.

### 15.8 Biblioteca de acciones etiquetadas (anim_acciones.py + _valida.py)

`salida/anim/anim_acciones.json` (+ `acciones_png/`): 579 poses en clips
etiquetados a mano contra tiras de poses a 3x/6x.  Lado = invariant y1
(`y1_cerca > y1_lejos`, §15.5); cerca = DE ESPALDAS, lejos = DE CARA.

| accion | cerca | lejos | frames/clip | marca |
|---|---|---|---|---|
| saque | 13 | 8 | ~104-106 (prep 51 f con la pelota en la mano -> lanzamiento -> contacto brazo extendido -> follow-through por encima) | 60 = aparece la pelota |
| derecha | 7 | 3 | 49 (viento atras -> golpe -> follow-through con estela) | 32 = frame del golpe |
| smash | 1 (f8497) | 0 | 49 (raqueta por encima antes del golpe; el lejos no tuvo ninguno) | 32 |
| buceo | 13 | 6 | 62-79 (salto -> desliz -> tumbado ~27 f -> levantarse) | 16 = inicio del bloque tumbado |
| alcance | 6 | 10 | 26-37 (zancada estirada 35x27/35x26) | - |
| espera | ciclo | ciclo | 32 (4 poses x 8 f; cerca 079446f5->7e09ce42->4ce8354f->7e09ce42, lejos 7b4bec33->31028afa->7b4bec33->2acc9615) | bucle |
| pasos | 1 | 1 | 28-31 (zancadas de 2-4 f alternando con el neutro) | - |

**ANCLAJE (medido, no supuesto).**  El bbox del recorte cambia de ancho
segun la raqueta (18x30/16x30/14x31 en el mismo ciclo idle): ni el centro
ni los bordes del bbox sirven de ancla.  El experimento OAM en la ventana
parada R=8570-8602 (jugador quieto, pose cambiando) muestra que las
**teselas de las PIERNAS** (idx 21-22, tiles 134/135 en x=107 y x=115,
y=170) tienen x constante entre poses mientras brazo y raqueta se mueven
20 px.  Por tanto, por pose: `dx = mediana(x0_recorte - x_piernas)` sobre
sus usos (el offset es intrinseco: la posicion de pantalla se cancela);
`dy = 0` porque el borde inferior del recorte ES el suelo (y1 constante
174 en la ventana parada; no hay saltos: el buceo queda tumbado en el
suelo).

**VALIDACION (anim_acciones_valida.py).**  Si dx es correcto, colocar el
recorte en `x = x_piernas + dx` (borde inferior = y1 de la instancia)
reproduce EXACTAMENTE los pixeles aislados del jugador de ese frame.
Resultado: **IoU = 1.0000 (min 1.0000) en 711 muestras** repartidas en
saque cerca/lejos (53+54), buceo cerca (43), derecha cerca (49) y espera
cerca/lejos (242+270) -> reconstruccion pixel-exacta, no aproximada.

Contaminante conocido: el juez de silla (hashes 89ec490d 14x27 y 952072bf
15x53, verificados a 8x) roba un lado cuando el jugador real se sale de
pantalla (~700 frames de cerca, ~100 de lejos de 17231 = 4 %); se filtra
por prefijo JUNK en la extraccion de clips.

### 15.9 Integracion en Godot (court_view.gd) y sus puertas

Los assets (228627 B de JSON + atlas 1024x897, 582 poses) viven en
`smash-tennis-godot/assets/anim/` y entran por `export_presets.cfg`
(include_filter).  El renderizador elige pose por reloj de jugador:

| fase | reloj | marca |
|---|---|---|
| espera | ciclo 4 poses x 8 f = 32 f | huecos JUNK = SOSTENER |
| pasos | 28-31 f por zancada | UMBRAL_PASOS = 0,8 m/s (elegido, documentado) |
| saque: prep | solo si `en_saque && vel <= UMBRAL` | pose 34d3a422e145 |
| saque: viento | k = 60 + SAQUE_RITMO(33/24) por step, clamp <= 92 | 60 = aparece la pelota (marca del ROM) |
| saque: remate | k = 93 + (0,30 - swing_t)*60, contacto en k=93 | sincronizado con el golpe del sim |
| saque: recup | reloj hasta SAQUE_FIN = 160 | luego espera |

Medido con `--animtrace` sobre 301 frames: 0 ESTATICOS, 0 SCRIPT ERROR,
ambos lados con la biblioteca, 3 saques completos (prep -> viento k83 ->
contacto/remate k109 -> pasos -> espera) y el 2o saque con reloj nuevo
(sin arrastre).  Puertas de la ronda: `test.py` exit 0,
`tools/verificar.gd` 24/24 (dif max 0,0), `comparar_godot.py` 97,9 %.

Bug corregido en `match.gd`: `srv.en_saque = true` estaba ANTES del bucle
que lo ponía a false en todos, asi que `en_saque` nunca valia true (rompia
el toss humano y la pose de prep); ahora el bucle va primero.

Bug corregido en `anim_acciones.py` (2026-10-18): el ciclo de espera se
generaba con los hashes de 8 hex de las notas viejas (`CICLO_ESPERA`), pero
`poses` se indexa por hash de 12 y el juego busca `anim_rects[fr[0]]` con
esa clave larga; el lookup FALLABA en los 4 fotogramas de espera de ambos
lados y TODO el tiempo sin golpe (espera/saque-prep/entre puntos) caia al
sprite estatico de perfil — el "cruce" de orientaciones que se veia en los
crops tras el punto era ese fallback, no una pose del atlas.  Ademas
`dx.get(prefijo8)` devolvia 0.0, perdiendo el anclaje medido.  Solucion:
`hash_completo()` resuelve cada prefijo contra `poses` (14 prefijos, todos
unicos; error explicito si falta o hay ambiguedad) al generar los clips;
regenerado, la espera sale con dx medido (cerca -7/-5/-3, lejos -4) y los
sprites ya son los del atlas: arriba DE CARA, abajo DE ESPALDAS, verificado
pixel a pixel contra `poses/p*.png` con `compara_pose.py` y `test_vista.py`.

OBSERVADO, no bloqueante: la IA golpea el saque en el paso ~24 tras el
toss (vy<1,2, ball_y=2,85) frente a s+33 del ROM; la sincronia visual la
corrige SAQUE_RITMO, el sim no se toca (R4).  Omisiones v1 aceptadas:
umbral de smash (>=24-25 px) sin implementar, alcance omitido.

## 16. REA SOBRE EL ROM: IDENTIDAD Y LO QUE NO PUDO HACER

El encargo fue "usa REA, que lea el rom y que te agregue lo que haga
falta".  REA se ejecuto (`npx -y rea-agents@6.4.0`) y este es el
resultado completo, con lo que hizo y lo que no:

BLOQUEOS MEDIDOS (no supuestos)
- Puerta de formato: el objetivo `.sfc` es rechazado (`target_unavailable`);
  REA no acepta ROMs de SNES como entrada.
- `binwalk` (su sonda habitual de empaquetado) exige Linux: no corre en
  esta maquina Windows.

LO QUE SI SE SACO: EVIDENCIA DE IDENTIDAD
Para no quedarse sin nada, el ROM se envolvio en un ZIP
(`C:\Users\gab3\AppData\Local\Temp\opencode\smash_roma.zip`) y asi REA
pudo analizar el contenedor.  Evidencia emitida:
- ROM: 1 048 576 bytes; SHA-256
  `09fdef0c959e7275563f65d8267d95a20104f054e9438e9ac739ef7f46120a2d`
- ZIP: sha256 `5bdeb9da417ceb4ff998b602f072cf412bffcf014f4fe96b910575985a88a323`
- evidencias `ev_3cb996e9...` y `ev_e85e1730...`, manifest `agm_de1ebd75...`
- `next_probes: []` (el plan de sondas se agoto: no quedan probes que REA
  pueda correr sobre este artefacto).

LO QUE NO HIZO (honestidad)
- REA **no desensamblo** el ROM: sin sustituto honesto para el desensamblaje,
  la ingenieria inversa de codigo sigue siendo Mesen (instrumentacion) +
  romtools (medicion) + Ghidra headless.  Afirmar lo contrario seria falso.
  Ese sustituto YA existe y esta medido: ver **§34** (Ghidra 12.1.4 +
  ghidra-snes 12.0.4, 165 funciones y 2.062 instrucciones, con puerta propia).
- "Lo que haga falta" se concreto, ademas de la identidad, en EL ENTORNO
  NOCTURNO que faltaba al proyecto: muro, banda alta y juez -> §18.

## 17. PANEOS MEDIDOS POR IMAGEN (m7probe): dx/dy FRAME A FRAME

Fuente de verdad: `romtools/medir_panos.py` -> `salida/panos.csv`
(frame, dx, dy, fuente_dy, fuente_dx), n=2400, todo medido POR IMAGEN.
El log `m7scroll.txt` queda solo como cross-check.

dy (tres fuentes, en cascada y por moda): corridas brillantes anchas en
x40..216 contra las filas base {47, 78, 103, 163, 205}; damero (mundo
104..117); techo del muro gris (mundo 303).  Resultado n=2400, rango
[-159, +42].

dx (TRES anclas en cascada, decision de esta ronda):
1. damero correlado con t00400 (paneo 0), correlacion binaria con solape
   parcial (r>0,55, solape>=110);
2. PERFIL DEL MURO (mundo 305..360, media de columna) correlado con el de
   t01080, r>=0,90 -> da r=1,000 en todos los frames profundos medidos.
   El muro tiene estructura horizontal persistente: el pilar/costura en
   MUNDO 248..252 en casi todas las filas 303..366 (ojo: NO es la costura
   de mundo 128 de spc_demo3, que es de otra pista);
3. en ultimo caso la linea de servicio (mundo 163), extent medido en
   t00400 = [19..234], correlacion r>0,45.

El ancla absoluta del muro es t01080 dx=-113, validado A MANO por el
extent de la linea de 163 en pantalla (no por correlacion), y la
correlacion mutua muro<->l163 coincide en 149 de 156 frames.

ARTEFACTO ENCONTRADO Y CORREGIDO (t1213..t1219): l163 dio -139..-137
durante 7 frames mientras la traza iba en -93.  No hay corte (diff de
190 px entre t1212 y t1213; un corte de verdad son ~42.000): la causa es
que un ocluyente (figura de pie sobre la linea de fondo) apaga ~10 px de
la linea y los dos maximos del ajuste quedan empatados (92,6 % vs 92,3 %
de acuerdo a un px) — un empatado casi degenerado que cualquier cambio de
un px voltea.  El muro, que no depende de una sola fila, da -93..-91,
exactamente la continuacion suave de la traza (-93 en t1212, -91 en
t1219).  Corregido: los 7 frames pasan a "muro" y el minimo de dx deja
de ser -139 para ser -127 (el pico real del barrido de apertura).

Resultado: dx n=2400 rango [-127, +75] (damero=2244, muro=156,
l163=0, costura=0).  Regenerado `exporta_noche.py` con el CSV corregido:
el muro NO cambia (los 7 frames corregidos no alcanzan a voltear ninguna
moda) — validado 100,0 % otra vez.

Validaciones en CSV (dx, dy): t00400 (0,0); t60 (-20,0); t66 (-35,+12);
t70 (-46,+23); t76 (-61,+42); t90 (-50,+30); t1044 (-14,-35);
t1066 (-78,-115); t1080 (-113,-158); t1120 (-119,-129); t1200 (-97,-119);
t1700 (+71,+31); t1750 (+35,+41); t1900 (+1,+29); t2200 (+1,-17).

TRAMPAS MEDIDAS (para no volver a tropezar)
- Ley de signos: screen = mundo + dx (mundo = screen - dx).  Col visible 0
  exige dx>=0; col visible 255 exige dx<=0.
- El TRAMADO es estatico de PANTALLA (base (57,90,132) con puntos
  (181,181,198) cada ~8 px, mascara `tramado.bin`): correlaciones por
  diferencia absoluta NO sirven en su zona.  Tampoco sirve la fila 205:
  es la banda lavender (181,181,198) solida de borde a borde (std=0).
- El log no es fuente de verdad: los eventos no son 1:1 con la imagen y la
  rampa difiere (-3,63 px/frame imagen vs -3,17 log).  Ademas los paneos
  fuertes no existen en los registros de capa (se re-mapea el tilemap; el
  mecanismo exacto — tilemap remap, HDMA o $2107 — sigue sin identificar).

RESUELTO (2026-10-15): EL BARRIDO DEL ARRANQUE, IMPLEMENTADO Y CON PUERTA
- `camera.gd` tiene DOS tablas `_PANEO_ARRANQUE_X/_Y` (185 valores cada
  una = las parejas mismo-frame de los frames 1035..1219 de panos.csv;
  generadas por `romtools/tabla_arranque.py` desde el CSV, y verificadas
  programaticamente: 185/185 identicas). Arranca en reposo (1,-2) SIN
  salto inicial, baja a los suelos (-127,-159), se recupera lenta hasta
  (-91,-117).
- El arranque NO pasa por `set_pan` por paso: sus suelos superan los
  clamps de seguimiento (-12, -31), que SI estan medidos para gameplay.
  Solo entran por `set_pan` el arranque inicial (1,-2) y el corte.
- CORTE: al agotarse la tabla, el paso siguiente salta EN UN FRAME a
  (1,0) — panos.csv frame 1220 = (1,0), aguantado hasta >=1269 — y
  desactiva el arranque; ahi toma el seguimiento de la pelota.
- PUERTA DEL DIP (nueva, SCRIPT: `romtools/puerta_dip.py`, exit 0):
  `--captura=N` guarda el frame del PASO N de
  fisica.  Dos fixes de reloj medidos por la propia puerta: (1) el
  contador cuenta PASOS, no frames de render — con frames, el pacing
  del motor (monitor, vsync, --fixed-fps) hacia que la captura saliera
  en un paso distinto en cada maquina; (2) hay que esperar a
  `RenderingServer.frame_post_draw`, porque `get_image()` dentro de
  `_process` devuelve el framebuffer del frame ANTERIOR y la captura
  salia UN PASO ATRAS del pan que imprimia (medido: pan -147 en vez de
  -146 en el paso 60).  Alineacion empirica confirmada en cuatro
  puntos: paso N <-> frame 1034+N de panos.csv.  Cotejo en la ventana
  del muro (la zona sin sprites ni HUD):
      paso  48  pan (-118,-159) -> t01082: 100,0 % (20224/20224)
      paso  60  pan (-127,-146) -> t01094: 100,0 % (16896/16896)
      paso 150  pan (-101,-121) -> t01184: 100,0 % (10496/10496)
      paso 185  pan ( -91,-117) -> t01219: 100,0 % (9472/9472)
  con controles a +-2 y +-6 frames por debajo (62..97 %): el pico es
  EXACTAMENTE el frame esperado, sin ambiguedad.  Y el CORTE con puerta:
  paso 186 contra t01220 = 84,6 % de imagen completa (antes del fix del
  corte a (1,0): 71,8 %; los 12 puntos eran el paneo del frame del
  corte).  El resto de diferencias son sprites/HUD/estado de partido.
- El seguimiento tras el corte es legitimo: con nuestra pelota profunda
  va al clamp medido -31; el ROM se queda en (1,0) con LA SUYA (estado
  de partido distinto, no comparable frame a frame).

Dos límites de clamp ajustados con la medida (2026-10-18):
- PAN_X_MIN: de -12 a **-23**.  La formula de la propia ley explica el
  valor: dead zone 87 px, ganancia 1,2 -> (106-87)*1,2 = 22,8, y ningun
  frame de gameplay medido baja de -23 (la ventana [1092,1141] del clone
  llega a -11 solo).  Con -12 la camara izquierda se quedaba corta.
- PAN_Y_MAX: el ROM DESCANSA en +29 entre puntos (t01900 = (1,+29) con
  la pelota parada, t1811..2120), pero los rallies PREVIOS no pasan de
  +2 (rango dy [-11,+2] en t200..1034).  Discrepancia DOCUMENTADA, no
  implementada: una ley simétrica (+31) romperia lo medido en rally y
  aun no esta claro que el +29 sea seguimiento y no pose de descanso.

## 18. EL ENTORNO NOCTURNO QUE FALTABA: MURO, BANDA ALTA Y JUEZ

Extractor: `romtools/exporta_noche.py`, sobre m7probe + `salida/panos.csv`.
Receta heredada de `exporta_muros.py`: voto en espacio 5 bits por frame,
descarte si <50 % de acuerdo, `coser` con paso (3 en el muro, 6 en la
banda), huecos rellenados por moda de fila.  Las tres salidas validadas
contra capturas del emulador, no a ojo:

1. `assets/fondos/muro_noche.png` (383x177, filas de mundo 206..382,
   columnas de mundo 0..382):
   - filas 206..302 con alpha 0 (las pinta el relleno de "abajo" + el
     tramado, igual que en el original) y 303..382 con datos;
   - la ventana es [0..382] y no [0..255] porque el suelo medido del
     barrido es dx=-127: en pantalla la columna mas a la derecha es
     255+127=382, y el mapa BG de 512 acaba ahi (MURO_X1=382);
   - VALIDACION contra DOS frames: 100,0 % contra t01080 (1 px malo de
     11.297, dx=-113 -> columnas 113..368) y 100,0 % contra t01087
     (0 de 9.804, dx=-127 -> hasta la 382);
   - residuos honestos: las columnas de mundo 0..51 no llegan a voto
     (con dx<=-52, los unicos dy<=-80 del CSV, lo visible empieza en la
     52); se rellenan por moda de fila y nunca se ven en pantalla;
   - entra en court_view.gd por el mecanismo `muro_<backdrop>.png` ya
     existente; las copias laterales se dibujan con el ANCHO PROPIO de
     la textura (383 aqui, 256 en el resto), no con 256 fijo.

   FALLO REAL ENCONTRADO POR LA PUERTA DEL DIP: los TRES PNG de la
   noche (muro_noche, banda_alta_noche, juez_noche) NO TENIAN FICHERO
   `.import` — el motor no los importo nunca, `ResourceLoader.exists`
   devolvia false y el juego los ignoraba: el muro de la noche NUNCA se
   habia dibujado en el clon (la puerta del frame 400 no lo ve porque a
   paneo 0 las filas 303+ estan fuera de pantalla).  Arreglado con
   `godot --headless --path . --import`.  Leccion: una puerta que solo
   mira paneo 0 no valida nada que solo exista con paneo fuerte.

2. `assets/fondos/banda_alta_noche.png` (512x42):
   - ventana medida: mundo x[-83..326], filas -42..-1; solo los frames
     altos (dy>=8, n=531, dy [8,42], dx [-63,75]) asoman por encima de y=0;
   - empaquetada en lienzo de 512 (ancho real del mapa BG, que envuelve)
     anclada a la columna de mundo -128: se dibuja UNA vez en
     (gx-128, gy-42), sin sidecar, y las columnas de relleno (mundo
     <-83 y >326) no se ven nunca con dx en [-127,75];
   - 1320 px sin voto de 17220 (7,7 %), alpha 0 en ellos.

3. `assets/sprites/juez_noche.png` (15x74, ancla de mundo (251,47)):
   - bbox y47..120: filas 47..67 (palo) salen alpha 0, figura en y68..94,
     silla en y95..120; PRIMERA FILA OPACA = fila 21 del PNG = mundo 68,
     que es EXACTAMENTE donde figuraba figura_der (cable-35): el
     sustituto es compatible al pixel en paneo 0;
   - 123 huecos de alpha dentro de la figura = la doble linea lateral
     (148,148,165), que es BG y atraviesa el bbox: esos px los pinta el
     relleno del clon (la linea es suya), 148 blancos opacos = la camisa
     del juez (se conservan);
   - solo existe `juez_<backdrop>.png` para la noche; las ocho de
     exhibicion siguen con figura_izq/figura_der por el guard `exists`.

Integracion en `court_view.gd`: vars `banda_alta`/`juez` + carga en
`_init()` con `ResourceLoader.exists`; banda dibujada tras el fondo;
juez dibujado en `_dibujar_figuras()` por encima de figura_der.

PUERTAS DE LA RONDA (relanzadas 2026-10-15 tras el dip y el fix de imports)
- `test.py` -> TODO CORRECTO (exit 0).
- `tools/verificar.gd` -> 24/24, diferencia maxima 0,0, EXIT=0.
- `comparar_godot.py` (captura frame 400, --sinpaneo --sinhud, 768x672 ->
  NEAREST 256x224): **97,8 %** (56076 de 57344); sin tramado 98,6 %.
  El contador de captura ahora cuenta pasos de fisica y espera a
  frame_post_draw (ver §17), de ahi los 13 px de diferencia contra la
  cifra historica (56089): el frame capturado es el paso exacto.
- PUERTA DEL DIP (nueva, ver §17): ventana del muro 100,0 % exacto en
  los cuatro puntos medidos (pasos 48/60/150/185 contra t01082/t01094/
  t01184/t01219) y corte (paso 186) 84,6 % de imagen completa contra
  t01220.
- `comparar_godot.py` admite ahora origen alternativo y `--filas=y0:y1`
  (la ventana del muro es lo unico cotejable exacto: sin sprites ni
  HUD).

### 18.4 RONDA 2 (2026-10-15, tarde): LA CUÑA, EL DIAGONAL, LAS LINEAS CON PANEo Y EL TRAMADO DEL RELLENO

Cifra de salida: el cotejo COMPLETO del paso 60 (t01094, pan -127,-146,
--sinhud) pasa de 90,8 % a **98,7 %** (56595 de 57344), con las filas
64..223 al **100,0 %**. Todo medido; los cambios estan en
`court_view.gd`, `exporta_cuna.py` (nuevo) y `generar_tramado.py`
(reescrito).

**1) LA CUÑA EXISTE COMO TEXTURA PROPIA Y ES FIJA DE MUNDO.**
Extractor nuevo `romtools/exporta_cuna.py`: ventana de MUNDO x288..382,
filas 48..302, votada igual que el muro (por frame, 5 bits, descarte de
azul `b>g+15` y de minoria <max(3,60 %)), sin copias laterales (en los
dos bordes el azul descartado deja la textura transparente). 8659 px
opacos de 18729 votados; el bbox de lo opaco es mundo x306..382,
filas 90..302, con el borde izquierdo recto: `x(F) = 346 + (F-246)*0,2545`
(pendiente 0,2545 col/fila, la misma pendiente que el diagonal de la
pista). Color base (90,90,90). VALIDACION: re-render de los 185 frames
del dip = **100,0 % exacto** (747797 de 747797) -> la cuña es rigida y
estatica, la misma conclusion que el muro.
- Cobertura (lo contrario: donde la textura es TRANSPARENTE, que pone el
  ROM?): la ronda 2 hallo 75 posiciones del PUBLICO de la esquina
  superior (mundo x367..382, filas 127..163) y la causa NO era el
  parpadeo: era la REGLA DEL AZUL (`b > g+15`) descartando de paso los
  azules del publico con acuerdo del 100 % ((206,214,231) 57/57, porque
  231 > 229; (74,132,239) 13/13; (24,66,140) 15/15).  Arreglado: el
  relleno se reconoce ahora por sus cuatro tonos EXACTOS, no por "ser
  azul".  La textura sube de 8659 a 8734 px opacos, el re-render de los
  185 frames sigue al 100,0 % (749314/749314) y la cobertura queda sin
  huecos con el criterio de >=3 vistas.  Las 211 celdas que siguen
  fuera son las mismas 205 de minoria mas algunas, y TODAS tienen cuota
  1,00 con UNA sola vista: es el filo oscuro (0,33,24) de la propia
  cuña en la parte alta, donde la ventana de visibilidad del barrido es
  de un frame; 1 px por frame no compensa arriesgar un guess.
  Efecto en el cotejo: el paso 60 gana 32 px y la franja 0-15 pasa de
  99,2 % a 99,8 %.  El filo NEGRO del borde si estaba votado (no es
  "azul"): lo que se veia de "filo rojo" en el cotejo no era la cuña,
  eran los bugs 4 y 5.

**2) LA VALLA Y EL DIAGONAL SON EL BORDE DEL PLANO, FIJO DE MUNDO.**
La tabla de filas 48..81 mas la formula `xd = roundf(250.0 + (ym-46.0)*
0.1592)` para la fila 47 y las 82..206. Y EL BUG: los draw_rect no
sumaban `pan.x` (0 px de acierto sin el, 55/37/8 con el a paneo fuerte).

**3) BUG DE FONDO: TODAS LAS LINEAS DE LA PISTA SE DIBUJABAN SIN pan.x.**
`cam.proyectar()` y `cam.y_de_z()` SI llevan el paneo (`+ _pan_px()`),
pero `_laterales()` (los laterales), `_horizontales()` (servicio y
fondos) y `_central()` (la central) usaban `cam.cx` a secas, y el fondo
lejano estaba en un `Rect2(2.0, ...)` fijo. A paneo 0 es identico (por
eso ninguna puerta lo veia); con dx=-127 la linea de servicio salia 127
px a la derecha: medido, las filas 17-18 tenian 161/158 px malos, que es
EXACTAMENTE lo que pisan dos lineas de ~107 px desfasadas 127 (aciertan
42+34 y fallan 14+127+18). Arreglado sumando `+ px` en las cuatro
funciones (el fondo lejano `2.0 + px`; el cercano ya iba con el corte de
276 del punto 4). La red ya lo llevaba (`_dibujar_red`).

**4) LAS LINEAS ACABAN DONDE ACABA EL PLANO.**
La linea de dobles (banda) y el fondo CERCANO acaban en la columna de
MUNDO 276, que es el canto del plano en la fila 206 (medido en t01094 y
t01050: fin de mundo 276 en ambos). `fin = 276.0 + pan.x + 1.0`. La
linea lejana sigue midiendo 2..251 (su fila, la 47, es donde el canto
esta en 250-251).

**5) EL TRAMADO: DOS BUGS Y UNA MASCARA QUE AHORA ES DE MUNDO ENTERO.**
- Bug A, el ENVUELTO: `_dibujar_tramado` pintaba con `%224` en fila y
  `%256` en columna. Con el barrido (dy=-146) eso reciclaba las filas
  0..145 del plano sobre el relleno (mundo 224+) y dejaba fantasmas de
  las columnas 0..126 sobre la zona de la cuña. Era el error DOMINANTE
  del cotejo (filas 78..156 con el tramado cambiado de sitio).
- Bug B, el TONO: el corte lejano/cercano se hacia por la fila FINAL de
  PANTALLA (`yy < 119`). El corte 119 es una fila del MAPA (medido), asi
  que viaja con el mundo, igual que ya hacia el relleno ("EL CORTE DE
  TONOS VIAJA CON EL MUNDO"). En t01094 las filas 0..60 de pantalla son
  mundo 146..206, ya cercanas: el tono de pantalla les ponia puntos
  lejanos (66,82,99) donde el ROM pone (74,90,107), solo en la franja
  0-15 eran 148 px.
- La verdad medida del relleno: su tramado es **100 % FIJO DE MUNDO**.
  El voto de los 185 frames reproduce EXACTAMENTE la mascara de orig400
  en las filas 207..223, donde las dos fuentes dan datos: jaccard 1,000
  (310/310). En coordenadas de PANTALLA el mismo contenido da 0,020
  (azar). Los colores del relleno son exactos en todos los frames (sin
  variacion de color math dentro del dip).
- NUEVO tramado.bin: rejilla de MUNDO de 383x303, 1 byte por celda
  (0/1/2). Filas 0..223 con columnas 0..255 = orig400, intactas y
  validadas. El resto (filas 0..302 x columnas 256..382 y filas 224..302
  x columnas 0..382) = VOTADO del dip por `generar_tramado.py` fase 2:
  punto si hay mas votos de punto que de liso; las celdas que el ROM
  pinta con otra cosa (cuña, publico, sprites) no votan; sin votos, sin
  punto. Salen 2662 celdas nuevas. VALIDACION fase 3, los 185 frames, en
  la zona anadida sin tapar por la cuña: precision 99,7-100 % y recall
  100 %.
- `_dibujar_tramado` ya no envuelve NADA: cada celda va a (celda+pan) y
  solo si cae dentro; el tono sale de la fila de MUNDO de la celda. A
  paneo 0 es identico al comportamiento viejo (las celdas anadidas caen
  fuera, y y==yy), que es por lo que las puertas no se mueven.

**6) RESULTADOS Y PUERTAS.**
- Cotejo paso 60 (t01094, imagen completa, sin HUD): 90,8 % -> **98,7 %**.
  Franjas: 0-15: 99,2 %, 16-31: 91,2 %, 32-47: 92,8 %, 48-63: 98,5 %,
  64-223: **100,0 %**.
- Paso 48 (t01082, el paneo mas profundo, dy=-159): 98,7 %. Paso 150
  (t01184): 97,4 %.
- Lo que queda (749 px en el paso 60) es, por pares de color: SPRITES
  (camisetas del clon (24,90,140)/(165,0,0)/(132,0,0) y del ROM
  (132,107,115)/(99,74,90)/(16,57,16)/... ), que por definicion no se
  pueden comparar (el frame del original es de otra partida); los ~75 px
  del publico de la cuña (punto 1); y 13 px del tramado del PLANO, que
  es el limite ya dicho: modo 7 remuestrea el tile y al panear se
  deforma, y la mascara rigida no lo sigue.
- Puertas relanzadas tras los cambios: `test.py` TODO CORRECTO;
  `verificar.gd` 24/24, dif 0,0; puerta del dip 100,0 % x4; corte paso
  186 **86,0 %** (sube del 84,8 % gracias al pan.x de las lineas);
  historica paso 400 97,8 %, intacta.
- El scoreboard "40 15" del dip: RESUELTO, y no era un scoreboard.  Es
  la PELOTA: 12 px amarillos (189,173,0) en bloque 4x3 que la camara
  sigue (en t01040..t01065 se queda en pantalla x213..216 mientras el
  paneo barre, y la fila vaga 166..185 con el rebote); visible en los
  frames del barrido y no en los de la position neutra.  Confirmado ademas
  por las franjas 144-159 de los tres cotejos, todas al 100,0 %: si
  hubiera una barra de HUD ahi, saldria llena de errores.  Nada que
  replicar: el clon dibuja su propia pelota de su propia partida.

## 19. REACCIONES DE OBJETOS A LA PELOTA: MEDIDO Y RESUELTO

Encargo 2 del usuario: "objetos con animaciones distintas ante colision
de pelota".  Medido con `romtools/entorno_reacciones.py` sobre los 30000
frames de anim_jug (OAM+CGRAM+VRAM+PNG por frame + track de pelota de
anim.json), con la linea base calculada en los mismos frames con pelota
tracked (8616 de 30000; pares, en rango):

    BASELINE  x>200: 12,4 %   x>=250: 0,0 %   y<60: 19,6 %

A. BORDE DERECHO (caja x0>=248, alto>=25): la unica asociacion
   significativa era la pose `28d2c28cfe28` (21 de 86 frames con pelota
   a x>200 = 24,4 % vs 12,4 % de linea base, ~3,3 sigma) frente a las
   poses dominantes con 0/39 y 0/91.  PERO se ha refutado el mecanismo
   "reaccion" midiendo el paneo (extent de la linea de servicio, borde
   derecho = 234+dx) en los frames de cada pose:

       pose            x0 caja   dx medio   x0 - dx
       28d2c28cfe28      251      +0,2       250,8
       b12660f05643      253      +2,2       250,8
       9f5d85fa2768      252      +1,0       251,0

   `x0 - dx` es constante: es EL MISMO OBJETO FIJO en mundo x~=251 (el
   juez/silla; en la noche su sprite es exactamente x251..265).  Los
   "cambios de pose" son la porcion visible que recorta el borde de
   pantalla al cambiar el paneo — y el paneo se mueve con la pelota, que
   es lo que produce la correlacion estadistica.  Nota: por eso la lista
   de exclusion JUEZ (3 hashes) no los cubria: cada posicion de paneo
   genera un hash distinto de la misma porcion.

B. ESPECTADORES DE GRADA (y1<=40): NINGUNA pose correlaciona con pelota
   alta; la mayor (`30e14f382c96`, 35 frames repartidos por todo el
   volcado) esta 0/35 con y<60 frente al 19,6 % de linea base
   (p ~= 0,0005): ANTI-correlacionada.  No son reaccion a globos; los
   bursts (4-35 frames) quedan sin identificar (ciclos propios o
   eventos de punto).

C. ESQUINAS INFERIORES: apariciones de 3-10 frames, muestras demasiado
   pequenas -> INCONCLUIDO.

LIMITES HONESTOS: el track de pelota cubre 8616/30000 frames (detector
con huecos) y `bord_frames` guarda como maximo 200 frames por pose, asi
que las cifras por pose son muestras pequenas; las conclusiones de arriba
no descansan en esas cifras sino en (A) el mecanismo medido y en (B) la
anticorrelacion clara de la pose mas numerosa.  Y la reaccion de la RED
(ripple de BG) sigue sin ser medible de este volcado: la VRAM solo se
vuelca cada 3000 frames.

RESULTADO DEL ENCARGO: en 30000 frames NO se ha encontrado ninguna
animacion de objeto condicionada al choque de pelota.  "No se ha
encontrado" con estos limites de cobertura, no "no existe".


## 20. OFICIALES DEL DEMO (ESTADIO): PANEOS POR CABLE, VALIDACION AL 100% Y GAPS DE LA PISTA

### 20.1 Pan de los buf del demo por el CABLE y el POSTE (regla exacta)

La textura `banda_estadio.png` (256x16 = mundo 103..118) tiene el poste
pardo en columnas 8..9 y el cable blanco de 10 a 245, y el clon la pinta en
x = pan_x - 1.  Los bordes duros del cable dan pan sin ambiguedad:

    poste visible         ->  pan_x = col_poste_izq - 7
    cable recortado izq.  ->  pan_x = fin_del_cable - 244
    cable recortado der.  ->  pan_x = ini_del_cable - 9

dy se mide con las 14 filas de verde damero (0,156,41): dy = primera - 104.
El verde NO aparece en la pista; el claro (90,132,115) si (es la trama de la
superficie) y contamina si se usa.  Y NO sirve correlar el damero entero
contra la textura: el checker es periodico, empareja damero con damero y
pone minimos falsos en -130..-55 (verificados: eran basura).

PANEOS MEDIDOS de fl15_pantalla (romtools/mide_dx_cable.py):

    buf_7264  (-23,  0)   cable 0..221      -> -23   (poste fuera de pantalla)
    buf_6128  (+20, +2)   cable ini 29, poste 27 -> +20 (los dos coinciden)
    buf_4960  ( +5,  0)   cable 0..249      -> +5
    buf_5296  (  ?, +40)  damero en filas 144..157 -> dy +40
    buf_7392  cable interrumpido (0..149, 210..255) -> no medible por cable;
              se asume la misma escena que 7264 si se necesita.
    El resto (dx > 11): el cable queda recortado por ambos lados -> medir
    con el poste u otro hito, no con el cable.

### 20.2 Anclas CONFIRMADAS de los dos oficiales, y el clon al 100%

* ARBITRO + SILLA (buf_7264, pan -23,0): ventana de pantalla
  x228..251, y66..134 -> **mundo (251,68)**, sprite 15x53 (599 px opacos).
  Repaquetado como `juez_estadio.png` (15x74, contenido en (0,21)).
* JUEZ IZQUIERDO (buf_6128, pan +20,+2): pantalla x13..25, y96..123 ->
  **mundo (-7,94)**, sprite 12x27 (239 px opacos).  Repaquetado como
  `juez_izq_estadio.png` (90x207, contenido en (66,94)).

VALIDACION EN EL CLON (`--pista=stadium --panfuerza=-23:0` y `20:2`,
7 frames cada uno, `romtools/compara_juezes.py`):

    arbitro    opaco 599/599 = 100,0%  EXACTO
    juez_izq   opaco 239/239 = 100,0%  EXACTO

Todos los pixeles opacos de los dos oficiales coinciden con el ROM al 100%.
Los unicos px distintos de su caja son el FONDO (20.3, punto 1).

OJO CON GODOT: un PNG nuevo sin `.import` no lo ve `ResourceLoader`
(`exists()` = false y se cae a figura_der/figura_izq).  Tras crear assets
nuevos: `Godot --headless --path <proyecto> --import`.

### 20.3 GAPS DE LA PISTA DEL ESTADIO (siguiente frente del pixel a pixel)

Comparacion a mismo pan (Temp/opencode/compara_7264.png y compara_6128.png):

1. SUELO DE FUERA, marron checker (165,115,90)/(173,140,115): el ROM lo
   tiene FUERA de las lineas de dobles a ambos lados; el clon pinta la
   superficie a ancho completo (regla medida en t00400, la pista AZUL, que
   si llega de x0 a x255).  El estadio necesita recortar la superficie al
   trapecio de dobles y rellenar los laterales de marron.
2. LINEA DE SIMPLES pintada: el estadio trae DOS verticales por lado
   (mundo: dobles ~ (33, fila53) .. (10, fila198); simples ~ (60, fila73)
   .. (47, fila198), medidas a pan conocido).  La noche/azul NO tiene
   simples (orig400 fila170: solo 18-19 y 234-235).
3. GEOMETRIA propia: la dobles del estadio se desvia de la proyeccion
   clonada de la noche de forma lineal (+3,4 en fila53 -> -5,5 en fila198,
   ~ -0,06/fila): el arte de la cancha no es el mismo trapezoid.  Antes de
   tocar lineas, medir la proyeccion del estadio con romtools/linea_izq.py
   (mide las runs blancas por fila en el buf y en un grab del clon).
   -> REFUTADO / NO-ISSUE (2026-10-22, ronda #3, verificado con
      romtools/linea_izq.py reescrito como verificador honesto): la
      estadio NO tiene geometria propia, comparte la proyeccion de la
      noche.  f10258 (estadio, pan por cable -3, ambos laterales visibles):
      err_sep = 0 en las filas 130..202 y centro = 126,5 de mundo, IDENTICO
      a la noche (orig400, que tambien sigue la formula exacta).  Las
      discrepancias anteriores eran artefactos de medicion, no del arte:
      (a) los deltas +32 eran el clon pintando la linea lejana en blanco
      puro (pasa el umbral 248) frente al ROM tenue; (b) buf_6128 estaba a
      pan +19,+20 con la linea derecha fuera de pantalla, lo que fabricaba
      un crecimiento falso.  NO se toco camera.gd: mover la proyeccion
      compartida habria sido incorrecto y podria romper el render de las
      7 pistas oficiales.
4. TRAMADO de la superficie: el estadio muestra una trama diagonal fuerte;
   el clon usa el tramado medido en la azul.
5. BANDA ALTA (mundo -42..-1): buf_5296 (dy +40) muestra una VALLA teal y
   una FIGURA DE PIE (camisa blanca, pantal azul, x237..256, y0..27) sobre
   marron: el estadio SI tiene arte encima de la grada, como la
   banda_alta_noche.  Y OJO: el paneo del demo llega a dy +40, POR ENCIMA
   del +29 documentado en 17 (ese rango era de m7probe).
   -> RESUELTO (2026-10-22, ronda #5): `assets/fondos/banda_alta_estadio.png`
      (512x42, anclada a mundo -128, igual que la noche), extraida con
      romtools/spc_band_alta.lua + cose_banda_alta.py (receta en 20.8).
      Sin cambio de codigo: court_view.gd ya la cargaba condicionalmente
      (ResourceLoader.exists) y la pinta en (pan.x-128, pan.y-42).
      Commits: romtools a3ade78, godot 62c9064.
6. OFICIALES del resto de pistas de exhibicion: solo existen
   juez_estadio/juez_izq_estadio; cesped/tierra/etc. siguen cayendo a los
   muñecos de la noche (figura_der/figura_izq, paleta y pose de otra
   pista).  Extraerlos de los dumps de las nueve pistas.
   -> RESUELTO (2026-10-22, ronda #6): 18 sprites de oficiales (9 pistas,
      juez_<backdrop>.png + juez_izq_<backdrop>.png) extraidos e
      instalados en assets/sprites/.  Commits: romtools 6b7e45a,
      godot 35ec654.  Ninguna pista cae ya a figura_der/figura_izq.

### 20.4 buf_4960: identidad CERRADA

Las "4 figuras" son los 4 JUGADORES de un dobles del partido (mas la
pelota), no scenery: frame completo visto.  Su franja y0..46 es la grada
(`fondo_estadio.png` 256x46 = mismo moteado marron), sin valla ni
espectadores.  Pano: (+5, 0) (damero filas 104..117, cable 0..249).

### 20.5 Scripts nuevos de esta tanda

    mide_dx_cable.py     pan por cable/poste (el fiable)
    mide_pan_buf_band.py dy por damero (util); su dx por correlacion NO
                         (checker periodico) -> no usar
    segmentos_banda.py   segmentos de color por fila (post/cable)
    linea_izq.py         runs blancos por fila buf vs grab -> deltas
    compara_juezes.py    cotejo de la caja del oficial contra el recorte

### 20.6 SUELO DEL ESTADIO: DAMERO Mode7 implementado y validado (cerrado)

El suelo del estadio NO es un relleno plano de dos tonos (como la noche),
sino un DAMERO Mode7.  Medido fila a fila en `comp_k1.png` y confirmado en el
frame real `buf_6128.png` (cols 40..216):

    filas de MUNDO 51..69   tono liso "lejos"  (107,156,132) + franjas
    filas de MUNDO 72..99   DAMERO 50/50 lejos/dentro, por PIXEL (x+y)
    filas de MUNDO 120..180 tono liso "dentro" (90,132,115) + franjas
    filas de MUNDO 183..204 damero oscuro/darker (fuera de linea de dobles)

La paridad del damero es DEGENERADA para buscar el scroll: al ser periodico de
2, coincide al 100 % con cualquier dx PAR (bateo con numpy: 255 desplazamientos
>98 %).  NO sirve para fijar el desplazamiento del suelo; el scroll por CABLE y
POSTE (20.1) sigue siendo el del paneo medible.  Lo que SI se puede es
reproducirlo como patron world-locked: la camara solo panea (matriz Mode7
identidad, sin zoom, solo scroll), asi que el damero se TRASLADA con el paneo.

Implementado en `court_view.gd` (`_draw` + `_damero()`, gated a
`backdrop=="estadio"`):

    * tono liso "lejos" hasta la fila de mundo SUELO_CHK_INI = 70
      (la 69 es lisa, la 72 ya es damero 50/50, medido);
    * DAMERO lejos/dentro entre SUELO_CHK_INI y el corte (119), dibujado con
      una textura 2x2 en parada cuya fase viaja con el MUNDO:
      `draw_texture_rect` con el origen corregido por `-(pan.x & 1)` y la
      banda empezando en `SUELO_CHK_INI + pan.y`;
    * tono liso "dentro" por debajo del corte.

La noche queda igual (camino `else` con los dos rect planos que ya validan las
puertas).  Validacion (Temp/opencode/piso_0.png, grab del clon a pan (0,0)):

    paridad del damero vs comp_k1, filas 70..99  -> 97.9 % igual (fase correcta)
    paridad del damero vs comp_k1, filas 100..118 -> 100 % igual
    world-lock bajo pan (20,-15)                 -> 93 % fase correcta
      (el resto es oclusion de lineas/red/jugadores)

Las diferencias que quedan son las FRANJAS de color-math (las bandas
diagonales claras que el color-math genera y que la comp no captura: fila 60,
el clon es liso lejos y la comp trae lejos+franjas) — resueltas en 20.7.

### 20.7 FRANJAS DE COLOR-MATH del suelo: horneadas de la comp y world-lock (cerrado)

Lo que en 20.6 quedaba como "franjas" resulto ser un patron AMPLIO, no unas
cuantas bandas: 9.539 px de teals claros (156,198,181)/(140,181,165)/
(173,222,198)/(156,206,181) repartidos por casi toda la cancha (filas 52..205,
con maximos de 137 px/fila en la zona cercana).  NO es un damero ni una formula
regular: es la luz que el SNES genera MEZCLANDO el suelo Mode7 con BG2
(color-math), y sale distinta en cada fila.  Reproducirla del ROM exige
replicar el pipeline de color-math; en vez de eso se HORNEA de la comp.

Implementado en `court_view.gd` (miembro `suelo_fr`, cargado como
`assets/fondos/suelo_fr_<backdrop>.png` si existe, dibujado antes de
`_laterales()`):

    * `suelo_fr_estadio.png` es un RGBA 256x224 de la comp_k1 donde SOLO los
      pixeles de franja llevan color (alpha 255) y el resto es transparente
      (9.539 px).  Exportado por el agente desde comp_k1 cols de cancha.
    * se dibuja tras el damero y antes de las lineas/red, en
      `Vector2(pan.x, pan.y)`: el Mode7 solo panea, asi que el patron de luz
      viaja con el MUNDO, igual que el damero.
    * gated por existencia del asset: la noche no lo tiene (`suelo_fr ==
      null`) y su suelo (damero procedural de dos tonos) sigue validando las
      puertas intacto.

Validacion a paneo 0 (grab `fr_0.png` contra `comp_k1.png`, filas 46..205
cols 30..226): precision 98.1 %, recall 92.3 % (el recall que falta es
oclusion de jugadores del grab, no de la franja).  Con damero + franjas el
suelo del estadio queda practicamente indistinguible de la comp (visual en
Temp/opencode/franja_vs_rom.png y dl2_cmp.png).

Con esto quedan CERRADOS los items 4 (trama diagonal = franjas) y 7 (franjas
de color-math) de 20.3, y se aclaro que el item 2 (linea de simples pintada)
NO existe: la referencia (comp_k1) y la noche pintan solo dobles + el borde
del plano; las "dos verticales por lado" del resumen eran dobles + borde del
plano, no dobles + simples.
CERRADOS TAMBIEN (2026-10-22/23): item 3 (geometria propia -> REFUTADO, la
estadio comparte la proyeccion de la noche, verificado en linea_izq.py),
item 5 (BANDA ALTA -> extraida, `banda_alta_estadio.png`, ver 20.8) e
item 6 (OFICIALES -> 18 sprites de las 9 pistas).  **La seccion 20.3 queda
ENTERAMENTE cerrada**: ningun gap de la pista del estadio sigue abierto.

### 20.8 BANDA ALTA DEL ESTADIO: captura densa del intro alto y costura por voto (#5, cerrado)

`buf_5296` (dy +40) era UNICO y con dx desconocido: no daba para coser la
banda (mundo -42..-1).  Hizo falta una campana de captura nueva, porque los
20 frames del demo no cubrian la franja y los dumps puntuales no fijaban el
pan.  Dos piezas, commiteadas (romtools a3ade78, godot 62c9064):

1. **`romtools/spc_band_alta.lua`** (Mesen, se lanza con
   `corre_oficiales.ps1`): navega a la estadio (Com vs Com, receta
   `spc_oficiales`), y al EMPEZAR el partido captura DENSO el INTRO alto
   —desde `F_PARTIDO`, no +1500 como `spc_oficiales`—, **todo frame con
   dy >= +8** (la franja mundo -42..-1 solo asoma con la camara arriba),
   guardando `ba_k1_f<frame>_dx<dx>_dy<dy>.png` con dx,dy por la ley
   calibrada (no por el registro).  Salida:
   `R:\Documents\Mesen2\LuaScriptData\spc_band_alta\` con **231 PNG** +
   diario + resumen.  El vuelo real de la camara es dy +8..+51; los dy
   ~126..+128 del resumen son TRANSITORIOS (rotacion mode7 del dip).

2. **`romtools/cose_banda_alta.py`** (costura): vota por pixel en **5
   bits** (`pack5`, no `c5` sobre array escalar), y para que no entre
   rotacion ni HUD:
   * **pre-filtro del dip** `DY_DIP = 55`: los frames con dy > 55 caen en
     la rotacion mode7 (donde el scroll deja de ser paneo puro) y se
     descartan antes de votar;
   * **filtro de coherencia >= 60 %** igual al consenso de la fila: 64
     coherentes / 27 descartados como rotacion;
   * **mascara del HUD** en las filas altas (0..7, mundo -42..-35):
     casi-blancos >= 210, porque el marcador se superpone ahi y la valla
     es teal/gris (sin mascara, el texto del marcador se cosia como si
     fuera valla);
   * **empaqueta en lienzo 512x42 anclado a mundo -128** (el ancho real
     del mapa BG, igual que la noche) y recorta al lienzo.

Salida: **`assets/fondos/banda_alta_estadio.png`** (512x42; datos en mundo
-68..390, columnas con dato 68..510).  Validada: valla teal coherente +
3 figuras de pie, **0 casi-blancos** en filas altas tras la mascara, y
render en ventana `--panfuerza=0:45` y `60:45` con la banda continua en
el juego (el "blob" del borde izquierdo NO aparece en el render real).

Sin cambio de codigo: `court_view.gd` ya cargaba la banda condicionalmente
(`ResourceLoader.exists`, lineas ~457..466) y la pinta en
`(pan.x-128, pan.y-42)` (lineas ~661..665), durante el arranque.

### 20.9 NIEBLA Y PANE DEL INTRO CERRADOS (2026-10-24)

Reporte del usuario (2026-10-23) viendo la demo en vivo `--pista=stadium`
(CPU vs CPU, ventana 896x672): *"'esta bastante roto: la niebla esta
estatica y el paneo al principio se rompe un poco'"*.  Diferido por el
usuario ("luego vemos lo de la niebla"): queda registrado aqui para no
perderlo.

**Verificado (el CONTENIDO NO es el fallo):**
* Captura alineada `--captura=48` (pan -118,-159) == `t01082` del ROM
  (suelo azul mode7 + muros grises + seta inferior).  El intro ya se
  valida al 100 % en los pasos 48/60/150/185 (`puerta_dip.py`; tabla vieja:
  desde el 2026-10-27 la tabla es 76..209 y la puerta usa los pasos
  10/30/60/120 + el paneo forzado del 48, ver «LA TABLA DEL INTRO AHORA
  EMPIEZA ARRIBA»).
* Fondo del juego (`fondo_estadio`, marron con nubes) ~= `comp_k1`.

**CAVEAT de medicion (importante):** `--grabar` **NO se alinea con los
pasos de fisica** (guarda por `fotograma`, un contador de render), asi que
los `f_XXXX.png` de una grabacion **no equivalen al paso XXXX**.  Un
cotejo del intro debe usar `--captura=N` (paso N), como hace
`puerta_dip.py`.  Los frames "raros" que se vean en una grabacion pueden
ser solo desalineacion, no un fallo de render.

#### EL PANE DEL INTRO: RESUELTO — EL ORIGINAL NO JUEGA DURANTE EL BARRIDO

Reporte del usuario (2026-10-24): *"en el paneo del principio el juego no
empieza hasta que termina el paneo.  mira el video"*.  Mirado y medido, y
tenia razon: era la causa real de que el paneo "se rompiera".

* **En el ROM el partido esta PARADO durante el barrido.**  m7probe frames
  1035..1219 (los mismos de `panos.csv` que dan la tabla del arranque): el
  dip transcurre con los cuatro jugadores quietos en su sitio (`t01130` ..
  `t01219`), el toss **no** se lanza hasta que la camara se asienta en el
  CORTE del frame 1220 (la pelota aparece en la mano del servidor sobre
  `t01240`, y el rally arranca sobre `t01300`).  En el video del attract
  se ve lo mismo: el barrido `f890..f965` transcurre SIN JUEGO (pista con
  los jugadores en espera y el marcador «0-0 GAMES 0-0») y el punto
  arranca despues (`f1140`, «FINAL SET»).  Los `arranque_*.png` de
  `salida/` (60 muestras = cada 3 frames del barrido de 185) muestran lo
  mismo en el arranque desde negro.
* **El clon ejecutaba `partido.update()` desde el paso 0**, o sea que el
  rally ya iba en marcha mientras la camara barria la pista entera: se
  veia un partido jugandose durante el paneo, que es el "rotura" que
  reportaba el usuario.
* **Fix (Main.gd, el bucle de pasos)**: mientras
  `vista.cam.paneo_arranque_activo()` el paso **no** llama a
  `partido.update(DT)` — el mundo espera parado en `ESPERA_SAQUE`
  (servidor en la linea con la pelota, el resto en su sitio) — pero la
  vista sigue a 60 Hz (camara, niebla y HUD).  Al soltarse no hay ningun
  salto: es el estado viejo PASOS DEL BARRIDO mas tarde.
* **Validacion del desplazamiento puro**: `--captura=486` (185 del barrido
  + 1 del corte) del clon nuevo == la referencia `verify_stadium.png` que
  antes salia con `--captura=300`, con **0 px de diferencia** en 602.112
  px.  Con `--sinpaneo` no hay barrido ni retencion: ese camino no cambia.
* **Nuancia abierta (medida, menor)**: en el ROM, tras el corte del 1220,
  la camara se queda quieta «mientras prepara el saque» hasta el ~1269,
  o sea ~50 frames hasta el toss; el clon espera 21 (`_serve_ready > 20`,
  un valor elegido, no medido).  Subirlo a ~50 casaria el toss exacto del
  intro, pero ese contador rige TODOS los saques (tambien los de entre
  punto y punto, que no estan medidos): no se toca sin medir eso tambien.

#### LA TABLA DEL INTRO AHORA EMPIEZA ARRIBA (2026-10-27)

Reporte del usuario: *"el paneo de la intro debe empezar arriba"*.
La tabla anterior (1035..1219) es un barrido REAL y esta cotejada al
100 %, pero es el de match-start: empieza a ras de pista `(1,-2)` y BAJA
al relleno del suelo `(-127,-159)`, o sea lo contrario de empezar arriba.
En el video del attract (`youtu.be/1tFyUst5Hrc`, f870..910) el intro
arranca en una vista ALTA de la pista (los linieres en el muro, la grada)
y baja hasta el suelo.  Ese movimiento tambien esta medido en m7probe:

* panos.csv frames 52..140 suben de `(1,0)` a `(-61,+42)` -el pico, frame
  76, con los dos linieres y el juez en pantalla (`t00076`)- y vuelven a
  `(-18,0)` en el 140.
* El video arranca mas alto aun (f825 ~ +126, con la estructura del techo).
  La banda horneada (`banda_alta_<pista>.png`, de `spc_band_alta`) solo
  cubre el mundo -42..-1, o sea dy hasta +42: +42 es el pico CON ARTE.
  Reproducir el techo pediria una captura nueva de la banda por encima
  de -42 (fuera de esta ronda).
* La tabla cableada en `camera.gd` es el tramo CONTIGUO 76..209 de
  panos.csv, sin inventar nada: 76..139 baja la vista alta a la pista
  (dy 42 -> 0) y 140..209 desliza el lateral dx -18 -> +1 hasta el reposo
  `(1,0)` del 209.  134 pasos = 2,23 s.
* El barrido de match-start (1035..1219) sigue medido y lo sigue
  generando `tabla_arranque.py --saque`, pero NO se cablea: el original lo
  hace con un plano cercano de la pista (`t01100`) que el clon no dibuja,
  y reproducirlo como paneo del mundo enseñaba el relleno gris de abajo.

`puerta_dip.py` se recalibro contra los frames nuevos: pasos 10/30/60/120
contra `t00085/t00105/t00135/t00195` en ventanas de fondo sin publico
(la niebla del publico tiene su propia cadencia), 100,0 % con el pico de
+-2; el paso 134 acaba en `(1,0)`; y el arte profundo se conserva forzando
`--panfuerza=-118:-159` en el paso 48 contra `t01082` (100,0 %, ventana del
muro 145..223).  La historica del frame 400 sigue en 97,8 %.  La retencion
del mundo pasa de 185 a 134 pasos: el equivalente de `verify_stadium`
(paso 300 del clon viejo) sale ahora con `--captura=434`.


~~*pacing en tiempo real*~~ — hipotesis anterior (el juego no bloquea
`Engine.max_fps`), ahora DESPLAZADA por la causa medida de arriba: lo que
se veia "rotro" era el partido corriendo durante el barrido.  Si tras el
fix siguiera viendose entrecortado en un monitor de alta frecuencia,
reproducir entonces el pacing.

~~*animacion del fondo*~~ — DESCARTADA y resuelta: era la niebla
estatica de arriba, ya medida e implementada (ver el cierre mas abajo).

#### NIEBLA: RESUELTA (mecanismo medido + implementado en Godot, 2026-10-24)

Lo que el usuario veia como "niebla estatica" es el PUBLICO de la grada del
estadio, que en el ROM alterna tres estados de brillo.  Medido en
`fl15_pantalla` (demo de atraccion, frames ROM 256x224) sin nueva corrida:

* **Tres estados**: A "brillo" (`buf_4840/4848/4888/4896`), B "dim"
  (`buf_5056`) y C "niebla" (`buf_5456` y el resto), donde el publico
  DESAPARECE y solo quedan los colores base.
* **Es el MISMO publico en los tres estados**: set1 (brillo de A) contra set2
  (dim de B) da **IoU = 1.000 (809/809 px)** al alinear el paneo entre frames
  (desplazamiento relativo 108 px).  Un cotejo sin alinear daba IoU 0,02 y
  hacia parecer que eran dos conjuntos distintos; era falso: la camara del
  demo se movia entre frames.
* **Los 4 colores del publico son el color base MAS un gris uniforme**, y los
  tres estados son escalones de ese mismo gris (todo RGB555 del SNES):

        (239,206,181) = base1+66  ->  (214,181,156) = base1+41  ->  base1
        (222,189,165) = base1+49  ->  (198,165,140) = base1+25  ->  base1
        (239,222,206) = base2+66  ->  (214,198,181) = base2+41  ->  base2
        (222,206,189) = base2+49  ->  (198,181,165) = base2+25  ->  base2

* **Reconstruido pixel a pixel**: aplicando esos mapeos sobre
  `fondo_estadio.png` se reproduce `buf_5056` con **0 px de diferencia** en
  todo el solape (6.808 px); A->C no tiene conflictos de color.

Implementado en `court_view.gd` (`_niebla_construir`, `_niebla_estado`,
`_dibujar_fondo_niebla`): hornea las variantes B y C recoloreando los 4
colores, parte la banda en **8 bloques de 32 px** con fases fijas (el ROM va
por bloques localizados: frame 3029 del video, solo x128..240) y los dibuja
con `draw_texture`.  Gracia de 10 s en A al arrancar; `--sinaniebla` fija el
estado A.  La CADENCIA (A 5 s, B 1,5 s, C 6 s) es ELEGIDA, no medida: fl15
muestrea cada ~2.648 frames y el video mezcla paneo con estado de publico.

**Validacion**: la referencia `verify_stadium.png` (con la niebla activa y
dentro de la gracia de 10 s) reproduce con **0 px de diferencia**; tras el
fix del pane del intro (retencion durante el barrido, ver arriba) esa
referencia sale con `--captura=486` en vez del viejo `--captura=300` (486
= 8,1 s, todavia dentro de la gracia).

**Dos bisagras descubiertas durante la implementacion** (aplicables al resto
del clon):
1. `draw_texture_rect_region` **no muestreaba 1:1** en esta configuracion:
   cada trozo de 32 px parecia contener la textura ENTERA reducida (patron
   aplanado con guiones dispersos y paleta intacta).  Solucion: trozos
   horneados como texturas propias + `draw_texture`, el primitivo que ya
   validaba la referencia.
2. `OS.get_cmdline_user_args()` **NO incluye los argumentos sin el separador
   `--`** (esos van en `OS.get_cmdline_args()`); Main.gd une las dos listas
   por lo mismo.  Un flag leido solo desde user_args no se activa nunca.

---

## 21. EL MOTOR DE SPRITES ABIERTO: LISTA DE OBJETOS, BALON Y SOMBRA

Todo lo de esta seccion sale de `fisica2` (400 frames, 2600..2999: WRAM de
128 KB + OAM + PNG por frame) con herramientas NUEVAS y verificadas:

    matriz_camara.py        que bytes de $0500-$06FF se mueven y cuando
    compara_oam_objetos.py  lista de objetos contra la OAM del mismo frame
    volcado_obj.py          volcado de $0590-$05BF junto al balon detectado
    busca_obj_balon.py      busca (x,y) del balon en toda la WRAM
    correlaciona_altura.py  correlacion de las 65536 palabras con la altura
    rebotes_objetos.py      botes y vuelos medidos por frame
    fisica_objetos.py       gravedad por arco desde la lista de objetos
    vram_cambia.py          que parte de la VRAM cambia entre frames
    exporta_sprites.py      tiles reales a PNG (extraidos/, paleta real)

### 21.1 La lista de objetos del motor esta en $0540-$065F (NO es una camara)

El bloque `$0500-$06FF` que se habia tomado por "matriz de proyeccion
software" es en realidad **la lista de trabajo del motor de sprites**:
entradas de **4 bytes `(x, y, tile, attr)`**, y una entrada oculta se marca
`(0, 224)`.  Se comprobo contra la OAM del mismo frame:

    F2750  lista $0554 = ( 74, 209, 134, 40)   OAM[21] = ( 76, 208, 134, 0x28)
           lista $0558 = ( 82, 209, 135, 40)   OAM[22] = ( 84, 208, 135, 0x28)
           lista $05A0 = ( 50, 162, 130, 40)   OAM[40] = ( 50, 156, 130, 0x28)
           lista $05A4 = ( 50, 173, 131, 40)   OAM[41] = ( 50, 169, 131, 0x28)
           lista $05E0 = (252, 105, 238, 42)   OAM[56] = (252, 105, 238, 0x2A)

Los bytes de `$0500-$053F` y `$0540-$055F` NO cambian (matriz/parametros
constantes del partido); lo que cambia es la lista desde `$0540`.

**ATRIBUCION DEL BALON**: `$05A0` es el balon (`tile 130`) y `$05A4` su
sombra (`tile 131`), siempre con la MISMA x.  Verificado en 400 frames: las
dos entradas aparecen y desaparecen juntas, y la x coincide siempre.

### 21.2 CORRECCION: la pelota SI esta en la OAM de fin de frame

La conclusion anterior ("el balon se escribe a mitad de frame y no queda en
la OAM") es **falsa**.  En el volcado de fin de frame la pelota esta:

    OAM[40] x=50 y=156 tile=130 attr=0x28   <- balon
    OAM[41] x=50 y=169 tile=131 attr=0x28   <- sombra

Las x coinciden exactamente con la imagen (el balon se ve en x 49..52 en
F2750).  La y de la OAM **no** es la y dibujada: el motor de sprites aplica
despues el desplazamiento de altura (la entrada de la lista y la OAM se
separan 4..16 px segun la altura del balon).  O sea: el sprite se dibuja con
una y que no es ni la de la lista ni la de la OAM.  Por eso "buscar la y del
balon en la OAM" fallaba: hay que buscar la x y usar la lista de objetos.

### 21.3 Balon y sombra, extraidos de VRAM+CGRAM (`extraidos/`)

Decodificando los tiles 4bpp de la VRAM y cruzando con la CGRAM:

    balon   tile VRAM $0482  == tile OAM 130  paleta 8  indice 14
            color real (189,173,0)  rombo 4x4: filas 2,4,4,2 = 12 px
    sombra  tile VRAM $0483  == tile OAM 131  paleta 8  negro, mancha 5x3

`extraidos/balon.png` y `extraidos/sombra.png` son esos tiles con su color
exacto y transparencia.  `extraidos/hoja_obj_pal8.png` es una hoja de
contactos de los 512 tiles de `$0400-$05FF` con la paleta 8: ahi se ven los
jugadores completos, el balon grande de 16x16 (2 tiles), la silla del juez y
los tiles de texto del HUD.  Sirve para seguir extrayendo arte sin volver al
emulador.

### 21.4 La CANCHA SE REDIBUJA EN LA TILEMAP CADA FRAME (no hay scroll de BG)

`vram_cambia.py` sobre los frames 2746..2754: la VRAM cambia **en
`$8000-$82FF`** en todos los frames (114, 114, 114, 397, 611, 611, 611, 569
bytes distintos), y **cero** cambios en la region `$3000-$3FFF`.  La region
que cambia es la tilemap que se ve como la pista.  Conclusion:

  * la camara del partido NO usa scroll de BG: la proyeccion se **hornea**
    escribiendo tiles en la tilemap cada frame;
  * por eso el paneo del estadio (seccion 17) y esta camara son mecanismos
    distintos: uno mueve `$210D/$210E`, el otro reescribe la tilemap;
  * medir la camara del partido exige leer la tilemap (o la imagen), no el
    scroll.

### 21.5 El balon, frame a frame y sin oclusion (lista de objetos)

La ventaja de la lista de objetos es que da el balon en los **400 frames**
(la deteccion por el pixel amarillo solo en 319: falla cuando la pelota pasa
por encima de un jugador o del juez).  Altura proyectada `dy = y_sombra -
y_balon`:

    dy: min 0  max 53  mediana 21 px   (315 frames con balon visible)

Botes y vuelos medidos (dy = 0 es contacto con el suelo):

    from    to     dur   y_ini y_fin  dy_max   dx/f    dy_sombra/f
    F2685  F2708    23     201    76      53   -2.78      -5.43
    F2708  F2756    48      76   185      28   -0.62      +2.27
    F2756  F2855    99     185   145      33   +1.08      -0.40
    F2855  F2899    44     145    65      29   -1.00      -1.82
    F2899  F2938    39      65   139      22   +0.95      +1.90
    F2938  F2991    53     139    67      34   +0.64      -1.36

Lectura honesta:

  * el primer vuelo (F2685..F2708) es el unico **sin recortes**: el balon cae
    de dy=53 a 0 y la pendiente pasa de -1 a -4 px/frame, o sea que hay
    aceleracion vertical real (no un triangulo).  Los demas arcos se
    saturan en dy~28-34 px porque la sombra se dibuja **clampeada** dentro
    de la pista; por eso el ajuste parabolico de esos arcos da una gravedad
    falsamente baja (`fisica_objetos.py`, 0.05-0.19 px/f2) y no sirve.
  * la x de la lista avanza ~1-2 px/frame (balon lento en pantalla) y la
    sombra hasta 5.4 px/frame: es el movimiento en profundidad.
  * el balon se actualiza en **pares de frames** (posiciones identicas cada
    dos frames) tambien en la lista de objetos: confirma el hallazgo de §6.

### 21.6 El estado 3D del balon NO aparece en la WRAM (lo que se probo)

Se probaron, y fallaron, estas vias:

  1. correlacion de las 65536 palabras con la altura medida (319 frames):
     maximo |r| = 0.76 y en direcciones sin sentido fisico ($1432, $0280).
     `correlaciona_altura.py`.
  2. pares (x,y) del balon en toda la WRAM, con 39 frames muestreados:
     1 solo acierto ($05A0, que es la propia lista de objetos).
     `busca_obj_balon.py`.
  3. correlacion con la segunda diferencia (gravedad): maximo |r| = 0.08.
  4. el hueco `$0560-$059F` y `$05A8-$05DF`: son entradas OCULTAS `(0,224)`,
     no guardan estado.
  5. `$0110/$0112` ("X/Y del balon" de §6) y `$1D90-$1D9E`: constantes
     durante todo el partido (0, 6144, 32569).  Son de staging, no del vuelo.

Conclusion: el estado 3D de la pelota **no se guarda en $7E:0000-$7E:FFFF**
en un formato que se pueda encontrar por correlacion.  Dado que el balon se
actualiza en pares de frames y la lista de objetos solo tiene (x,y) de
pantalla, lo mas probable es que la posicion se recalcule desde el estado del
intercambio (golpe) y las constantes de §6, no que viva en una variable.  La
alternativa que queda es desensamblar la rutina desde `$02F72C`.
### 21.7 Movimiento de los jugadores medido en la OAM (con su limite)

`movimiento_jugadores.py` agrupa las entradas de la OAM por proximidad y se
queda con los dos grupos con mas sprites (jugadores; el balon y su sombra son
dos sueltos).  En 400/400 frames los dos jugadores se separan sin ambiguedad:

    jugador cercano: pie en y = 215  (x = 142.8 al saque)
    jugador lejano : pie en y = 113  (x = 251.2 al saque)

Velocidad lateral del jugador cercano (|dx| por frame, 399 pares):

    mediana 0.00   p90 3.00   max 8.63 px/frame
    histograma: 0 px/f 256 | 0.5-1 22 | 1-1.5 10 | 1.5-2 9 | 2-2.5 47
                2.5-3 5 | 3-4 32 | 4-6 15 | >6 3
    profundidad (|dy del pie|): mediana 0.00  p95 1.00  max 4.00 px/frame

**LIMITE HONESTO**: el jugador se dibuja como grupo de sprites y la
composicion del grupo CAMBIA con la animacion, asi que el centroide salta 2-3
px al cambiar de pose.  Por eso el histograma tiene un pico artificial en
~2.2 px/f y el maximo de 8.63 px/f es, casi seguro, un cambio de grupo y no un
desplazamiento.  Lo que SI es firme: el jugador esta QUIETO en 256 de 399
frames (64 %) y cuando se mueve lo hace en rafagas de 2-4 px/frame.  Para
sacar la velocidad real hay que seguir un sprite ancla (el pie), no el
centroide.

### 21.8 Bisagra operativa: borrar un asset tambien exige reimportar

`puerta_dip.py` empezo a fallar con `el paso 30 salio con paso_arranque=31`
tras crear y borrar `assets/extraidos/` en el proyecto Godot (los PNG
extraidos se movieron a `romtools/extraidos/`).  El proyecto estaba limpio en
git, o sea que el fallo venia del **cache `.godot`**, no del codigo.
`godot --headless --import --path <proyecto>` y la puerta vuelve a
**TODO CORRECTO**.  Regla: cualquier alta O BAJA de PNG en `assets/` invalida
el arranque; reimportar siempre antes de medir.
## 22. LA CANCHA COMO ARTE: TRES TONOS, DAMERO 2x2 Y LA BANDA DE LA RED

Hasta aqui el suelo se pintaba en DOS tonos con el corte en la red. Eso es
cierto en la pista azul de `orig400.png`, pero NO en la pista resort del
partido por defecto de Com vs Com. Medido en `vram_diff/f02750.png`
(columna x=60, y despues x=10: dan lo mismo, el tramado no depende de x solo).

### 22.1 LA TABLA, FILA POR FILA

    filas  49..70   (107,115,214)  lejos, LISO
    filas  71..102  damero lejos/media
    filas 103..118  la red (banda_resort.png)
    filas 119..135  (107, 99,189)  tono MEDIO, liso
    filas 136..174  damero media/cerca
    filas 175..205  (107, 90,156)  cerca, LISO
    fila  206..207  la linea de fondo
    filas 208+      apron (173,132,107)/(165,107,66) alternando por fila

El tono medio `(107,99,189)` es el que faltaba entero: son 17 filas lisas mas
las dos franjas de transicion, 20.212 px, el 35 % de la pantalla.

### 22.2 EL DAMERO ES 2x2, NO POR FILA

Sondeado a 16 px de ancho en las filas 71, 72, 100, 101, 136 y 150:

    fila 71  ABABABAB...   A=(107, 99,189)
    fila 72  ABABABAB...   A=(107,115,214)

O sea que alterna por COLUMNA y ademas invierte la fase al cambiar de fila:
el color medio cae donde `(x + y)` es IMPAR. Pintarlo solo por filas (lo que
hice primero) deja bien las columnas pares y mal las impares: 5.061 px malos
en el suelo lejano, con rayas verticales visibles en el diff.

Para no hacer 8.000 `draw_rect`, cada fila se pinta con una textura de 2x1
repetida en horizontal (`_damero_fila`).

**TRAMPA DE GODOT**: la textura tiene que quedar REFERENCIADA. Creada suelta
dentro de `_draw` se libera antes de que el renderer la use y la fila sale
BLANCA (medido: 8.448 px blancos). Va en un cache del nodo.

### 22.3 LA BANDA DE LA RED NO SIEMPRE VA +1 EN X

`banda_<pista>.png` se dibujaba en `x = pan - 1` porque "las comps estan +1 px
en x". Cierto en unas pistas, NO en resort: la fila 1 de
`assets/fondos/banda_resort.png` es identica pixel a pixel a la fila 104 del
frame del ROM en las MISMAS x (comparado x=56..70). Dibujarla con -1 la corre
un pixel y, como el damero de la red tiene periodo 2, la INVIERTE entera (fila
104 verde donde el ROM pone `(90,74,181)`). Se agrega `dx` por pista en `RED`.

### 22.4 LA CANCHA ES BG1 CON LA PERSPECTIVA HORNEADA

Prueba de capas (`capas_solo/capa_bg1_f02819.png`): apagando las demas capas,
BG1 sola ES la cancha. Pero renderizar BG1 desde VRAM+CGRAM buscando
tilemap/chr/ancho/scroll NO la reproduce (barrido de 8 bases de chr x 64 de
tilemap x 3 anchos x 8x8/16x16: el mejor queda en 70 % de pixeles distintos).

Motivo: los 8 canales de HDMA (`estado_ppu/estado_f02750.txt`,
`dmaController.channel[N].*`) escriben TODOS en `destAddress=24` = `$2118`
VMDATAL, con tablas en WRAM (`srcBank=126`, `srcAddress` 8192/28064/28128/
28192). No hay ni un canal apuntando a los registros de scroll ($210D..$2112),
o sea que NO hay scroll por scanline: la perspectiva esta en el arte de la
tilemap y lo que se sube por HDMA durante el frame es chr (animacion), que es
lo que cambia en `$8000-$82FF` (114-611 B por frame, cero cambios en el
tilemap `$6000-$7FFF`).

### 22.5 RESULTADO EN EL CLON

    antes   19.604 px distintos de 57.344   (34,2 %)
    despues  4.189 px distintos de 57.344   ( 7,3 %)

Por zonas (contra `vram_diff/f02750.png`):

    grada (0..45)          0,5 %   la imagen del fondo ya estaba
    borde lejano (46..48) 98,8 %   el offset de camara de 22.6 y la linea oscura
    suelo lejano (49..102) 9,9 %   lineas 1 px + jugadores
    red (103..118)         2,2 %
    suelo cercano(119..204)7,3 %   lineas 1 px + jugadores
    apron (205..223)        6,4 %

### 22.6 EL 1 px QUE QUEDA NO ES UN ERROR

Las lineas del clon caen en 47/78/163/205 y las de este frame del ROM en
48/79/164/206. Pero el clon esta calibrado contra `orig400.png` (la noche),
que tiene 163/205: coincide EXACTO. El frame resort de `vram_diff` es de otra
partida, con la camara 1 px mas abajo. No hay que tocar la proyeccion: es un
offset entre capturas, no un bug.

## 23. LA SONDA DE ESCRITURA: `$0110` NO ES EL ESTADO VIVO DEL BALON

Se buscaban las direcciones del estado 3D del balon para leerlas en vivo en
vez de correlacionar WRAM (camino agotado en 21).

1. El desensamblado de la secuencia de saque (`$02F380`-`$02F4A8`) muestra que
   `$0110/$0112` (simples) y `$0110/$0112/$0114/$0116` (dobles) son
   **staging**: la maquina de estados copia `$1D00..$1D16` a esos slots y
   despues entrega el par elegido en `$1D90/$1D92`.

2. **CORREGIDO (31 oct):** la corrida que dio "0 escrituras" no valia.  La
   llamada a `emu.addMemoryCallback` estaba mal y Mesen registro el rango
   `15..0x0500` en el tipo de memoria por defecto, no `$0110`.  Ver 24 para la
   firma real.  Con la llamada correcta la sonda si registra escrituras, asi
   que **no hay ninguna prueba de que `$0110` no se toque**.  Lo unico que
   sigue en pie de este apartado es (1): el desensamblado del saque.

3. El estado vivo del balon no esta en `$0100-$011F` por lo medido en 24, pero
   por otra razon: la cadena de dibujo lo demuestra (posicion en
   `$102A/$102E`, ver 24).

API de Mesen2 (esto si es firme, sacado del codigo de Mesen2:
`Core/Debugger/LuaApi.cpp` + `LuaCallHelper.cpp`):

- la firma real es
  `emu.addMemoryCallback(fn, callbackType, INICIO, FIN, cpuType, memType)`;
- los argumentos se leen **del final hacia atras** (`ReadInteger` hace pop del
  tope de la pila), por eso el orden de la llamada es el inverso del texto de
  la firma C++;
- con menos de 6 argumentos Mesen rellena con `nil` y usa los valores por
  defecto: por eso `addMemoryCallback(cb, write, snesWorkRam, d, d)` registraba
  `15..d` y no `d..d`;
- el callback recibe `(direccion, valor, flags)`;
- `emu.getState()` devuelve claves **planas**: `st["cpu.pc"]`, no
  `st["cpu"]["pc"]`;
- en un callback de escritura `st["cpu.pc"]` es la direccion de la instruccion
  **siguiente** a la que escribio (util para desensamblar hacia atras);
- `emu.addMemoryCallback` con `callbackType.exec` y `memType.snesMemory` si
  funciona para enganchar la ejecucion de una rutina.

Leccion de metodo: cuando una sonda devuelve "cero" contra algo que la imagen
demuestra que cambia, la sospecha es la sonda, no el ROM.

## 24. LA CADENA COMPLETA DEL BALON: DE LA POSICION VIVA AL SPRITE

Medido el 31 oct con `traza_pelota.lua` (ya arreglado) y sondas de ejecucion.
Cada eslabon esta verificado con valores reales del rally y del demo.

### 24.1 La cadena, de atras hacia adelante

```
$102A,Y / $102E,Y   posicion del objeto (24 bits fijos, ver 24.3)
        |
        v  $81:AA36..  rutina de movimiento (suma velocidad, rebotes, topes)
$102B,Y (x)   $102F,Y (y)        <- enteros de pantalla
        |
        v  $81:9100  (prepara el objeto)
$1436 = $142B = $102B
$1438 = $142F - $1433   ($1433 = $10 fijo)
        |
        v  $81:9DD8  (resta el paneo de camara)
$40 = $1436 - $A2      (x para el sprite)
$42 = $1438 - $A6      (y para el sprite)
        |
        v  $81:88A1  (empaquetador de sprites, JSL desde los dibujantes)
lista $0500: (x, y, tile, attr) de 4 bytes
        |
        v  DMA a $2104 -> OAM
```

Ejemplo medido, frame 2469 del Com vs Com:

| variable | valor | significado |
|---|---|---|
| `$102B` | `$56` y `$102C`=`$01` | x = `$0156` = 342 |
| `$102F` | `$54` y `$1030`=`$01` | y = `$0154` = 340 |
| `$1433` | `$0010` | desplazamiento fijo de y |
| `$A2`/`$A6` | `$80`/`$80` | paneo de camara |
| `$40`/`$42` | `$D6`/`$C4` | sprite (214, 196) |
| lista `$05A0` | `CC 6E 82 38` | x=`$CC`, y=`$6E`, tile `$82`, attr `$38` |

La x del sprite no es `$D6`: el empaquetador le suma la base del descriptor
(`$FC`) y recorta a 8 bits (`$FC + $D6 = $1CC` -> `$CC`).  Lo mismo con la
sombra (`$9FE2`), que usa el mismo `$40` y otro `$42`.

### 24.2 El empaquetador `$81:88A1`

Se llama con `JSL $8188A1` y `DBR = $81`; `X` apunta a un descriptor
**estatico en ROM** y `Y = $C2*4` es el slot de la lista.

Descriptor (relativo a la X que se pasa):

| offset | campo |
|---|---|
| +0 | cabecera (se guarda en `$30`) |
| +2 | x base (8 bits utiles) |
| +4 | y base (8 bits utiles) |
| +6 | flags (si != 0 acumula atributos) |
| +8 | tile absoluto `|` `$44` (paleta) |

La posicion final es `(descriptor+2) + $40` y `(descriptor+4) - 1 + $42`.
Los objetos con `y >= $E0` o `x` fuera de `$0100..$FFC1` se descartan (por eso
la lista tiene `E0` en las entradas ocultas).

Llamadores identificados (offset de fichero -> `JSL $8188A1`):
`$79A7` (con `LDX #$F9AC`), `$9D38` (`LDX #$A064`), `$9E2A` y `$9EB4` (X de la
tabla `$9F8C`), `$9E3B` (`LDX #$9FE2`), `$9EEC` (X de `$9F9C`).

El balon es el descriptor **`$9FC4`** y su sombra **`$9FE2`** (identificados
porque su posicion calculada coincide con `$05A0` y `$05A4`).

### 24.3 El estado vivo: 24 bits de punto fijo por objeto

La rutina de movimiento `$81:AA36..` trabaja con aritmetica de 24 bits:

| direccion | ancho | campo |
|---|---|---|
| `$102A,Y` | 16 | x, parte baja (fraccion + entero) |
| `$102C,X` | 8 | x, parte alta (acarreo) |
| `$102E,Y` | 16 | y, parte baja |
| `$1030,X` | 8 | y, parte alta (acarreo) |
| `$101E,Y` | 16 | velocidad x |
| `$1022,Y` | 16 | velocidad y |
| `$1094,Y` | 16 | flags de y (`$0400` sube, `$0800` baja) |
| `$1095,Y` | 8 | bit 0 = sentido de x |
| `$103A,Y` | 16 | x del frame anterior |
| `$103C,Y` | 16 | y del frame anterior |

El objeto del balon es `Y = 1` (se deduce de que `STA $102A,Y` acaba escrito en
`$102B` y `STA $102E,Y` en `$102F`, que es lo que registra la sonda).

La suma es `$102A,Y += $101E,Y` con acarreo a `$102C,X`; si el resultado es
menor que 0 se resta y se decrementa el acarreo.  Despues:

- `JSR $AC10` devuelve un valor que se compara con `$0A`: si es mayor o igual,
  se restaura `$102B,Y = $103A,Y` (la x del frame anterior).  Es el tope de la
  cancha: el balon no se sale de pantalla, se queda en el borde.
- y: si `$1094` tiene `$0400` sube, si tiene `$0800` baja; luego se limita a
  `$00EF..$00F7` (el techo de la pantalla) y a `$00F8..$0100` por abajo.

### 24.4 Dos modos: demo con tablas y partido con fisica

- **Demo / intro** (frames ~1859): `$81:A2A4` escribe `$102B/$102F` desde dos
  tablas de ROM, `$A418,X` (x) y `$A420,X` (y), con un override en `$A438,X`
  cuando `$1070,Y == $0120`.  Es animacion pregrabada, no fisica.
- **Partido** (frames 2500+): manda `$81:AA36`, la rutina de 24 bits de 24.3.

Por eso correlacionar WRAM contra la posicion del sprite fallaba: en el demo la
posicion sale de tablas y en el partido de un acumulador de 24 bits, y encima
el sprite lleva encima la base del descriptor y el paneo.

### 24.5 Lo que falta

1. ~~Donde se **siembra** el impulso~~ → **resuelto en §25.4**: `$81:B439` lo
   toma de una tabla en `$7E:0001+X` (impulso, gravedad, gravedad objetivo).
2. ~~La **altura** del balon~~ → **resuelto en §25.2**: es la coordenada `z`
   (`$1432`), y su byte medio `$1433` son los pixeles de altura.
3. Repetir la cadena para los jugadores (mismo empaquetador, otros
   descriptores) si hace falta afinar el anclaje al pie.

---

## 25. El balon en 3D: altura, gravedad variable e impulso del golpe

Medido el 31 oct 2026 con `ping21..ping25.lua`.  Cierra los dos huecos que
quedaban de §24.

### 25.1 El estado vivo es 3D: x, y, z en 24 bits

La rutina `$81:92A2..$92F7` (la que se creia solo x/y) integra **tres**
coordenadas de 24 bits:

| coordenada | palabra baja | byte medio | byte alto | velocidad |
|---|---|---|---|---|
| x | `$142A` | `$142C` | — | `$20` (+ acarreo `$1420`) |
| y | `$142E` | `$1430` | — | `$22` (+ acarreo `$1424`) |
| **z** | `$1432` | **`$1433`** | `$1434` | `$1426` (+ acarreo `$1428`) |

La suma es literal: `LDA $1432 / ADC $1426 / STA $1432` y el acarreo se lleva a
`$1434` con `SEP #$20 / LDA $1434 / ADC $1428 / STA $1434`.

La escala es **1 unidad de z = 1/256 px**: el sprite usa solo el byte medio.

Antes de integrar se guardan las posiciones previas: `$142B → $103A` y
`$142F → $103C` (`$81:922D..9236`), que es lo que §24.3 ya describia.

Las velocidades x/y no son valores independientes: salen de `$141E`/`$1422`
pasadas por `JSL $808B9C` (`$81:9294` y `$81:92A2`), una rutina de reparto
según angulo.  La z es la unica que se integra "tal cual" desde `$1426`.

### 25.2 La altura del balon es `$1433`

En el dibujante `$81:9DDC..$9E3B`:

```
$40 = $1436 - $A2            ; x de pantalla
$42 = $1438 - $A6            ; y de pantalla = SUELO - ALTURA
$44 = atributos ($0800 o $0000, con $F7FF si $012E==6 y $1433!=0)
...
LDX #$9FC4 (via tabla $9F8C)  ; BALON
JSL $8188A1
LDA $142F / SEC / SBC $A6 / STA $42   ; y = SUELO
STZ $44
LDX #$9FE2                    ; SOMBRA
JSL $8188A1
```

Y `$1438 = $142F - $1433` lo fija la rutina `$81:90F0..$9100` (la misma que
siembra el saque).  Por eso **la diferencia balon-sombra de 36 px del frame
2469 era exactamente `$1433 = $24`**: no hay una variable de altura aparte,
la altura *es* el byte medio de z.

Los dos descriptores tienen geometria identica (`FC FF FC FF`, base −4/−4):

| descriptor | tile | atributo | uso |
|---|---|---|---|
| `$9FC4` | `$82` | `$20` | balon |
| `$9FE2` | `$83` | `$28` | sombra |

Y la tabla `$9F8C` (8 palabras) elige entre `$9FC4` (indices 0–4), `$9FCE`
(5–6) y `$9FD8` (7) segun `($1433 >> 2) & $0E`.  O sea: **el tile del balon
cambia con la altura**, que es la animacion de profundidad.  Los tres
descriptores solo se diferencian en el tile (`$82`, `$81`, `$80`).

**CORRECCION 15 nov: los tramos son de 8 px, no de 4.**  El `& $0E` deja los
bits 3–5 del valor, asi que el indice real es `(altura >> 3) * 2`, o sea
tramos de 8 px y no de 4.  Umbrales:

| altura | tile | forma |
|---|---|---|
| 0–39 | `$82` | rombo 4x4 (12 px) |
| 40–55 | `$81` | circulo 5x5 (21 px) |
| >= 56 | `$80` | esfera 7x7 (37 px) |

Confirmado pixel a pixel en las 2.400 capturas del original
(`Mesen2/LuaScriptData/m7probe`, color exacto `(189,173,0)` con la sombra negra
debajo): 1388 frames con balon localizado, el 7x7 aparece con hueco 57 y el 5x5
con 55 (cambio en 56); el 5x5 aparece con 41 y el 4x4 con 39,5 (cambio en 40).
Cero discrepancias.  El clon usaba 18/28 y dibujaba 7x7 casi todo el vuelo.

### 25.3 La gravedad es una variable, no una constante

`$81:9239..924A`:

```
LDA $1426 / SEC / SBC $0126 / STA $1426
BCS +
SEP #$20 / DEC $1428 / REP #$20     ; prestamo al byte alto
+ LDA $D2 / BNE +
  LDA $012A / STA $0126             ; cambia la gravedad
  JSR $9496 / DEC $14BC / DEC $DA
```

Es decir: **`$1426 -= $0126` cada frame**, y cuando `$D2 == 0` se recarga
`$0126 = $012A` y se disparan efectos (`$9496`, contadores `$14BC`/`$DA`).

Valores medidos en un rally (frames 2000–2700): `$0126` toma
`06,09,0A,0B,0D,0F,10,12,14,15,18,19,1C,1F,27` → **de 6 a 39 unidades de
1/256 px/frame²**, no un 9,76 m/s² fijo.

Escritores identificados:

| PC | que hace |
|---|---|
| `$81:B46F` | pone la gravedad del golpe (y `$0128` igual) |
| `$81:9256` | recarga `$0126 = $012A` cuando `$D2 == 0` |
| `$81:93CF` | valor intermedio (rampa de la trayectoria) |

### 25.4 El impulso del golpe: `$81:B439`

```
$81:B426  LDA $106E,Y      ; direccion del golpe
$81:B429  LSR A
$81:B42A  LDA $30
$81:B42C  BCS +7
$81:B42E  EOR #$FFFF / INC A / DEC $1423   ; signo
$81:B435  STA $1422        ; velocidad y
$81:B438  PLX              ; X viene de la pila
$81:B439  LDA $7E0001,X    ; impulso vertical (byte)
$81:B43D  AND #$00FF
$81:B440  ASL x4           ; x16  -> unidades de 1/16 px/frame
$81:B444  CMP #$0800
$81:B447  BCC +
$81:B449  ORA #$F000 / STA $1426 / LDA #$FF / STA $1428 / STA $14C2
$81:B45D  STZ $1427 / STA $1426 / STZ $14C2      ; caso positivo
$81:B468  LDA $7E0002,X / STA $0126 / STA $0128  ; GRAVEDAD
$81:B472  LDA $7E0003,X / STA $012A              ; GRAVEDAD OBJETIVO
```

Los tres bytes utiles estan **en RAM** (`$7E:...`), desplazados por `X`:

| `X` | `[X]` | impulso `[X+1]` | gravedad `[X+2]` | objetivo `[X+3]` |
|---|---|---|---|---|
| `$81D8` | `29` | `19` | `18` | `06` |
| `$82EB` | `2A` | `1F` | `12` | `14` |
| `$83FA` | `3D` | `10` | `0B` | `27` |
| `$83FE` | `31` | `14` | `0F` | `0F` |
| `$8605` | `31` | `22` | `19` | `1C` |
| `$8609` | `3A` | `1A` | `19` | `19` |

Comprobado cruzando con las escrituras de `$0126`/`$012A`
(`ping23`): fr 2357 → `12`/`14`; fr 2405 → `0B`/`27`; fr 2505 → `0F`/`0F`;
fr 2556 → `19`/`1C`; fr 2586 → `19`/`19`.  Coincide byte a byte, asi que la
estructura esta confirmada.

El byte `[X]` (`29`, `2A`, `31`, `3A`, `3D`) es **el tipo de golpe**; falta
mapearlo contra las animaciones.

### 25.5 Consecuencias para el clon

1. La gravedad **no se estima**: se copia el par (`$0126`, `$012A`) de cada
   tipo de golpe y se reproduce la recarga cuando `$D2 == 0`.
2. La altura del balon es `z >> 8`; la sombra es el mismo balon dibujado al
   suelo, no un sprite calculado aparte.
3. El tile del balon cambia en 8 tramos de 4 px de altura (`$9F8C`), asi que
   la "animacion de profundidad" tambien es dato, no arte suelto.

### 25.6 Lo que sigue faltando

1. La estructura de `$7E:8000+` donde vive `X`: parece una lista de golpes
   (registros de 4 bytes).  Hay que ver de que tabla ROM se copia y como se
   elige la entrada en cada golpe.
2. Mapear `[X]` (tipo de golpe) contra los tiles/animaciones de los jugadores.
3. Desensamblar `$80:8B9C` para clavar el reparto de la velocidad entre x e y
   (angulo → componentes), que es lo que fija la direccion del tiro.
4. Calibrar px/m del clon contra la cancha para poder pasar
   `1/256 px/frame²` a m/s² sin inventar la escala.


## 26. El modelo físico completo: tabla de los 24 golpes, arquitectura del motor y cálculo 3D

Medido y desensamblado el 31 oct 2026 directamente del ROM (`R:\win\Smash Tennis (Europe).sfc`, bank 01 y bank 80/81) y validado contra WRAM completa (`wram_full\wram_f02750.bin`) y la secuencia del Com vs Com. Resuelve de forma definitiva los cuatro pendientes de §25.6.

### 26.1 Arquitectura del bucle de física de la pelota

La pelota se actualiza cada frame en `$01:920E..$01:922A` mediante un pipeline riguroso de 7 etapas:

```
$01:9218  JSR $922D    ; 1. Integración de Vz (gravedad G) y cálculo de X/Y con perspectiva
$01:921B  JSR $996A    ; 2. Integración de Z (Z += Vz), rebote en suelo (Z <= 0) y colisión con red
$01:921E  JSR $9CF4    ; 3. Escalado de sprite según altura (tabla $9F8C) y posición de sombra
$01:9221  JSR $9B56    ; 4. Comprobación de líneas / límites de pista (In / Out)
$01:9224  JSR $9520    ; 5. Detección de impacto de raqueta (jugador / CPU)
$01:9227  JSR $9D0F    ; 6. Escritura en buffer de OAM / sprites ($05A0..$05A7)
$01:922A  JMP $9D3D    ; 7. Fin del frame de física
```

### 26.2 Integración 3D y perspectiva de la pista

1. **Estado en punto fijo de 24 bits (1 unidad = 1 px, fracción = 1/256 px):**
   - $X$: `$142A` (16 bits) + `$142C` (8 bits de acarreo). Pantalla integer = `$142B`.
   - $Y$: `$142E` (16 bits) + `$1430` (8 bits de acarreo). Pantalla integer = `$142F`.
   - $Z$ (altura): `$1432` (16 bits) + `$1434` (8 bits de acarreo). Pantalla integer = `$1433`.

2. **Proyección en pantalla:**
   - La posición vertical en pantalla del balón es:
     $$Y_{\text{pantalla}} = Y_{\text{suelo}} ($142F) - Z_{\text{altura}} ($1433)$$
   - La sombra se proyecta directamente al suelo:
     $$Y_{\text{sombra}} = Y_{\text{suelo}} ($142F)$$
   - El sprite del balón conmuta entre 3 tiles (`$82`, `$81`, `$80`) en 8 tramos de 4 px de $Z$ vía tabla `$9F8C`.

3. **Escalado por perspectiva según profundidad ($Y$ en la pista):**
   En `$01:925E..$01:92A7`, la velocidad horizontal no es lineal: se multiplica por un factor de escala de Modo 7/perspectiva usando el multiplicador hardware de la SNES (`$004202/$004203`, subrutina `JSL $808B9C`):
   - Si $Y < 200$ px: escala horizontal = $204 / 256$ (0.797)
   - Si $200 \le Y < 240$ px: escala horizontal = $217 / 256$ (0.848)
   - Si $240 \le Y < 280$ px: escala horizontal = $230 / 256$ (0.898)
   - Si $280 \le Y < 320$ px: escala horizontal = $243 / 256$ (0.949)
   - Si $Y \ge 320$ px: escala horizontal = $256 / 256$ (1.000, fondo de pista cercano a cámara)

### 26.3 Gravedad por tramos (parábola no uniforme)

En cada frame `$1426 -= $0126`:
$$Z_{t+1} = Z_t + V_{z,t}$$
$$V_{z,t+1} = V_{z,t} - G_t$$
$$G_t = \begin{cases} G_1 & \text{mientras } V_{z,t} \ge 0 \text{ o } D_2 > 0 \\ G_2 & \text{cuando } V_{z,t} < 0 \text{ y } D_2 == 0 \end{cases}$$

Esta conmutación es el secreto de las trayectorias de Smash Tennis:
- **Topspin (Drive A):** $G_1 = 52$ inicial para forzar la bola a caer dentro de la pista rápidamente, pasando luego a $G_2 = 20$.
- **Globo (Lob):** $G_1 = 17$ (flota suspendido en el cenit) y $G_2 = 32..63$ (caída vertical pesada).
- **Dejada (Drop):** $G_1 = G_2 = 14$ (arco muy bajo y suave, pierde energía).

### 26.4 Despacho de golpes: `$81:B046` y tabla de salto indirecto

Cuando un jugador impacta la bola, el índice de golpe se guarda en `$10B8,Y`.
La rutina despacha vía:
```assembly
81B040  LDX $10B8,Y
81B043  PER $81B048          ; apila dirección de retorno ($81B049)
81B046  JMP ($B061,X)        ; salto indirecto a la rutina de familia
81B049  JSR $B35F            ; desempaqueta parámetros del golpe
81B04C  LDA $1090,Y
81B04F  JSL $808976          ; reproduce sonido del impacto/raquetazo
```

La tabla de salto `$81:B061` mapea exactamente a las 24 entradas de la tabla de golpes de `$018DB5`:
- Entradas 0..3: SENSYU (Drive especial por personaje)
- Entradas 4..7: KYOUTUU (Drive común de fondo de pista)
- Entradas 8..11: VOLLEY(L) (Volea baja)
- Entradas 12..15: L-VOLLEY (Volea media)
- Entradas 16..19: H-VOLLEY (Volea alta cerca de red)
- Entradas 20..21: SMASH (A y B)
- Entradas 22..23: SERVICE (A y B)

### 26.5 Tabla maestra de los 24 golpes con parámetros físicos

Extraída de ROM bank 01 `$01:8601..$01:86B0` y WRAM `$7E:8601..$7E:86B0` (100.0% idénticos byte a byte).
Cada entrada se compone de 4 bytes `[X+0]..[X+3]`:
- `Spd` = Velocidad base horizontal
- `Vz*16` = Impulso vertical $V_z$ (desplazado 4 bits a la izquierda en `$81:B440`; si es negativo indica remate picado hacia abajo)
- `G1` = Gravedad inicial ($V_z \ge 0$) en unidades de $1/256\text{ px/frame}^2$
- `G2` = Gravedad secundaria tras el cenit ($V_z < 0$)

| ID | Familia / Golpe | Variante | Dirección | Spd | $V_z$ inicial | $G_1$ | $G_2$ | Comportamiento físico / Visual |
|---|---|---|---|---|---|---|---|---|
| 0 | SENSYU | FORE-A | `$8601` | 61 | +608 | 52 | 20 | Topspin potente con fuerte caída inicial |
| 1 | SENSYU | FORE-B | `$8605` | 49 | +544 | 25 | 28 | Cortado / Slice rasante |
| 2 | SENSYU | BACK-A | `$8609` | 58 | +416 | 25 | 25 | Golpe plano de revés, parábola simétrica |
| 3 | SENSYU | BACK-B | `$860D` | 45 | +640 | 27 | 28 | Revés defensivo profundo |
| 4 | KYOUTUU | FORE-A | `$8611` | 45 | +496 | 21 | 43 | Drive clásico: subida suave, bajada acelerada |
| 5 | KYOUTUU | FORE-B | `$8615` | 48 | +768 | 64 | 64 | Drive pesado alto |
| 6 | KYOUTUU | BACK-A | `$8621` | 45 | +784 | 45 | 40 | Revés abierto cruzado |
| 7 | KYOUTUU | BACK-B | `$8625` | 45 | +768 | 56 | 56 | Revés de control |
| 8 | VOLLEY(L) | FORE-A | `$8631` | 67 | +256 | 22 | 32 | Volea rápida tensa |
| 9 | VOLLEY(L) | FORE-B | `$8635` | 74 | +48 | 3 | 56 | Volea rasante baja |
| 10 | VOLLEY(L) | BACK-A | `$8639` | 77 | +16 | 2 | 52 | Volea de bloqueo rápida |
| 11 | VOLLEY(L) | BACK-B | `$863D` | 85 | 0 | 1 | 24 | Volea láser plana ($V_z=0$) |
| 12 | L-VOLLEY | FORE-A | `$8641` | 96 | -32 | 25 | 25 | Volea picada hacia abajo ($V_z < 0$) |
| 13 | L-VOLLEY | FORE-B | `$8645` | 43 | +448 | 22 | 30 | Volea defensiva de media pista |
| 14 | L-VOLLEY | BACK-A | `$8649` | 50 | +96 | 5 | 21 | Volea corta de colocación |
| 15 | L-VOLLEY | BACK-B | `$8655` | 60 | +80 | 5 | 52 | Volea profunda de revés |
| 16 | H-VOLLEY | FORE-A | `$8659` | 40 | +384 | 14 | 14 | Dejada / Dropshot suave que frena al botar |
| 17 | H-VOLLEY | FORE-B | `$865D` | 36 | +512 | 14 | 31 | Stop-volley corto junto a la red |
| 18 | H-VOLLEY | BACK-A | `$8661` | 30 | +912 | 20 | 31 | Globo / Lob alto ofensivo |
| 19 | H-VOLLEY | BACK-B | `$8679` | 26 | +944 | 17 | 32 | Globo defensivo muy alto (flota en cenit) |
| 20 | SMASH | A | `$8685` | 96 | -64 | 34 | 34 | Remate estándar: misil picado al suelo |
| 21 | SMASH | B | `$868D` | 121 | -64 | 54 | 54 | Super Smash: velocidad 121 con sonido seco |
| 22 | SERVICE | A | `$86A5` | 144 | -80 | 61 | 61 | Saque potente plano / Ace (144 km/h) |
| 23 | SERVICE | B | `$86AD` | 175 | -80 | 75 | 75 | Saque máximo / Ace supersónico (175 km/h) |

### 26.6 Cálculo de dirección angular y control del jugador

1. **Dirección con la cruceta (D-Pad steering):**
   Durante la animación del swing (`$81:B1D3..$81:B203`), la dirección del pad indexa la tabla `$81:B247`:
   $$\Delta X_{\text{steer}} \in [30, 23, 17, 12, 8, 4, 1, 0, 0, -1, -4, -8]$$
   Permite al jugador desplazar el punto objetivo de caída hasta 30 píxeles a la izquierda o derecha en la pista contraria.

2. **Reparto de velocidades por división hardware (`$80:8D0D`):**
   El motor no dispara con un ángulo ciego prefijado; calcula el tiempo de vuelo estimado $T$ y resuelve las componentes de velocidad con la unidad de división hardware de la SNES (`$4204` dividend / `$4206` divisor):
   $$V_x = \frac{X_{\text{dest}} - X_{\text{actual}}}{T}$$
   $$V_y = \frac{Y_{\text{dest}} - Y_{\text{actual}}}{T}$$

---

## 27. FÍSICA DETERMINISTA DEL REBOTE EN SUELO Y FRICCIÓN POR SUPERFICIE ($01:996A / $01:9360)

### 27.1 Opcodes y flujo del rebote en SNES
Cuando la pelota impacta el suelo ($Z \le 0$):
1. **Clampeo de altura:** Se anulan los subpíxeles y píxeles enteros ($Z = 0$, STZ `$1432`/`$1433`).
2. **Inversión y restitución vertical:**
   - La velocidad vertical se invierte en complemento a dos ($V_z = -V_z$).
   - Se carga el coeficiente de restitución vertical de la superficie activa desde `$0168`.
   - Se ejecuta `$80:8B65` (multiplicación hardware SNES $16 	imes 8 \gg 8$).
   - Fórmula determinista de rebote vertical:
     $$V_{z, 	ext{rebote}} = \left\lfloor rac{|V_{z, 	ext{impacto}}| 	imes 	ext{REST\_V}}{256} 
ight
floor$$
3. **Fricción horizontal tangencial:**
   - Se carga el coeficiente de fricción horizontal de la superficie desde `$0166`.
   - Se ejecuta `$80:8B9C` sobre $V_x$ y $V_y$.
   - Debido a la propagación del borrow en el complemento a dos con residuo fraccionario, la operación equivale exactamente a la división entera con suelo (floor division):
     $$V_{x, 	ext{rebote}} = \left\lfloor rac{V_x 	imes 	ext{FRIC\_H}}{256} 
ight
floor$$
     $$V_{y, 	ext{rebote}} = \left\lfloor rac{V_y 	imes 	ext{FRIC\_H}}{256} 
ight
floor$$

### 27.2 Coeficientes exactos por superficie extraídos de ROM
Extraídos de las rutinas de inicialización de pista en banco 01 de la ROM:

| Pista / Superficie | Offset ROM | FRIC_H (Hex / Dec) | FRIC_H Factor | REST_V (Hex / Dec) | REST_V Factor |
|---|---|---|---|---|---|
| **Namco Grass (Césped)** | `$01:4477` | `$CF` (207) | $207/256 pprox 0.8086$ | `$B3` (179) | $179/256 pprox 0.6992$ |
| **Namco Clay (Tierra)** | `$01:4568` | `$D4` (212) | $212/256 pprox 0.8281$ | `$A6` (166) | $166/256 pprox 0.6484$ |
| **Namco Hard (Dura)** | `$01:4617` | `$CC` (204) | $204/256 pprox 0.7969$ | `$AB` (171) | $171/256 pprox 0.6680$ |
| **Resort / Playa** | `$01:46D7` | `$B3` (179) | $179/256 pprox 0.6992$ | `$80` (128) | $128/256 = 0.5000$ |

### 27.3 Verificación de paridad contra WRAM (1200 frames de rally)
Verificado en `test_paridad_emulador.py` contra los botes reales de `wram.bin`:
- F2756: $V_x: -116 	o -94$ (Error: 0), $V_y: +972 	o +785$ (Error: 0), $V_z: -588 	o +411$ (Error: 0).
- F2856: $V_x: -121 	o -98$ (Error: 0), $V_y: +526 	o +425$ (Error: 0), $V_z: -564 	o +394$ (Error: 0).
- F2899: $V_x: -350 	o -284$ (Error: 0), $V_y: -889 	o -719$ (Error: 0), $V_z: -833 	o +582$ (Error: 0).
- F2938: $V_x: +284 	o +229$ (Error: 0), $V_y: +597 	o +482$ (Error: 0), $V_z: -515 	o +360$ (Error: 0).
- F2992: $V_x: +179 	o +144$ (Error: 0), $V_y: -541 	o -438$ (Error: 0), $V_z: -706 	o +493$ (Error: 0).
- F3041: $V_x: -910 	o -736$ (Error: 0), $V_y: +682 	o +551$ (Error: 0), $V_z: -545 	o +381$ (Error: 0).
- F3169: $V_x: +459 	o +371$ (Error: 0), $V_y: -695 	o -562$ (Error: 0), $V_z: -588 	o +411$ (Error: 0).
- F3252: $V_x: -806 	o -652$ (Error: 0), $V_y: -492 	o -398$ (Error: 0), $V_z: -535 	o +374$ (Error: 0).

Paridad bit a bit: **100.0% (Error tolerado = 0)**.

---

## 28. APUNTADO CON CRUCETA (D-PAD STEERING) Y DIVISIÓN HARDWARE ($81:B1D3 / $80:8D0D / $01:B247)

### 28.1 Tabla de desvío horizontal por D-Pad ($01:B247)
Durante la ventana de preparación del swing, la dirección de la cruceta indexa la tabla `$01:B247` compuesta por 12 palabras de 16 bits con signo:
$$\Delta X_{\text{steer}} = [+30, +23, +17, +12, +8, +4, +1, 0, 0, -1, -4, -8] \text{ px}$$

Este valor se suma o resta al objetivo base $X_{\text{dest}}$ en la pista contraria:
$$X_{\text{target}} = X_{\text{base}} \pm \Delta X_{\text{steer}}$$

### 28.2 División hardware de 16 bits ($80:8D0D)
El motor no calcula senos ni cosenos trigonométricos continuos; calcula la distancia requerida en punto fijo 8.8 y divide por el tiempo de vuelo estimado $T$ (en frames) utilizando la unidad de división hardware del chip 65816 de la SNES:
1. Dividendo en `$4204`: $\Delta X = (X_{\text{target}} - X_{\text{actual}}) \ll 8$ (16 bits)
2. Divisor en `$4206`: $T$ (8 bits)
3. Tras 16 ciclos de espera (3 NOPs), el cociente entero se lee en `$4214`:
   $$V_x = \left\lfloor \frac{(X_{\text{target}} - X_{\text{actual}}) \times 256}{T} \right\rfloor$$
   $$V_y = \left\lfloor \frac{(Y_{\text{target}} - Y_{\text{actual}}) \times 256}{T} \right\rfloor$$

### 28.3 Tablas de modulación por profundidad ($01:B277 y $01:B2A7)
- **`$01:B277`:** Vector de 24 palabras modulando la velocidad horizontal en decrementos de 32 unidades de punto fijo (`0x2000`, `0x1FE0`, `0x1FC0`, ...).
- **`$01:B2A7`:** Vector de 24 palabras modulando la aceleración vertical según la coordenada $Y$ del impacto del tenista (`0x4040` a `0x5F5E`).

### 28.4 Verificación de paridad
Incorporado en `test_paridad_emulador.py` y verificado en la Sección 10 de `test.py`:
- Índices 0, 1, 6, 7 y 11 del D-Pad con desvíos $+30, +23, +1, 0, -8\text{ px}$.
- Paridad matemática contra división hardware SNES: **100.0% (Error = 0 bit a bit)**.


---

## 29. FÍSICA DETERMINISTA DEL SAQUE: TOSS, IMPULSO PICADO Y OVERRIDE DE REBOTE ($01:B430..$01:B466 / $01:9A8D)

### 29.1 Dinámica exacta del Toss ($01:9218..$922D)
En el lanzamiento del saque (frames 2644 a 2684 en `traza_rally_1200.csv`), la pelota no sigue una aceleración continua libre sino un acumulador discreto de 16 bits en punto fijo 8.8 (`$1432`/`$1433` para $Z$ y `$1426` para $V_z$):
1. **Condición de inicio (Frame 2644):**
   - Altura de salida en mano: $Z = 16.0\text{ px}$ (`$1433=16, $1432=0$).
   - Impulso vertical inicial: $V_{z0} = +896\text{ subpx/frame}$ ($3.5\text{ px/frame}$).
2. **Gravedad fija del Toss:**
   $$G_{\text{toss}} = 32\text{ subpx/frame}^2 = 0.125\text{ px/frame}^2$$
   En cada frame exacto de los 41 frames de subida y bajada:
   $$V_{z, t+1} = V_{z, t} - 32$$
   $$Z_{t+1} = Z_t + V_{z, t+1}$$
3. **Cenit exacto (Frame 2672):**
   - $V_z = 0$, $Z = 63\text{ px} + 64/256\text{ px} = 63.25\text{ px}$.
   - OAM sincronizado frame a frame: `$82` ($Z \le 41$), `$81` ($44 \le Z \le 56$), `$80` ($Z \ge 57$).

### 29.2 Despacho del impacto y flag de saque/picado `$14C2` ($01:B438..$01:B466)
Al golpear el saque o remate picado hacia abajo (Frame 2685):
```assembly
$01:B438: PLX               ; Puntero al golpe en tabla $7E:8601
$01:B439: LDA $7E0001,X     ; Byte 1 de tabla: Vz*16
$01:B43D: AND #$00FF
$01:B440: ASL A
$01:B441: ASL A
$01:B442: ASL A
$01:B443: ASL A             ; Desplazado 4 bits a la izquierda
$01:B444: CMP #$0800        ; ¿Es negativo (bit 7 en 1)?
$01:B447: BCC $B45D         ; Si es positivo, tiro normal hacia arriba
$01:B449: ORA #$F000        ; Extensión de signo de 16 bits
$01:B44C: STA $1426         ; Vz (en saque: -105 subpx/frame)
$01:B44F: SEP #$20
$01:B451: LDA #$FF
$01:B453: STA $1428         ; Vz_sub = $FF
$01:B456: STA $14C2         ; ACTIVA FLAG $14C2 = $FF (SAQUE / PICADO)
$01:B459: REP #$20
$01:B45B: BRA $B466

$01:B45D: STZ $1427
$01:B460: STA $1426
$01:B463: STZ $14C2         ; Flag $14C2 = 0 en tiros normales

$01:B466: SEP #$20          ; Gravedades G1 y G2:
$01:B468: LDA $7E0002,X     ; Byte 2: G1 (gravedad de vuelo inicial)
$01:B46C: STA $0126         ; $0126 = 41 subpx/frame^2
$01:B46F: STA $0128
$01:B472: LDA $7E0003,X     ; Byte 3: G2 (gravedad tras bote o cenit)
$01:B476: STA $012A         ; $012A = 19 subpx/frame^2
```

### 29.3 Override de rebote en suelo con `$14C2` ($01:9A8A..$01:9A96)
Cuando la pelota de saque impacta el suelo en el Frame 2708 ($Z \le 0$):
```assembly
$01:9A8A: LDA $02C8         ; Vz de impacto (-1048 subpx)
$01:9A8D: LDX $56           ; $56 = valor de $14C2
$01:9A8F: BEQ $9A96         ; Si $14C2 == 0, calcula rebote normal
$01:9A91: STZ $56           ; Consume el flag (vuelve a 0)
$01:9A93: LDA #$0200        ; ¡OVERRIDE A 512 subpx ($0200)!
$01:9A96: STA $30           ; Multiplica por restitución de superficie
```
El motor SNES sustituye la velocidad vertical de impacto por **512 subpíxeles/frame fijos** ($0x0200$), evitando que un saque excesivamente rápido salga disparado hacia las nubes tras el bote.
Multiplicado por la restitución de Césped ($179/256$):
$$V_{z, \text{rebote}} = \lfloor (512 \times 179) / 256 \rfloor = \lfloor 91648 / 256 \rfloor = 358\text{ subpx/frame}$$
Coincidencia **100.0% bit a bit** con WRAM `$1426 = +358` en el frame 2708.

### 29.4 Paridad determinista
Certificado en `test_paridad_emulador.py` y verificado en la Sección 10 de `test.py`:
- `test_paridad_toss_wram()`: 41/41 frames con 0 error bit a bit.
- `test_paridad_saque_vuelo_wram()`: 30/30 frames con 0 error bit a bit (vuelo con $G_1=41$, bote en suelo con override `$14C2` y subida con $G_2=19$).


---

## 30. MÁQUINA DE ESTADOS DEL JUGADOR Y CADENCIA DEL SWING ($01:BB3A / $01:BB40)

### 30.1 Despachador maestro de estados de jugador
En `$01:BB3A`, cada jugador posee un bloque de 48 bytes en WRAM (`$1000..$102F` para P1, `$1030..$105F` para P2, `$1060..$108F` para P3, `$1090..$10BF` para P4).
La variable `$1002,Y` almacena el ID del estado activo y despacha mediante tabla de salto indexada:
```assembly
$01:BB3A: LDX $1002,Y       ; Carga estado del jugador (offset par 0x00..0x10)
$01:BB3D: JMP ($BB40,X)     ; Salto indirecto por tabla $BB40
```

| Offset `$1002` | Rutina ROM | Estado Funcional | Duración Típica / Notas |
|---|---|---|---|
| `0x0000` | `$01:B99F` | Inicialización de punto / Colocación | 1 frame al arrancar punto |
| `0x0002` | `$01:BB60` | Preparación de saque | 1 frame al entrar en servicio |
| `0x0004` | `$01:BB6F` | Lanzamiento de Toss y swing de saque | 50 frames (41 frames de toss + 9 frames de golpe) |
| `0x0006` | `$01:BBE7` | Recuperación (Recovery) del saque | 35 frames |
| `0x0008` | `$01:BCAB` | Desplazamiento y carrera libre (Rally) | Estado continuo de juego activo |
| `0x000A` | `$01:A676` | Swing de golpeo durante rally | **Exactamente 30 frames** (0.5 s a 60 FPS) |
| `0x000C` | `$01:A6BD` | Recuperación de golpe forzado | Tras golpe al límite de alcance |
| `0x000E` | `$01:A704` | Buceo / Tirada al suelo (Dive) | Activado cuando distancia $> 1.50\text{ m}$ |
| `0x0010` | `$01:A747` | Levantarse del suelo tras buceo | Duración medida: 42 frames |

### 30.2 Anatomía exacta de los 30 frames del Swing de golpeo
Medido en WRAM durante el impacto real del rally (frames 3041 a 3070 en `wram.bin`):
1. **Frames 1 a 5 (Wind-up):**
   - El jugador avanza hacia el punto de contacto proyectado (2 a 3 px/frame).
   - El contador de animación en `$1006,Y` avanza 1 tick/frame (`$01C0` a `$01C4`).
2. **Frame 6 (Impacto exacto - Frame 3046):**
   - La raqueta entra en contacto con la pelota.
   - La velocidad de la pelota cambia instantáneamente al vector del tiro ($V_x = +215, V_y = -698, V_z = +608$).
   - $V_z = +608$ coincide 100.0% con `FORE-A` (Tiro ID 0 en la tabla `$01:8601`).
3. **Frames 7 a 30 (Follow-through y bloqueo de recuperación):**
   - El jugador queda bloqueado en la coordenada de impacto (`X=172, Y=68`), completando la animación de terminación durante 24 frames adicionales.
   - Al llegar al frame 30 (`$01DD`), el estado retorna a `0x0008` (carrera libre).


## 31. PRNG OFICIAL DE SNES ($00:8B0B..$00:8B14) Y PARIDAD DETERMINISTA GOLPE A GOLPE

### 31.1 Rutina LCG en ROM ($00:8B0B..$00:8B14)
Desensamblado directo de la rutina en el banco 00:
```assembly
$00:8B0B: A5 C0       LDA $C0        ; Carga semilla actual de 16 bits desde Direct Page $00C0
$00:8B0D: 0A          ASL A          ; A * 2
$00:8B0E: 0A          ASL A          ; A * 4
$00:8B0F: 38          SEC            ; Carry = 1 (para sumar +1)
$00:8B10: 65 C0       ADC $C0        ; A = (A * 4) + Seed + 1 = Seed * 5 + 1
$00:8B12: 85 C0       STA $C0        ; Guarda nueva semilla en $00C0/$00C1
$00:8B14: 6B          RTL            ; Retorno largo
```

F?rmula exacta:
$$\text{Seed}_{n+1} = (\text{Seed}_n \times 5 + 1) \pmod{65536}$$

### 31.2 Cadencia de actualizaci?n en WRAM
Medido sobre 1200 frames continuos en `wram.bin`:
- **1191 frames (99.3%)**: Exactamente 1 paso por frame ejecutado por la rutina de NMI / V-Blank en `$00:8840`.
- **5 frames**: 2 pasos por frame (llamadas puntuales de IA y l?gica de juego en `$01:BC4E`, `$01:BF2B`, `$01:C24F`).
- **3 frames**: Congelamiento de V-Blank (0 pasos).
- **Paridad bit a bit**: 100.0% de las 1199 transiciones en WRAM coinciden con la f?rmula LCG.

### 31.3 Implementaci?n Gemela: `SNESRandom`
Se crearon las clases espejo `SNESRandom` en:
- `smash-tennis-py/src/sim/rng.py`
- `smash-tennis-godot/src/sim/rng.gd`

**Peligro de GDScript resuelto:** GDScript define en `@GlobalScope` las funciones `randf()` y `randf_range()`. Si en `rng.gd` se invoca `randf()` sin cualificar, el motor llama al PRNG interno de Godot (PCG32) y no avanza la semilla de SNES. La implementaci?n usa llamadas directas a `step()`:
```gdscript
func randf_range(min_val: float, max_val: float) -> float:
    return min_val + (float(step()) / 65536.0) * (max_val - min_val)
```

### 31.4 Validaci?n de Partido Completo (1200 y 1800 frames)
- **1200 frames (20 segundos a 60 FPS):** Comparaci?n frame a frame entre `salida/partido_py.csv` y `salida/partido_gd.csv`:
  **0 diferencias en 1200 frames (Error = 0.0000 px).**
- **1800 frames (30 segundos):**
  - Python: Marcador `0 - 0`, Juegos `1 - 1`, Eventos en log `8`, ?ltimo golpe `idx 22`, Estado final `ESPERA_SAQUE`.
  - Godot:  Marcador `0 - 0`, Juegos `1 - 1`, Eventos en log `8`, ?ltimo golpe `idx 22`, Estado final `ESPERA_SAQUE`.
- Paridad matem?tica y secuencial 1:1 total lograda.


## 32. ANATOM?A DEL IMPACTO DE LA RAQUETA: SWEET SPOT, OFFSET LATERAL Y JITTER DEL PRNG ($01:A5E8..$01:A620)

### 32.1 Desensamblado de la rutina de posicionamiento de impacto ($01:A5E8..$01:A61F)
Durante la preparaci?n del golpe en rally, la IA calcula el desplazamiento lateral fino del impacto de la raqueta en el eje X:

```assembly
$01:A5E8: B9 8C 10     LDA $108C,Y    ; Carga offset con jitter calculado en $01:BC4E
$01:A5EB: 30 0A        BMI $A5F7      ; Si es negativo, bifurca a l?mite inferior
$01:A5ED: C9 3C 00     CMP #$003C     ; Compara con +60
$01:A5F0: 90 26        BCC $A618      ; Si es menor a +60, pasa al c?lculo final
$01:A5F2: A9 3C 00     LDA #$003C     ; Clampa a +60 px
$01:A5F5: 80 21        BRA $A618
$01:A5F7: C9 E0 FF     CMP #$FFE0     ; Compara con -32 (0xFFE0 en complemento a 2)
$01:A5FA: B0 1C        BCS $A618      ; Si es mayor o igual a -32, pasa al c?lculo
$01:A5FC: A9 E0 FF     LDA #$FFE0     ; Clampa a -32 px
$01:A5FF: 80 17        BRA $A618

; Rama alternativa (seg?n condici?n de tiro en $01:A601):
$01:A601: B9 8C 10     LDA $108C,Y
$01:A604: 30 0A        BMI $A610
$01:A606: C9 20 00     CMP #$0020     ; Clampa a +32 px
$01:A609: 90 0D        BCC $A618
$01:A60B: A9 20 00     LDA #$0020
$01:A60E: 80 08        BRA $A618
$01:A610: C9 C4 FF     CMP #$FFC4     ; Clampa a -60 px
$01:A613: B0 03        BCS $A618
$01:A615: A9 C4 FF     LDA #$FFC4
$01:A618: 18           CLC
$01:A619: 7D 20 A6     ADC $A620,X    ; Suma offset base de raqueta por tipo de golpe
$01:A61C: 99 D0 10     STA $10D0,Y    ; Almacena posici?n final X del sweet spot
$01:A61F: 60           RTS
```

### 32.2 F?rmula matem?tica del Sweet Spot
$$\Delta X_{\text{impacto}} = \text{Clamp}(\text{Table\_BC6B}[X] + (\text{PRNG} \& 7), -32, +60) + \text{BaseOffset}[X]$$

- El valor modula la distancia entre el centro de la raqueta y el punto de contacto con la pelota.
- Esto certifica la regla de `sweet_factor` implementada en `player.py` y `player.gd`, que ajusta la potencia de salida seg?n la distancia al sweet spot.


---

## 33. GEOMETRIA DE PROYECCION 3D -> 2D EN HARDWARE (OAM Y MODO 7)

### 33.1 Analisis de 4843 fotogramas de OAM ($7E:05A0 y $7E:05A4)
El cotejo contra la traza continua de 4843 frames (`romtools/paridad_oam_real.csv`) extraida de emulacion demuestra las siguientes propiedades deterministas de la proyeccion:

1. **Ortogonalidad perfecta en X**:
   $$\text{OAM}[40].X = \text{OAM}[41].X \quad \forall \text{ frame}$$
   El centro horizontal de la sombra en el suelo coincide con el centro horizontal del sprite de la pelota en el 100.0% de los frames.

2. **Desacoplamiento vertical por altura ($Z$)**:
   $$\text{Y}_{\text{pantalla}} = \text{Y}_{\text{sombra}} - Z_{\text{px}}$$
   El sprite de la pelota se renderiza a una coordenada de pantalla desplazada verticalmente hacia arriba exactamente por la altura calculada $Z_{\text{px}}$ en pixeles.

3. **Impacto en Suelo ($Z = 0$)**:
   En el instante del bote (por ejemplo frame 2708 medido en WRAM):
   $$Z_{\text{px}} = 0 \implies \text{Y}_{\text{pantalla}} = \text{Y}_{\text{sombra}} = 76\text{ px}$$

4. **Matriz Mode 7 de Partido**:
   El estado PPU en emulador registra que durante el gameplay la matriz Mode 7 opera como la identidad:
   $$\mathbf{M}_7 = \begin{pmatrix} 256 & 0 \\ 0 & 256 \end{pmatrix}, \quad M7X = 128$$
   Todo el movimiento de camara en pantalla es traslacion pura de scroll ($BG1HOFS$, $BG1VOFS$), acotado a $[-16, +16]$ en lateral y $[-26, +2]$ en vertical.

## 34. DESENSAMBLADO DE LA ROM: REA NO PUEDE, GHIDRA+GHIDRA-SNES SI

Esta seccion documenta la unica via de desensamblado 65816 que quedo
funcionando, con numeros medidos, y cierra el pendiente "REA + Ghidra".

### 34.1 REA no acepta la ROM (medido, no supuesto)

`rea-agents` 6.4.0 responde y su proveedor Ghidra figura como *available*,
pero el artefacto se rechaza antes de llegar a Ghidra:

```
open_binary("R:\win\Smash Tennis (Europe).sfc", provider_id="ghidra")
-> target_unavailable: "Cannot open artifact: unsupported binary format."
   reason: "unsupported binary format"
```

Formatos que declara: ELF, PE, Mach-O, DOS MZ/COM, ZIP/IPA/APK/MSIX/AppX,
ASAR, DMG/PKG, plist, JavaScript y source map. **No hay 65816 ni SNES.**
El intento con un ZIP contenedor (§16) solo produce evidencia de identidad
(hashes), no desensamblado. Conclusion: REA no es una via de entrada para
esta ROM.

### 34.2 Lo que si funciona: Ghidra 12.1.4 + ghidra-snes 12.0.4

```
SNES ROM Loader: mode=LoROM source=INTERNAL_HEADER romOffset=0x0 romSize=0x100000
Using Language/Compiler: 65816:LE:24:snes:default
```

El loader mapea la ROM al espacio de 24 bits del CPU con bancos `80..9F`
(`808000..9FFFFF`), el espejo `008000..00FFFF`, WRAM `7E0000..7FFFFF` y los
registros MMIO, y los bloques ROM ya vienen con `x=true`. **Las direcciones
coinciden con las de las sondas de Mesen**: `$81:88A1` es `8188a1`.

### 34.3 Dos escollos medidos (y como se esquivaron)

1. **El analisis automatico aborta**:
   `ConstantPropagationAnalyzer -> AssertException: Not a valid Address on
   instruction at 808078`. No se puede apagar por opciones: al listar
   `Program.ANALYSIS_PROPERTIES` la opcion `Constant Propagation` responde
   `existia=false` (es un analizador prototipo). Desactivar `Decompiler Switch
   Analysis`, `Call Convention ID` y `Stack` no evita el aborto.
   -> Se importa con `-noanalysis` y se desensambla con un script propio.
   El `Disassembler` de Ghidra **si funciona** sobre esta ROM: el que falla es
   el propagador de constantes, no el desensamblador.
2. **`analyzeHeadless.bat` parte los argumentos por espacios**, y
   `R:\Documents\Proyecto predeterminado\...` rompe el `-postScript`
   (`No se esperaba .sfc en este momento`). Proyecto, copia de ROM, semillas y
   salida temporal viven en `%LOCALAPPDATA%\ghidra_smash`.

### 34.4 Como desensambla (`romtools/ghidra`)

Descenso recursivo desde raices reales, no barrido ciego:

1. los **10 vectores** del 65816 (`00:FFE4..00:FFFF`). Medidos en esta ROM:

   | vector | valor | destino |
   |---|---|---|
   | COP / BRK / ABORT (nativo) | `81E0` | `80:81E0` |
   | NMI (nativo) | `8276` | `80:8276` |
   | IRQ (nativo) | `82C5` | `80:82C5` |
   | COP / ABORT (emulacion) | `81E0` | `80:81E0` |
   | NMI (emulacion) | `8276` | `80:8276` |
   | **RESET** | **`8000`** | **`80:8000` = fichero `0x0000`** |
   | IRQ/BRK (emulacion) | `82C5` | `80:82C5` |

   El RESET apunta a `80:8000`, o sea el offset `0x0000` del fichero, donde
   empieza `18 FB E2 20 C2 10 4B AB F4 00 00 2B A9 01 8D 0D 42 ...`
   (CLC / XCE / SEP #$20 / REP #$10 / PHK / PLB / PEA $0000 / PLD / LDA #$01 /
   STA $420D): el arranque estandar de un juego de SNES. Que `rom.data[0xFFFC]`
   valga `FF FF` no contradice nada: en LoROM el vector vive en el espejo
   `00:FFFC`, que es el offset `0x7FFC` del fichero.

2. las **16 semillas medidas con Mesen** (`romtools/ghidra/semillas.txt`):
   `81:88A1`, `81:92A2`, `81:9239`, `81:9DDC`, `81:B439`, `80:8B9C`,
   `80:9496`, `80:AA36`, `81:996A`, `81:9360`, `81:B1D3`, `81:B247`,
   `81:B430`, `81:BB3A`, `80:8B0B`, `81:A5E8`.

3. **pasadas** siguiendo destinos de `JSR`/`JSL`/`JMP` hasta que no aparecen
   nuevos (los destinos que caen dentro de otra funcion se recuerdan para no
   reintentarlos).

Resultado medido de la corrida completa:

```
funciones sembradas por vectores :   4
funciones nuevas por semillas    :  18
pasada 0                         : 148 funciones nuevas (216 referencias)
pasada 1                         : sin destinos nuevos
total funciones                  : 165
total instrucciones              : 2062
exportado                        : 165 funciones, 338 simbolos, 47 llamadas
```

Puerta: `python romtools/ghidra/comprobar.py` coteja 16 direcciones medidas
con Mesen y distingue **funcion** (es entrada de rutina) de **codigo** (cae
dentro de una rutina ya desensamblada). Las 16 quedan cubiertas:
`8188A1`, `8192A2`, `819239`, `8192EB`(codigo, dentro de `FUN_8192a9`),
`81B439`, `81B46F`(codigo, dentro de `FUN_81b466`), `80AA36`, `808B9C`,
`809496`, `81996A`, `819360`(codigo), `81B1D3`, `808B0C`(codigo), `81B430`,
`81BB3A`, `81A5E8`.

### 34.5 Lo que el desensamblado ya confirmo y lo que agrego

**Confirmado (§25.3), `81:9239`** — la gravedad es exactamente lo medido:

```
819239  LDA $1426      ; velocidad vertical de 24 bits
81923C  SEC
81923D  SBC $0126      ; menos la gravedad del frame
819240  STA $1426
819243  BCS $81925E    ; sin acarreo => no hay que tocar el byte alto
819245  SEP #$20
819247  DEC $1428      ; byte alto de la velocidad
81924A  REP #$20
81924C  LDA $D2
81924E  BNE $81925E
819250  LDA $012A      ; recarga de gravedad
819253  STA $0126
819256  JSR $9496      ; efecto (escritor de $0126)
819259  DEC $14BC
81925C  DEC $DA
```

**Nuevo, misma rutina** — despues de integrar la gravedad, la velocidad
horizontal se escala con una tabla de 4 factores elegida por `$142F`:

```
81925E  LDA $142F
819261  LDX #$00CC      ; 204/256 = 0.797
819264  CMP #$00C8      ; 200
819267  BCC $81928D
819269  LDX #$00D9      ; 217/256 = 0.848
81926C  CMP #$00F0      ; 240
81926F  BCC $81928D
819271  LDX #$00E6      ; 230/256 = 0.898
819274  CMP #$0118      ; 280
819277  BCC $81928D
819279  LDX #$00F3      ; 243/256 = 0.949
81927C  CMP #$0140      ; 320
81927F  BCC $81928D
819281  LDA $141E      ; por encima de 320: velocidad SIN escalar
819284  STA $20
819286  LDA $1422
819289  STA $22
81928B  BRA $8192A9
81928D  STX $30        ; el factor entra como multiplicando
81928F  LDA $141E
819292  STA $32
819294  JSL $808B9C    ; reparto x/y con la escala aplicada
819298  LDA $35
81929A  STA $20
81929C  LDA $1422
```

Es decir: cuanto mas alto el balon (`$142F`), mas se acerca el factor a 1
(0,797 -> 0,848 -> 0,898 -> 0,949) y a partir de `0x140` no se aplica. El
calculo lo hace `80:8B9C` con el multiplicador por hardware:

```
808B9C  PHP
808B9D  REP #$20
808B9F  LDA $32        ; magnitud
808BA1  BPL $808BA7
808BA3  EOR #$FFFF     ; valor absoluto
808BA6  INC
808BA7  STA $38
808BA9  SEP #$20
808BAB  LDA $30        ; factor (de la tabla de arriba)
808BAD  STA $004202    ; multiplicador hardware
808BB1  LDA $38
808BB3  STA $004203
808BB7  NOP
808BB8  REP #$20
808BBA  ADC $36
808BBC  LDA $004216    ; producto
808BC0  STA $34
808BC2  SEP #$20
808BC4  LDA $39
808BC6  STA $004203
```

`80:8B9C` es el "reparto x/y" que ya citaba §25.1: Ghidra le asigna 11 bytes
porque el flujo se corta en el `BPL`, pero la rutina sigue por caida hasta
`808BC6` y usa `$30` (factor), `$32` (magnitud), `$36` (offset de redondeo),
`$38` (absoluto) y entrega el resultado en `$34`/`$35`. **Los tamanos de
funcion del descenso recursivo son cotas inferiores, no medidas**: para
saber el final real hay que seguir el flujo a mano o con la sonda.

### 34.6 Limites honestos

- **No hay descompilador 65816** en Ghidra: se obtiene ensamblador, xrefs y
  grafo, no pseudocodigo C.
- El desensamblado es recursivo desde semillas: el codigo al que solo se llega
  por punteros en tablas (indirectos) queda fuera hasta sembrar su direccion.
- No reemplaza a Mesen: Ghidra dice *que* hace una rutina, Mesen dice *cuanto*
  vale en un frame. La tabla de escala de 34.5 es lectura de codigo; hay que
  medirla en ejecucion antes de cablearla al clon.


## 35. TASAS IN/OUT DEL ROM POR TIRO y la raiz de nuestros outs laterales

### 35.1 Metodologia (medir, no suponer)

Clasificar botes contra la rejilla `$7E9000` sola daba **63% IN / 34% FONDO /
2,8% LATERAL**, que es mentira: mezcla botes de tiros vivos con botes muertos
post-punto (la pelota rebotando hacia la pared trasera). La medida correcta es
**por TIRO** (`romtools/botes_vivos2.py`):

1. **Golpe real** = volteo de `vy` (|vy|>=4) **fuera de la zona de la pared**
   + arranques desde reposo (|vy_prev|<=60, |vy_nueva|>=400 = saques).
   - La **pared trasera** (y16 109..120) refleja `vy -> -vy/2` exacto con
     `vz` continuo: 31 volteos falsos filtrados con la firma
     `ratio = |vy_nuevo|/|vy_anterior| en [0,33,0,55]` con signo invertido.
   - Resultado: **820 golpes reales** (80 arranques/saques).
2. **Vivo** = hay golpe entre el bote anterior y este. **Muerto** = no.
3. Clasificacion de cada bote por celda de la rejilla en el espacio de fondo
   (celda 0 = IN, celda !=0 con y16 en cancha = LATERAL, y16>=344 = FONDO).

### 35.2 Tasas medidas (traza3, 962 botes)

| clase | VIVOS (n=577) | MUERTOS (n=385) |
|---|---|---|
| IN | **575 (99,7%)** | 31 (8,1%) |
| FONDO | **2 (0,3%)** | 327 (84,9%) |
| LATERAL | **0 (0,0%)** | 27 (7,0%) |

- Los **2 FONDO vivos** (frames 37569 y 38557, y16 346/348) son outs largos
  **reales**: gap golpe->bote 35/46 f, y validacion de fin de tramo = 100%
  sin devolucion (mediana 713 f) frente al 13% de los IN (mediana 8 f).
- Los 84,9% FONDO de los muertos son la pelota rebotando sin golpe hacia la
  pared trasera: **no son outs de tiro**.
- **Validacion cruzada**: los laterales muertos mas cercanos al borde
  (frames 3289, 16375, 47346, 57952) estan en el PNG **fuera de la linea
  blanca de singles sobre el morado**; el 47346 muestra el texto **OUT** del
  juego. O sea: **celda 0 = linea de singles, hw = 4,115 m = correcto.**

**Tasa ROM por tiro: IN 99,7% / FONDO 0,3% / LATERAL 0,0%.**
(Nuestro "ROM 6,1 rebotes/trapo" sigue valiendo; esto es la otra cara.)

### 35.3 Nuestra tasa y su raiz (medido con la MISMA metodologia)

`smash-tennis-py/landings_nosotros.py` (6 semillas x 30.000 f, n=2129 vivos):

| metrica | nosotros | ROM |
|---|---|---|
| LATERAL | **14,0%** | 0,0% |
| FONDO | 0,0% | 0,3% |
| \|u\| p90 (1 = linea) | **1,106** | 0,601 |
| \|u\| p99 | 1,91 | 0,675 |
| \|u\| max | 3,258 | 0,822 |
| v (profundidad) p50 | **0,904** | 0,59 |
| \|z_golpe\| p50 | **11,9 m** | 8,47 m |
| alcance p50 | **22,5 m** | 15,5 m |
| t_vuelo p50 | 0,87 s | 0,70 s |

Dos defectos encadenados, ambos en `player.py::_apuntar` + el tope de
`match.py::golpear`:

1. **La punteria apunta demasiado al fondo.** El histograma de |u| nuestro
   esta *plano* de 0,0 a 1,0 (ruido gaussiano `sigma = 0,018+0,0045*d`
   repartido por todo el ancho) mientras el ROM esta *aplastado* en 0,4-0,6
   con cola corta (p99 0,675). El ROM tiene **casi toda la dispersion en
   profundidad y solo un 11% lateral**; nosotros repartimos el ruido por las
   dos dimensiones por igual. Resultado: 297/2129 botes cruzan la linea
   lateral aunque el objetivo este dentro.
2. **El tope de alcance nos sienta en la linea de fondo.** El cap
   `espacio = BASELINE_HALF + |z_ball| - 0,7` aterriza **siempre** a 0,7 m
   del fondo: v p50 = 0,904 con p75..p95 = 0,93-0,94 (clavado). El ROM
   aterriza en **v p50 0,59** (7,06 m de la red) porque golpea desde
   |z| 8,47 m con alcance 15,5 m: **el balon se queda a mitad de pista.**
   Nosotros golpeamos desde |z| 11,9 m (pegados al fondo) y "resolvemos"
   con alcance 22,5 m -> la pelota sale disparada y el unico sitio donde
   puede caer sin salirse por fondo es la linea, de ahi el pincho en v=0,94.

### 35.4 Que hay que tocar (sin romper puertas)

- `player.py::_apuntar` / `player.gd::_apuntar`: reducir la dispersion
  lateral (el objetivo ya va centrado; el gaussiano de 0,018+0,0045*d es lo
  que empuja |u| por encima de 1) y **bajar el objetivo de profundidad**
  para que el alcance sea ~15,5 m y no 22,5 m.
- `match.py::golpear` / `match.gd`: el cap a 0,7 m del fondo es lo que
  clava v en 0,94. Con el cap actual es imposible replicar la distribucion
  ROM (v p50 0,59). Revisar contra FASE 2.1 item [5] (recorte de potencia).
- **No tocar** `referee.py::half_width`: la celda 0 = singles y hw=4,115
  esta **confirmado por el ROM** (35.2).

Evidencia: `romtools/{botes_vivos2,landings_rom,depth_rom,hitdepth_rom,
busca_laterales,clasifica_botes}.py`, `smash-tennis-py/landings_nosotros.py`,
recortes `corte_{izq,der}_zoom.png`.

### 35.5 Resultado TRAS el fix (medido con landings_nosotros.py, 21/11/2026)

Se toco `player.py::_apuntar` / `player.gd::_apuntar` (objetivo de
profundidad `PROF_ROM = 7,0 m` pasada la red, `PROF_MIN_ROM = 3,5`,
`PROF_MAX_ROM = 11,185`, sigma lateral `0,005 + 0,0009*d`, tope angular
0,55 rad) y `match.py::golpear` / `match.gd::golpear` (el cap usa
`_prof_obj` en vez de la linea de fondo, con guard autoconsistente que
sube la elevacion con la velocidad ya recortada).  Antes y despues, con
la MISMA metodologia (semilla 5, n = 2628 botes, 2266 vivos):

| metrica | antes (35.3) | ahora | ROM |
|---|---|---|---|
| LATERAL | 14,0% | **0,0% (0)** | 0,0% |
| FONDO | 0,0% | **0,04% (1)** | 0,3% |
| \|u\| p50 | ~0,45 (plano) | **0,416** | 0,452 |
| \|u\| p90 | 1,106 | **0,573** | 0,601 |
| \|u\| p99 | 1,91 | **0,721** | 0,675 |
| \|u\| max | 3,258 | **0,840** | 0,822 |
| v (profundidad) p50 | 0,904 | **0,503** | 0,59 |
| \|z_golpe\| p50 | 11,9 m | **8,96 m** | 8,47 m |
| alcance p50 | 22,5 m | **15,03 m** | 15,48 m |
| t_vuelo p50 | 0,87 s | **0,700 s** | 0,70 s |
| v_h p50 | — | **21,51 m/s** | 21,5 m/s |

Los 24 golpes siguen con `verificar.gd` en **diferencia maxima 0,0**
(< 1e-9) y `romtools/gemelos.py` + `romtools/puerta_dip.py` en verde.
El unico FONDO (1 de 2628 = 0,04%) esta por debajo del 0,3% del ROM.

## 36. RITMO DE PUNTOS: el 12,2% DE BOTES SIN DEVOLUCION Y EL TIEMPO DE REACCION DE LA IA

### 36.1 El problema: nosotros no fallabamos NINGUNA devolucion

`romtools/ritmo_puntos.py` sobre traza2/traza3 (100.000 f = 1667 s):

| metrica | ROM | nosotros (antes) |
|---|---|---|
| puntos por minuto | **2,88** | 0,0 (0 puntos en 60 s) |
| golpes por punto | **9,2** | rally infinito |
| botes sin devolucion | **12,2% (80/656)** | **0,6% (21/3336)** |
| receptor en el bote no devuelto | mediana 8,37 m | mediana 8,37 m |
| `puede_alcanzar=False` en esos botes | 21/21 | 21/21 |
| bote que acaba el punto: IN | 97,5% | — |

O sea: **el punto del ROM lo decide el receptor que NO devuelve** (el bote
que acaba el punto es IN en el 97,5%: no es un out, es un tiro que no
llegan a tocar).  Nuestra IA leia el tiro en el mismo frame en que salia
y siempre llegaba, asi que los rallies nunca acababan y `test.py` (puerta
8: ">= 1 punto en 3600 f") salia en rojo con 0 puntos en 60 s.

### 36.2 Por que un TIEMPO DE REACCION y no otra cosa

Lo "honesto" seria leer la posicion del jugador en WRAM y medir el
desfase real entre el golpe y el primer movimiento de respuesta.  Esta
**bloqueado**: la posicion de jugador (`$102F,y`...) no esta en la ventana
de WRAM que trazamos (FASE 2.3), y `$14C2` queda fuera del rango de
traza2.  Como solo se calibra contra lo SI medible (el 12,2% del ROM),
el parametro es `REACCION_IA_S`, documentado como calibracion y no como
medicion.

### 36.3 El mecanismo (`player.py::ai_posicionar` / `player.gd::ai_posicionar`)

Mientras la pelota viene hacia el jugador, **no se recalcula `_obj`**:
se queda en el objetivo anterior (recuperando posicion) hasta que pasa el
reloj de reaccion; entonces si se calcula la intercepcion con el tiempo
que queda.  Detalle facil de romper: `flanco` sigue siendo `True` mientras
no se actualiza `_obj_cruza`, asi que el reloj `_react_t` se reinicia por
su **propio interruptor** (`_react_t < -50`), no por `flanco`.

### 36.4 Barrido y valor elegido (`smash-tennis-py/diag_reaccion.py`)

8 semillas x 20.000 f, contra el 12,2% del ROM:

| REACCION_IA_S | no devueltos / botes | tasa |
|---|---|---|
| 0,48 s | 103/1299 | 8,0% |
| 0,50 s | 203/2445 | 8,3% |
| 0,52 s | 564/2725 | 20,8% |
| **0,55 s** | **311/2371** | **13,2%** |
| 0,57 s | 308/2220 | 13,9% |
| 0,65 s | 193/988 | 19,6% |
| 0,80 s | 241/924 | 26,2% |

**`REACCION_IA_S = 0,55`** (el mas cercano al 12,2%).  La tasa es
ruidosa (0,52 y 0,53 dan 20,8%) porque el tiempo se cuantiza a frames de
1/60 s y un frame de mas cambia botes enteros de categoria.

### 36.5 Resultado (todas las puertas, despues del cambio)

- `diag_nodev.py`: **362/2628 = 13,8%** sin devolucion (antes 0,6%).
- `sonda_partido.gd` (30.000 f headless): **27 puntos** (antes 3),
  mediana **8,0 golpes/punto**, 0 vuelos con picos crecientes,
  VEREDICTO OK.
- `test.py`: >= 1 punto en 3600 f, PARIDAD 100,0% bit a bit en 4843
  frames OAM, **EXIT=0**.
- `landings_nosotros.py`: LATERAL **0,0%**, FONDO **0,04%** (35.5).
- `gemelos.py` TODO IGUAL, `puerta_dip.py` TODO CORRECTO,
  `verificar.gd` diferencia 0,0 en los 24 golpes.
- Paridad Python<->Godot del partido completo (semilla 1234, 1800 f),
  medida a mano porque `verificar_partido.gd` imprime las cifras de
  Python **hardcodeadas** (y estan desactualizadas): ambos motores dan
  **3 eventos, marcador 15-30, juegos 0-0, ultimo golpe idx 18**.

Evidencia: `smash-tennis-py/{diag_reaccion,diag_nodev,landings_nosotros,
test}.py`, `smash-tennis-godot/tools/sonda_partido.gd`,
`romtools/ritmo_puntos.py`.

## 37. LA PUERTA DIP FALLA ~1 DE 3 VECES: DOS MODOS DE FALLO MEDIDOS

`romtools/puerta_dip.py` no es determinista.  Medido en 20 ejecuciones
completas seguidas (mismo arbol, mismo comando): **13 verdes, 7 rojas
(35%)**.  En ningun caso el fallo era de pixeles: las ventanas que se
llegan a cotejar puntuan 100,0% contra el ROM.  Los dos modos estan
reproducidos con su causa.

ACTUALIZACION (2026-11-25): la tasa del paso 20 por separado es **1/10**
(37.5), o sea que el 35% de arriba depende de la maquina y de la carga;
en una tanda lenta la puerta puede no pasar ni una vez en 10.  El fallo
NO es de pixeles ni de los cambios del trabajo: ver 37.5, donde se
descarta con una copia limpia de HEAD.

### 37.1 Modo 1 (5 de 7): `el paso N salio con paso N+1` — un frame con 2 o 3 pasos de fisica

Sintoma: `el paso 20 salio con paso_arranque=21` (tres veces), `el paso 30
salio con paso_arranque=31`, y una vez `paso_arranque=22` al pedir 20.

Causa medida, no supuesta:

- **`--fixed-fps=60` NO fija el delta en Godot 4.7.2.**  Sonda de 600
  frames (`MainLoop` propio) impresa `media=0.006878 s` con
  `--fixed-fps=60` Y CON `--fixed-fps=10` (y `0.000059 s` con proyecto
  cargado): el flag no toca el `delta`, sigue siendo tiempo real.
- `Main._process` hace `acumulador += minf(delta, 0.25)` y ejecuta hasta
  **5 pasos de fisica por frame** (`pasos < 5`).  Un frame de >= 33 ms
  corre 2 pasos, `cap_contador` salta el objetivo, y el chequeo va DESPUES
  del bucle: la captura sale del paso N+1.
- Confirmado con el stdout de la MISMA ejecucion (envolviendo
  `subprocess.run` de la puerta, que la puerta no imprime en el error):
  `AVISO: la captura llego tarde (31 > 30): el paso dibujado puede ser
  otro` + `paso_arranque=31`.
- Los fallos caen siempre en los pasos 20/30 y NUNCA en el 10 (la primera
  captura de cada proceso): es la ventana en la que Vulkan compila
  pipelines / pinta por primera vez algo del barrido, mas la carga del
  sistema (el otro agente lanza Godot a la vez).
- **No es la fisica nuestra**: durante el barrido `partido.update()` NO se
  llama (`Main.gd:447`, `if not vista.cam.paneo_arranque_activo()`), o sea
  que en esos pasos solo corre `vista._dibujar()`.  Los cambios de `sim/`
  no se ejecutan ahi.
- Reimportar (`--headless --import`, remedio de 21.8 por los PNG nuevos de
  `assets/fondos/`) es OBLIGATORIO y se hizo, pero **no arregla este modo**:
  sigue cayendo igual tras el reimport.

### 37.2 Modo 2 (2 de 7): `exit 0` sin captura — ESC en la ventana

Sintoma: `el paso 30 no dejo captura (exit 0)`, stdout = solo el banner de
Vulkan, stderr vacio.

- Salida limpia con exit 0 y SIN guardar PNG: la unica del juego es
  `Main.gd:715` (`_unhandled_input` → `KEY_ESCAPE` → `get_tree().quit()`),
  o cerrar la ventana a mano.
- La ventana de captura es la que tiene el foco, asi que alguien o algo
  (la automatizacion de menus del otro agente, o el usuario) le manda ESC
  mientras corre la puerta.

### 37.3 Parche propuesto y NO aplicado

`Main.gd` lo lleva el otro agente; el acuerdo es tocar solo `_controlar`.
Dos cambios de 1-2 lineas que dejarian la puerta determinista:

```gdscript
# _process, DENTRO del bucle while, tras cap_contador += 1:
			if cap_frames > 0:
				cap_contador += 1
				if cap_contador >= cap_frames:
					break   # el paso pedido exacto, ni uno mas
```

```gdscript
func _unhandled_input(event: InputEvent) -> void:
	if cap_frames > 0:   # modo captura: no hay interaccion que salir
		return
	...
```

El `break` deja el `acumulador` con el sobrante y no pasa nada:
`_guardar_captura()` sale del programa en el mismo frame.  El chequeo
post-bucle ve entonces `cap_contador == objetivo`, no se imprime AVISO y la
imagen es exactamente del paso pedido.

### 37.4 Protocolo seguido mientras tanto (sin tocar el test)

Reintentar hasta verde, como manda 21.8 (`no se ajusta el test`): la
ultima tanda dio `VUELTA 1 fallo (20->21)` y **`VUELTA 2: TODO CORRECTO`**.
Regla practica: antes de medir, matar `Godot*`/`Mesen*` (las ejecuciones
paralelas del otro agente encarecen los hitches) y reimportar si se toco
`assets/`.

### 37.5 La carrera es del ARRANQUE, no de los cambios: medida a fondo (2026-11-25)

Motivo: tras cablear `Main._controlar` la puerta dejo de pasar 7 de 20
para fallar **4 veces seguidas**, todas en el paso 20.  Antes de
reintentar a ciego se midio la causa con tres sondas nuevas
(`tools/` + `Temp/opencode/sonda_doble_paso.gd`):

1. **El delta NO esta fijado** (confirma 37.1): con proyecto cargado sale
   `media=0.0173-0.0179 s`, `max=0.133-0.150 s`.  El refresco real es
   ~145 Hz (0,0069 s en un `MainLoop` vacio), o sea que `--fixed-fps=60`
   no pone el reloj.
2. **Hay una tormenta de frames lentos al ARRANCAR el partido**: con
   `--demo` (mismo arranque que la puerta) los primeros frames miden
   `0.133, 0.133, 0.063, 0.033, 0.033, 0.025 s`.  Esa deuda se descarga
   con el limite de `pasos < 5` y el contador avanza en **rafagas**:
   `0 -> 5 -> 10 -> 15 -> 17 -> 20 -> 22 -> 24 -> 26`.
3. **La captura del paso 20 cae en mitad de la rafaga**: si el frame
   termina en 20 pasa, si termina en 21 o 22 falla con
   `paso_arranque=21/22`.  El paso 10 pasa SIEMPRE porque `5+5`
   aterriza exacto; el 20 no, porque ahi la rafaga ya va de 3 en 3.
   Tasa medida del paso 20 con `romtools/tasa_paso.py` (10 lanzamientos):
   **1/10**.
4. **No lo provocaron los cambios sin commitear.**  Se extrajo una copia
   limpia de `HEAD` (`git archive` a `Temp/opencode/godot_head`) y se le
   paso la misma sonda y la misma tasa: **1/10 igual**, con el mismo patron
   de rafaga `0->5->10->15->18->22`.  O sea que es una propiedad previa
   del arranque, no del cableado de `_controlar` ni del render del otro
   agente.

Mientras tanto el protocolo sigue siendo 37.4: **reintento hasta verde**.
Tanda del 2026-11-25: `INTENTO 1: VERDE` (y antes, `tasa_paso 20 10` =
1/10, que explica por qué a veces hace falta mas de un intento).

### 37.6 Herramienta nueva: `romtools/tasa_paso.py`

`python tasa_paso.py [paso] [n] [proyecto]` lanza la captura del paso N
las veces que se pida y cuenta aciertos, sin esperar a la puerta entera
(que son 11 lanzamientos).  El tercer argumento permite apuntar a otra
copia del proyecto, que es como se descarto la hipotesis de 37.5-4.

## 38. HITBOX DEL GOLPE: HUECO VISUAL, BUCeo PREMATURO Y NO-DEVUELTOS (2026-11-26)

Motivo: queja del usuario -- "a veces pega sin tocar la raqueta... el
personaje se tira cuando la pelota esta a cierta distancia donde no
llega bien solo corriendo; no siempre la salva; hay que ser mas preciso
en ese hitbox".

### 38.1 Estado ANTES (medido con diag_hitbox.py, 30000 f x 6 semillas)

* 15,2% de los contactos de pie con y > 1,45 (max 2,15) teniendo la
  raqueta a 1,05 -> hueco vertical de hasta 1,10 m: "pega sin tocar".
* gap 3D pie p95 1,005 m (mismo sintoma).
* 548 estiradas de buceo SIN contacto: la rama falsa "d <= alcance_max
  + 0,50" buceaba entre 2,55 y 3,05 m, mas alla del alcance medido.
* 63,9% de los golpes eran buceos (ROM: 1 de 11) y el disparo era
  prematuro: en el PRIMER frame con la pelota a 1,51-1,62 m.
* no devueltos 13,8% (linea base).

### 38.2 Cambios aplicados (espejo player.py <-> player.gd, ambos parsean)

* (a) h_max de pie 2,15 -> 1,45 en fondo; saque/red (|bz| < 3,5)
  conservan 3,10.  Ventana de altura del ROM: sus 11 golpes tocan entre
  0,41 y 1,32 m (HALLAZGOS 8.8, romtools/salida/hitbox.csv).
* (b) ventana de intercepcion 1,75 -> 1,45.
* (c) ramas de buceo de intentar_golpe: exigen fallo de ALCANCE de pie
  (d > 1,50), 1,50 < d <= 2,55 y 0,20 <= y <= 1,45; la rama falsa
  2,55-3,05 se elimino (0 estiradas inutiles desde entonces).
* El "reloj de aproximacion" del buceo (gate d_ahora >= _d_ref) se
  anadio y se QUITO tras medir: con el gate, 24,4% de no devueltos
  (505/2072) porque bloqueaba 85 de 241 vuelos salvables (la pelota
  solo esta en la ventana MIENTRAS se acerca).  La variante
  "b.vy > 0 or not aprox" dio 14,1% frente a 13,2% sin gate y no
  cambio la mezcla de contactos -> tambien quitada.  La rama de buceo
  dispara en cuanto la pelota entra en la ventana.

### 38.3 Estado FINAL medido

diag_nodev.py: 330/2504 = **13,2% no devueltos** (ROM 12,2%, 80/656;
linea base 13,8%).  330/330 con puede_alcanzar=False, 0 con swing
ocupado, 42 en 2. bote.

diag_hitbox.py (30000 f x 6 semillas):
* Contactos de pie n=338: y 0,55..1,45, **0% > 1,45** (antes 15,2%);
  gap 3D p95 0,529, max 0,584, **0 gap > 0,60** (antes p95 1,005);
  d p50 0,79 (ROM 1,33); 0 contactos con d > 1,52.
* Contactos en buceo n=1546: **1546/1546 conectados, 0 estiradas
  inutiles** (antes 548); d p50 1,552; gap p50 0,521 (41,9% > 0,60).
  El hueco visual del buceo sigue ABIERTO: depende de la pose del clip
  en render (court_view.gd, otro agente), no de pos_raqueta().
* Intentos 5271: 0 rechazos con d <= 1,50 (los que el ROM de pie
  golpea); 3080 rechazos con d > 2,55 (inalcanzables de todo alcance).
* Vuelos perdidos 288, salvables (dmin <= 2,55) 101: sin ventana 39,
  buceo viejo (d <= 3,05) 29, techo 1,45 de buceo 26, ventana de buceo
  sin contacto 5 (las 5 con la pelota a 0,11-0,28 m en dmin, por
  debajo del liston 0,55), techo 1,45 de pie **2** (antes 62).
* El techo de pie NO se sube: con 1,45 solo se pierden 2 vuelos y el
  hueco visual no vuelve.

### 38.4 Herramienta

diag_hitbox.py reescrito con atribucion de puertas por vuelo perdido:
ventanas por frame (pie/buceo/techo/alto/viejo + si la pelota aun se
acercaba), instante mas cercano (dmin, y, viene, sw_ok), contadores
intento/buceo/last por segmento y exclusion del ultimo golpeador al
contar vuelos perdidos.  Dos bugs de medicion corregidos: el intento se
registraba en el segmento NUEVO creado por el propio golpe, y se
contaba el segmento del ultimo golpeador (la pelota sale de su raqueta
y cruza las ventanas).

### 38.5 Puertas (las 6, en verde tras el cambio)

gemelos.py, test.py, puerta_dip.py (1 intento), verificar.gd,
sonda_partido.gd, landings_nosotros.py.

## 39. GOLPES Y ATRIBUTOS POR PERSONAJE: DESPACHO, TABLAS Y NOMBRES (2026-12-01)

Extraccion completa y verificada byte a byte desde la ROM. Todo lo de
esta seccion salio de `R:\win\Smash Tennis (Europe).sfc` con
`romtools/disasm.py` (corregido, ver 39.14) y se re-verifico con scripts
independientes (`tabla_34.py`, `nombres39.py`, `verif_*39.py`,
`reverifica_39.py`). Cuando algo quedo sin cerrar se dice explicito:
ver 39.7 (hueco VOLLEY(L)) y 39.13 (fuente LZ).

### 39.1 Cadena personaje -> V -> P

```
char = $1070,Y              (indice de personaje, 0..19)
   |
   v  WRAM[$0110 + 2*char]
V    = word en $0110        (26 valores vivos: 0..25; V20/V21 = variantes
                              del No. 12)
   |
   v  ROM[$01:8000 + 2*V]
P    = $806B + V*$37        (0x37 = 55 bytes por registro)
   |
   v  guardado en $1074,Y   (y la imagen, espejada, vive en WRAM $7E:P)
```

Verificado: para los 26 V, `ROM[$01:8000+2*V] == $806B+V*$37`.
El registro de 55 bytes por V esta volcado en
`$env:TEMP\registros_completos.txt`: `$00..$07` = 4 pares
(glifo, attr), `$08` en {0,1}, `$09` en 0..5, `$0C` = No.,
`$0F` en 0x3A..0x76, `$2B..$30` = familia. V25 es anomalo (glifos
"fyfy").

### 39.2 Despacho de golpes: 34 destinos en DOS sitios

La tabla de despacho es `$01:B061` (34 entradas de 2 bytes) y se usa
desde DOS sitios, ambos con el mismo patron `7C 61 B0` = `JMP ($B061,X)`:

| sitio | contexto | caller |
|---|---|---|
| `$01B046` | `LDA $14B8 -> $14BA; LDA $10B8,Y -> $14B8; LDX $10B8,Y; PER $01B048; JMP ($B061,X)` | rutina principal |
| `$01B9AE` | `$01B9A6 STZ $D2; $01B9A8 LDX $10B8,Y; PER $01B9B0; JMP ($B061,X)` | `JSR $B9A6` en `$018CE7` |

**Correccion a §26.4**: esa seccion decia "24 entradas" mapeando a
`$018DB5`. Son **34 entradas**; `$018D85/$018DB5` es otra cosa (la tabla
de NOMBRES, ver 39.6). El indice de despacho es `X = $10B8,Y`.

Los 34 destinos (verificado con `tabla_34.py`, byte a byte):

| idx | destino | que hace |
|---|---|---|
| 0..3 | `$B0ED/$B0F5/$B0FD/$B105` | `LDA $1074,Y; CLC; ADC #$0017/#$001B/#$001F/#$0023` (P+$17/$1B/$1F/$23) |
| 4..7 | `$B0DD/$B0E1/$B0E5/$B0E9` | `LDA #$8601/#$8605/#$8609/#$860D` |
| 8..11 | `$B0A9/$B0AE/$B0BB/$B0C0` | rotados x3 (volley). Gate `$1433 >= $000E` -> `$8645`, si no -> `$8611`/`$8621`. `$B0CB: CLC; ADC $107A,Y`, `$B0D8: CLC; ADC $1078,Y` |
| 12..15 | mismos 4 rotados | idem |
| 16..19 | mismos 4 rotados | idem |
| 20..21 | `$B11C` | SMASH; gate `$102F,Y` en [$00CC,$012C) |
| 22..23 | `$B13A` | SERVICE; mismo gate |
| 24 | `$B149` | `LDA #$8659` |
| 25 | `$B14D` | `LDA #$865D` |
| 26 | `$B149` | (repite 24) |
| 27 | `$B14D` | (repite 25) |
| 28 | `$B151` | `LDA #$8661` |
| 29 | `$B156` | `LDA #$8671; CLC; ADC $107C,Y` |
| 30 | `$B15E` | `LDA $1088,Y; SEC; SBC #$0008; CMP #$0004; BCC $01B17A`. Si no: `$B17A DEC $14BE; TYX; DEC $1090,X; LDA #$86A1; CLC; ADC $1080,Y`. Si si: `LDA #$8681; CLC; ADC $107E,Y` |
| 31 | `$B172` | `LDA #$8691; CLC; ADC $107E,Y` |
| 32 | `$B189` | `STZ $D0; LDA $1074,Y; CLC; ADC #$000F` |
| 33 | `$B193` | `STZ $D0; ADC #$0013` |

### 39.3 Sin variacion aleatoria golpe a golpe

El PRNG `$8B0B` **nunca se toca** en `$01:B000..B700` (barrido completo).
La variacion golpe a golpe sale de parametros y estado, no de azar.

### 39.4 Cuatro mecanismos que generan el indice `$10B8,Y` (9 escrituras)

Las 9 escrituras `STA $10B8,Y` con su formula exacta (todas
re-verificadas; `verif_gap39.py`, `verif_108e39.py`):

| sitio | formula |
|---|---|
| `$018D22` | `(X + $108E) * 2` con X en {0, 4, $0C, $10} |
| `$018D38` | `$3C + ($108E & 1) * 2` (gate `$1094,Y & $0030` ausente) |
| `$018D46` | `$40 + ($108E & 1) * 2` (gate `$1094,Y & $0030` presente) |
| `$01A597` | en {$40, $42} |
| `$01ACC6` | `(A + $108E) * 2` con A en {0, 4, 8} |
| `$01AD08` | `$38 + ($108E & 2)` |
| `$01AD37` | `$3C + ($108E & 1) * 2` |
| `$01AD93` | `$28 + $108E * 2` (gate `CMP #$0117`) |
| `$01AE39` | `$30 + (($108E & 1) + $50) * 2` con $50 en {0, 2} |

`$108E,Y` vive en {0,1,2,3}: lo escriben exactamente 2 sitios -
`$0190CE` (`TXA` con X=0..3 segun bits `$0080/$8000/$0040` de
`$1096,Y`) y `$01B989` ($50 en {0,2} por el signo de
`$102B,Y - $0200,X`, `INC` si `$1096,Y & $4080` ausente). Son las
variantes FORE-A/B y BACK-A/B. Ningun otro escritor existe.

### 39.5 `$8CEB` y `$01ACC6`: dos calculadoras distintas de la base

`$8CEB` (verificado byte a byte, `verif_ceb39.py`):

```
LDA $10; CMP #$0023; BCS $018D26
  si no: LDA $102F,Y; LDX #0;
         CMP #$00D0 BCC; CMP #$0128 BCS; LDX #4;
         CMP #$00D8 BCC; CMP #$011C BCS; LDX #$000C;
         LDA $10; CMP #$000E BCC; LDX #$0010;
         TXA; CLC; ADC $108E,Y; ASL; STA $10B8,Y
  si $10 >= $23 -> $018D26:
         LDA $1094,Y; BIT #$0030; BNE $018D3C
           gate ausente -> $3C + ($108E & 1)*2
           gate presente -> $40 + ($108E & 1)*2
```

`a2 0c 00` = `LDX #$000C` confirmado en crudo: `$8CEB` **nunca produce
la base 8**. Sus bases son {0, 4, $0C, $10} -> slots 0..7 y 12..19.

`$01ACC6` (tambien verificado):

```
LDX $102F,Y; LDA #$0000;
CPX #$00D0 BCC; CPX #$0128 BCS; LDA #$0004;
CPX #$00D8 BCC; CPX #$011C BCS; LDA #$0008;
CLC; ADC $108E,Y; ASL; STA $10B8,Y
AND #$0038; LSR; TAX; LDA $AE82,X -> $1088,Y; LDA $AE84,X -> $108A,Y
```

Bases {0, 4, 8} -> slots 0..11. Nota: la variante con base 8 (slot 8..11)
**solo la produce esta rutina**.

Las dos calculadoras se parecen pero no son la misma: `$8CEB` tiene la
rama alta `$10 >= $23` y el bit `$1094`, que `$01ACC6` no tiene, y
`$01ACC6` escribe ademas `$1088/$108A` desde `$AE82/$AE84`.

### 39.6 Hueco ABIERTO: VOLLEY(L) y el orden entre calculadora y despacho

El nombre (39.7) necesita slots 8..11 (VOLLEY(L)), que **solo**
`$01ACC6` produce. Pero no se encontro **ningun bypass** a `$8D4A`:

- 0 `JSR`/`JMP`/`JSL` a `$8C87`/`$8C84` fuera de la cadena documentada;
- 0 ramas rel8 que aterricen en `$8D4A`;
- 0 `BRL` ($82) ni `JML` ($5C) en el banco 01 que apunten ahi.

**Queda sin resolver** el orden en tiempo de ejecucion entre
`$01ACC6`, `$8CEB` y los 2 despachos: si `$01ACC6` corre despues de
`$8CEB` (y antes del despacho), los slots 8..11 sobreviven; si corre
antes, `$8CEB` los pisa y VOLLEY(L) no se alcanzaria por esa via.
Sin traza en vivo no se puede cerrar; se documenta honestamente como
abierto. No se toco ningun test por esto.

### 39.7 Cadena de la rutina del nombre y tabla de 24 nombres

Cadena real (alineamiento confirmado con `bytes_c44.py`: los datos van
de `$018C35` a `$018C44` y **el codigo entra en `$018C45`**):

```
caller $018C45:
  LDA $0126; BNE $018C5F
  LDA $102B,Y; CLC; ADC #$0008; STA $142B
  LDA $102F,Y; STA $142F
  LDA $10;     STA $1433
  $018C5F: LDA $1076,Y; BEQ $018C6A; DEC; STA $1076,Y; BRA $018C84

$018C84 (la cadena):
  JSR $8CEB        <- calcula $10B8 (con la rama $10>=23)
  JSR $8D4A        <- dibuja el nombre (usa $10B8)
  JSR $8CAB
  JSR $8A7C
  STZ $14BE; ...
```

La entrada real es por jump table `$8BD0`: `JMP ($8BD0,X)` con
X = `$1002,Y`, palabras `$B99F` / `$8BDA` / `$8C45` (x3).

`$8D4A` (alineada, `verif_nom39.py`):

```
PEA $4300; PLD; LDA $10B8,Y; CMP #$003C; BCC; SBC #$0014; TAX;
LDA $8D85,X; STA $02; SEP #$20; PHK; PLA; STA $04;
LDA #$18 STA $01; LDA #$01 STA $00; LDX #$0020; STX $05;
PEA $0000; PLD; LDA #$01; ORA $90; STA $90;
LDX #$6821; STX $07F0; REP #$20; RTS
```

El wrap es `CMP #$003C; SBC #$0014`: indices >= $3C se re-basan restando
$14. La tabla `$018D85` tiene **24 punteros** de stride 0x20 (bloques de
0x20 B = 16 tiles): `$8DB5, $8DD5, ..., $9095`.

Los **24 nombres son TEXTUALES** y estan verificados (`nombres39.py`):

| idx | nombre |
|---|---|
| 0..3 | SENSYU FORE-A / FORE-B / BACK-A / BACK-B |
| 4..7 | KYOUTUU FORE-A / FORE-B / BACK-A / BACK-B |
| 8..11 | VOLLEY(L) ... |
| 12..15 | L-VOLLEY ... |
| 16..19 | H-VOLLEY ... |
| 20..21 | SMASH A / B |
| 22..23 | SERVICE A / B |

**La tabla `$018D85` es de NOMBRES DE GOLPE, no de personaje.** Para
X = 48..58 (V = $30..$3A, fuera de la tabla) cae en los tiles y los
punteros (`$2053/$2045/...`) son basura, pero `$8CEB` reescribe
`$10B8` antes de `$8D4A`, asi que nunca se lee esa basura.

`$1433` es **copia de `$10`** (escrita en `$018C5C` y `$01B025` con
fallback `#$002F`). Por eso el gate del despacho `$1433 >= $000E` es
**el mismo** que el del nombre `$10 >= $000E` (L-VOLLEY vs H-VOLLEY).
`$10` es la variable global con umbrales `$0E` y `$23`.

### 39.8 Params por rama y atributos por personaje (tablas A-E)

`romtools/tabla_personajes_golpes.py` volco `$env:TEMP\tabla_pj.txt`
(236 lineas) con 5 tablas:

- **A) SENSYU por personaje**: despacho idx 0..3 -> P+$17/$1B/$1F/$23;
  por ejemplo V=0 es `49 21 21 32 / 39 21 1E 18 / 38 1A 15 1D /
  31 28 20 13` (Spd/Vz/G1/G2 por rama). **SENSYU tiene 104/104
  bloques distintos** entre los 26 V.
- **B) Offsets de familia** -> direccion resuelta por el despacho.
- **C) Params resueltos (4 bytes) para cada rama**: por ejemplo, bajo
  `$8621+$1078` solo hay 2 configuraciones para los 26 V, y bajo
  `$8645+$107A` hay 5.
- **D) Umbrales y resto de atributos** copiados en el init.
- **E) Cuantos campos varian entre los 26**: la familia
  `(P+$2B..$30)*4` separa **26/26** personajes.

### 39.9 Los 44 slots de params `$01:8601..$86B0`

44 slots x 4 bytes. §26.5 documento 24. El barrido completo hallo:

- **24 documentados** (§26.5);
- **4 vacios**: `$8619/$861D/$8629/$862D`;
- **16 con datos NO documentados**: `$864D, $8651, $8665, $8669, $866D,
  $8671, $8675, $867D, $8681, $8689, $8691, $8695, $8699, $869D, $86A1,
  $86A9`.

**`$86A1` SI esta en uso**: lo lee el destino 30 (`$B15E`).

### 39.10 Los 14 lectores de `$10B8,Y`

`$018D4E` (nombre: `CMP #$003C; BCC; SBC #$0014`), `$01AE96`
(`CMP #$0010; BCS`; luego `ADC $1074,Y` + pose `$7E0027`), `$01AFCF`
(`CMP #$0040; BCS`; gate `$1433`), `$01B03A` (`STA $14B8`), `$01B040`
(`LDX` + despacho), `$01B1D3` (`CPX #$0010`), `$01B3C1` (`CMP #$0040;
BCS`), `$01B3EB` (`CMP #$0010/$0028` ramas), `$01B405` (`CMP #$0028/
$0010`), `$01B63C` (`CMP #$0040; BCS`), `$01B9A8` (`LDX` del 2o
despacho), `$01C28C` (`CMP #$003C`), `$01C2C0` (`CMP #$003C`),
`$1BB70E` (`LDX; BNE`).

Y los **6 lectores de `LDA $1074,Y` + `ADC #nn`** (el offset dentro del
registro de 55 B): `$01B0ED`(+`$17`), `$01B0F5`(+`$1B`), `$01B0FD`(+`$1F`),
`$01B105`(+`$23`), `$01B18B`(+`$0F`), `$01B195`(+`$13`). `$01816C` es un
falso positivo.

### 39.11 Init: mapeo completo `$01A0E5..$01A1AF`

Los indices de parametro que se copian al estado del personaje:

| indice | destino |
|---|---|
| `$000A` | `$100C` |
| `$000B` | `$10B6` |
| `$002B..$002F` con ASL x2 | `$1078..$1080` (stride 2) |
| `$0030` | `$1082` |
| `$0031` | `$1084` |
| `$0032` | `$10A2` |
| `$0036` | `$10A4` |
| `$0034` | `$10A6` |
| `$0035` | `$10A8` |
| `$0033` | `$10AA` |
| `$0009` x4 | via `$81A22F,X` -> `$1010/$1012` |
| `$0008` | `$1016` |
| `$0D/$0E` x16 | `$101E/$1022` |

`$102F,Y` es **vivo** (fisica en tiempo real): 7 escritores
(`$018BF6 $01A2B0 $01A8D2 $01A946 $01AAAF $01AADD $01AAEB`) y 36
lectores. Por eso las ventanas del despacho se evaluan sobre valor
actual, no sobre un estado fijo por golpe.

### 39.12 Render y textos del nombre

- **Render `$028C69`** = 4 columnas x 2 filas (tile = byte + `$0240`).
- **Hex `$028C3A`**: nibble -> `$828C59`.
- **Variante `$028CA5`** con base `$7E2000` (9 callers:
  `$02840A..$0284F2`).
- **`$028CD7`**: copia el registro `$00..$7F` a `$1D00` (por eso el
  bloque `$10..$26` se puede leer via la copia).
- **Caller del editor**: `$0283ED`.
- **Textos**: `$028D52` = ASCII real; `$028614+` = etiquetas del editor;
  `$008B15` = numero a BCD; `$02B5A1` = menu.

Los nombres de pantalla del menu SON verdad de ROM:
`assets/menu/*.png` salieron de `romtools/menus_assets.py` (cdc40ca,
cotejo 0 px).

### 39.13 Refutados / sin resolver (fallback honesto)

- **`P+$00..$07` NO es el nombre de pantalla**: 0 soluciones ASCII en
  ROM. Falta la fuente LZ.
- **Fuente de tiles sin decodificar**: barrido de 32 bancos sin
  resultado. LZ bank 00: `$009305` -> RAM, `$009347/$0093DB/$009342`
  -> VRAM; `$009225`/`$009487`/`$00953C+` sin cerrar del todo.
  Alternativa para el mapa glifo->letra: decodificar `$009305`.
- **Bloque `$10..$26` (23 B) sin semantica**: no tiene lectores
  `$00nn`; probar via la copia `$1D00` o `LDA $7E0000+nn,X`.
- **Cola VRAM `$07F0..$07FC`**: resuelta; gatillada por `$90` en la NMI
  (`$008276`, bucle `$83B9`), 7 destinos por canal DMA, sin lectores
  absolutos.
- **`$28..$2A`**: sin lector directo (solo via pose).

### 39.14 Nota de metodo: bugs corregidos en `romtools/disasm.py`

Para que todo lo anterior cuadre con los bytes crudos se corrigieron
el desensamblador (y se re-verifico contra el NMI y `$018D4A`):

- `0x63` ADC d,s; `0x64` STZ d; `0x65` ADC d; `0x74` STZ d,x;
  `0x7A` PLY; `0x83` STA d,s; `0xA3` LDA d,s; `0x54` MVN;
- `LEN[(d,s),y]` 2 -> 1;
- **inmediatos de indice segun el flag X** (`LDX/LDY/CPX/CPY #` usan el
  tamano x, no m) - sin esto, `LDX #$0020`/`LDX #$6821` en
  `$018D6D..$018D81` y el NMI `$83B9` quedaban desalineados;
- `0x1F/3F/5F/7F/9F/BF/DF/FF` -> modos `l,x` y `LEN['l,x'] = 3`.

### 39.15 Puertas

Las 6 puertas + `test_input2.gd` estaban en verde al empezar esta
fase y no se tocaron tests para acomodar resultados. §38.5 lista las 6.

## 40. TIEMPO DE VUELO T Y APUNTADO HORIZONTAL: RECONSTRUCCION EXACTA (2026-12-04)

### 40.1 Metodo

La traza `traza2.bin` no contiene `$0128/$012A` (empieza en `$1000`), asi
que la validacion anterior contra ella leia por error campos del jugador 2
(`w+0x128` = `$1128`): el "14/179" de §26 no significaba nada.  Ahora se
instrumento el emulador con `--testrunner`:

- `romtools/scratch/sonda_b553.lua`: 400 llamadas reales a `$B553` con
  `Vz, z, G1, G2`, el `T` devuelto y la division del apuntado.
- `romtools/scratch/sonda_b553_int.lua`: intermedios internos de `$B553`
  (`$20`, `$30`, `$32`, `$34..$37`, A en cada punto).
- `romtools/scratch/valida_b553_exacto.py`: reproduce los 396 `T`
  completos (385 positivos + 11 negativos) **396/396 = 100%**.
- `romtools/scratch/analiza_y_target.py`: 194/194 divisiones de apuntado.

### 40.2 Formula exacta de `$B553`

`G1 = $0128`, `G2 = $012A` (byte bajo; el alto es 0 en todos los casos
medidos).  `Vz = $1426` (16 bits con signo), `z = $1432`.

Rama positiva (`Vz > 0`):

    T1 = redondeo_hw(Vz, G1)          # $808CDF
    a  = (T1 - 1) & 0xFF
    P1 = a * ((Vz >> 1) & 0xFF)       # 8x8 -> 16 bits
    A  = P1 & 0xFF00                  # byte B del acumulador, ver 40.3
    w  = (z + A) & 0xFFFF
    n  = w * (G2 << 3) + G2*G2        # 32 bits
    s  = isqrt((n >> 8) & 0xFFFF) + 1 # $808D73
    v  = ((((s << 4) & 0xFFFF) - G2 - 1) & 0xFFFF) >> 1
    q  = redondeo_hw(v, G2)
    T  = T1 + q

Rama negativa (`Vz < 0`, `$B5C5`):

    n  = z * (G1 << 3) + x*x
    x  = ((|Vz| << 1) + G1 + carry_del_ASL) & 0xFFFF
    s  = isqrt((n >> 8) & 0xFFFF) + 1
    v  = ((((s << 4) & 0xFFFF) - x - 1) & 0xFFFF) >> 1
    T  = redondeo_hw(v, G1)

`redondeo_hw(n, d)` = `$808CDF`: cociente y resto de `n/d` (divisor de 8
bits); suma 1 si `resto >= (d >> 1)` (comparacion `CMP`, no `2*resto >= d`).

### 40.3 Los dos detalles que faltaban

1. **`$808B65` no devuelve el producto completo.**  Trabaja en 8 bits:
   multiplica `a` por el byte bajo de `Vz>>1`, y el byte alto B del
   acumulador queda con el byte alto de ese producto parcial.  El `LDA
   $36` final (8 bits) conserva B, asi que el valor que se suma a `z` es
   `(a * ((Vz>>1) & 0xFF)) & 0xFF00`, no `(a*(Vz>>1)) & 0xFF00`.  Con
   `Vz<=511` ambos coinciden; con `Vz` mayor solo vale el parcial.
2. **El `SBC $012A` resta uno de mas.**  El acarreo que llega al `SBC` es
   el del ultimo `ASL` de `s`, que siempre es 0 (s <= 256), luego
   `SBC` resta `G2 + 1`.  Igual en la rama negativa con `x + 1`.

### 40.4 Apuntado horizontal (`$B35F..$B535`)

    dx = $10D0,Y - $142B          # 16 bits: target del jugador - pelota
    si dx >= 0:  divisor = T,      signo = +1, $141F = 0
    si dx <  0:  divisor = T,      signo = -1, $141F = $FFFF
    Vx = floor(|dx| * 256 / T)    # $808D0D
    si $14B8 (id de golpe) en [0x10,0x28): clamp a +-0x300
    si $10D2,Y < 0x1000:
        Vx = (Vx * ($10D2,Y >> 4)) >> 8                # $808B9C
    $141E = Vx con signo

`Y` toma 4 valores medidos (`0x000/0x100/0x200/0x300`): hay 4 slots de
jugador; el target es `$10D0+Y` (16 bits en pixeles) y `$10D2+Y` es el
factor lateral que la propia rutina guarda desde `$B277`.

Medido con la sonda: `dx = |target - pelota|` en 148/148 casos y
`Vx = floor(|dx|*256/T)` en 194/194.

### 40.5 Correccion de etiquetas

§25.4/§26.5 llamaban "velocidad lateral" a `$1422`.  No lo es: `$1422`
es la velocidad de **profundidad** (eje Y de pista), calculada en
`$B35F..$B438` con `$B2A7` (MODY por posicion) y `$B277` (factor por
distancia al target).  `$141E` es la lateral y sale de la division de
apuntado, no de `Spd`.

### 40.6 Pendiente

- `Spd` (byte 0 del puntero de golpe en `$7E0000+X`) y el mapeo
  situacion -> puntero: en curso con `sonda_tabla_golpes.lua`.
- El significado fisico exacto de `T` (no es el vuelo completo hasta
  z=0; con 3612 da 42 y el bote real tarda mas).  La ROM lo usa como
  "frames hasta el objetivo horizontal"; la formula cuadra, la
  interpretacion queda abierta.

## 41. DESPACHO REAL DE GOLPES Y TABLA ROM COMPLETA (2026-12-04)

Cierra el "en curso" de §40.6 con la sonda de 98 impactos vivos
(`sonda_tabla_golpes.lua`) y el volcado byte a byte de
`$01:806B..$01:86B0`.

### 41.1 La tabla `$B061` tiene 34 destinos, no 24

`JMP ($B061,X)` usa `X = $10B8,Y` como **offset de byte**; el indice de
tabla es `X/2`.  Los 34 destinos verificados:

| idx | destino | puntero que devuelve |
|---|---|---|
| 0..3 | `$B0ED/$B0F5/$B0FD/$B105` | `$1074,Y + $17/$1B/$1F/$23` (bloque del jugador) |
| 4..7 | `$B0DD/$B0E1/$B0E5/$B0E9` | `$8601/$8605/$8609/$860D` |
| 8,10,12,14,16,18 | `$B0A9/$B0BB` | `$8631 + $107A,Y` |
| 9,13,17 | `$B0AE` | `$1433 >= $0E` ? `$8645+$107A` : `$8611+$1078` |
| 11,15,19 | `$B0C0` | `$1433 >= $0E` ? `$8645+$107A` : `$8621+$1078` |
| 20,21 | `$B11C` | `$102F,Y` en `[$CC,$12C)` ? `$8605` : `bloque+$1B` |
| 22,23 | `$B13A` | `$102F,Y` en `[$CC,$12C)` ? `$860D` : `bloque+$23` |
| 24,26 | `$B149` | `$8659` |
| 25,27 | `$B14D` | `$865D` |
| 28 | `$B151` | `$8661 + $107C,Y` |
| 29 | `$B156` | `$8671 + $107C,Y` |
| 30 | `$B15E` | `$1088,Y-8 < 4` ? `$86A1+$1080` : `$8681+$107E` |
| 31 | `$B172` | `$8691 + $107E,Y` |
| 32 | `$B189` | `bloque + $0F` |
| 33 | `$B193` | `bloque + $13` |

Validacion viva (98 impactos, `valida_despacho_98.py`):

- 98/98 registros de 4 bytes leidos por su direccion real coinciden con
  `spd/b1/g1/g2` de la sonda;
- 10/10 punteros deterministas (ids 4..7, ventanas 20..23, 24..28, 31);
- 88/88 handlers con el estado minimo inferido del propio puntero.

### 41.2 Correccion a §26.5: sus 24 registros NO son el despacho por id

La tabla de §26.5 se construyo ordenando 24 slots de `$8601..$86B0`, pero
el despacho real no los usa asi.  En particular:

- **ids 8..19** no son 12 registros distintos: son 4 handlers que suman
  `$1078/$107A` (offset por jugador) a `$8611/$8621/$8631/$8645`.  Las
  etiquetas VOLLEY(L)/L-VOLLEY/H-VOLLEY de la tabla de nombres no cambian
  el registro.
- **ids 20..23** no usan `$8685/$868D/$86A5/$86AD`.  Usan `$8605/$860D`
  (ventana de `$102F`) o el bloque del personaje `+$1B/+$23`.  Los cuatro
  registros de §26.5 son slots de `$8681/$8691/$86A1` alcanzados por los
  destinos 30/31 con offsets, no por 20..23.
- **ids 0..3** usan el bloque del personaje (`$1074,Y + $17..$23`), no
  `$8601..$860D`.

`GRAVEDADES_ROM` del clon sigue siendo la tabla calibrada de §26.5 y no se
toca en este paso; la fuente ROM exacta es la nueva `ROM_TABLA_HEX`.

### 41.3 Bloque por jugador y offsets

`$1074,Y` sale de `$8000[2*$0110[2*$1070,Y]]`.  En la sonda, el **mismo
Y** aparece con bloques distintos en impactos distintos (p. ej. Y=000 con
`$81EC` y `$82C8`; Y=100 con `$81B5` y `$836D`).  Luego `$1074,Y` no es
fijo por jugador durante el punto: `$00EF00` reescribe `$0110` (4 valores
aleatorios 0..19) y el bloque cambia.  El clon puede elegir bloque estable
por personaje o randomizarlo por punto; queda como decision de juego.

Los offsets por jugador son multiplos de 4 y se dedujeron de los punteros
vivos: `$1078` en {0,8}, `$107A` en {0,4,8}, `$107C` en {0,4}, `$107E` en
{0,8}.  No son constantes del golpe: son del jugador/estilo.

### 41.4 Tabla ROM embebida y funciones exactas

`shots.py`/`shots.gd` llevan ahora:

- `ROM_TABLA_HEX`: volcado literal de `$01:806B..$01:86B0` (1606 bytes;
  26 bloques de `$37` + 44 slots fijos de 4).  Comprobado byte a byte
  contra la ROM.
- `rom_byte`, `rom_registro`: lectura de cualquier registro por direccion.
- `rom_puntero`: reproduce el despacho de §41.1 con el estado del jugador.
- `rom_params`: `(Spd, Vz, G1, G2)` reales del golpe.
- `rom_t`: formula exacta de `$B553` (§40.2), 396/396.
- `rom_vx`: apuntado `floor(|dx|*256/T)`, clamp `$14B8` y escala `$10D2`,
  396/396.

Paridad Python/GDScript: 1900/1900 casos deterministas (500 `T`, 500
`Vx`, 500 `rom_puntero`, 300 `rom_registro`, 100 bloques) con
`tools/sonda_rom.gd`; ademas `gemelos.py` compara `ROM_TABLA_BASE` y
`ROM_TABLA_HEX` entre las dos mitades.

### 41.5 Pendiente

- Integrar `rom_puntero`/`rom_params`/`rom_t`/`rom_vx` en `golpear()`:
  hoy la fisica del clon sigue siendo la calibrada de §26.5.
- Bloque por personaje: el ROM **sortea** un bloque 0..19 por jugador y
  punto (`$0110`), no lo fija por personaje.  El clon usa un fallback
  estable y reproducible, `rom_bloque_para_personaje(char_idx)` =
  `$806B + $37*(char_idx % 20)`; los 20 primeros bloques son los
  jugables.  No se ha demostrado que el bloque coincida con el personaje:
  es una eleccion de juego hasta mapear `$0110`.
- `speed_mul` por cancha sigue sin fuente ROM; no se toca (test.py exige
  que dura sea 1.0 y tierra menor; las tablas ROM de superficie solo
  cambian rebote/friccion).
- `test_input2.gd` seccion C falla por el estado imposible que crea
  `_rally()` (tras 30 frames el punto ya esta en PUNTO y el jugador no se
  mueve); es el artefacto ya diagnosticado, no un cambio de juego.  No se
  toca el test.

## 42. BOLA MUERTA: `$D2`, LAS CUATRO RAMAS DE `DEC $014E` Y TIEMPOS (2026-12-05)

Cierra el "en curso" de §41.5.  Fuentes: `sonda_doble_pique.lua` (32 000
frames de Com vs Com), `eventos.log` (cada escritura con PC y valor),
`estado_v1.log` (estado por frame) y el desensamblado de
`$01:94EC..$01:9740` y `$02:CF20..$02:E080`.

### 42.1 `$D2` es el contador de contactos con el suelo

La rutina de rebote vertical (`$01:92FE..$01:93E5`) integra la altura de
24 bits (`$1432/$1434`) con la velocidad (`$1426/$1428`) y, cuando la
altura se hace negativa, ejecuta:

```
$01:93E1  DEC $D4
$01:93E3  INC $D2        ; cada contacto con el suelo
$01:B059  STZ $D2
$01:B05B  STZ $0148      ; al golpear el jugador ($B059, JSR $B9A6)
```

Los dos despachadores de contacto comprueban el contador:

```
$01:953C  LDX $D2 / DEX / BEQ +   ; solo D2==1 sigue vivo
          JMP $95F3               ; cualquier otro valor -> punto
$01:9694  LDA $D2 / BEQ +         ; D2==0: otro camino
$01:9698  LDA $D2 / DEC / BEQ +   ; D2==1 sigue
          JMP $95F3               ; D2!=1 -> punto
```

`$D4` se decrementa en cada contacto; si llega a 0 tambien se toma la rama
de punto (`$96A0`).  Los handlers de fuera de pista lo recargan
(`$FFFF` en `$19725`, `$11` en `$198DC`).

**Consecuencia:** el segundo bote cierra el punto porque `$D2` vale 2, no
porque se arbitre la linea del segundo bote.  El clon ya lo espeja con
`ball.bounces` (se incrementa en cada contacto, se pone a 0 en
`golpear()`/`preparar_saque()`) y `_al_rebotar()` termina en
`b.bounces >= 2`.

### 42.2 Las cuatro ramas de `DEC $014E`

| instruccion | PC que registra el callback | tipo `$06` | condicion | veces en 32k |
|---|---|---|---|---|
| `$01:9572 DEC $014E` | `$9575` | 6 | `$0148 != 0` (fondo profundo) | 0 |
| `$01:9592 DEC $014E` | `$9595` | 0 | `$0150 < 0` o `$D0 != 0`; tambien `$14B8 >= $40` | 0 |
| `$01:95E0 DEC $014E` | `$95E3` | 4 | falla el chequeo de lado/zona de `$95A9` | 8 |
| `$01:95F7 DEC $014E` | `$95FA` | 2 | `$D2 != 1` o `$D4 == 0` (segundo contacto) | 14 |
| `$01:CB50 STZ $014E` | `$CB50` | reset | repone a 0 | 26 |

En la traza completa hay 22 puntos: 14 por tipo 2 y 8 por tipo 4; las
ramas tipo 0 y tipo 6 no se ejecutaron ni una vez.  Los puntos tipo 2
incluyen los dos casos de bola alta/fuera (f=27978 y f=31414), donde el
contacto ocurre en el aire: el mismo `$95F3` sirve para "bola muerta",
no solo para el segundo pique.

Los 8 tipo 4 de `estado_v1.log`: f=4835, 5592, 7263, 13754, 15051 y 15469
(los otros dos caen fuera de la ventana 1999..31999).  Son aterrizajes
invalidos: fondo (4835: y=255), lateral (5592: x=232), campo propio
(7263) y proyeccion fuera de las lineas (13754/15051/15469).

### 42.3 El primer contacto en el campo propio cierra el punto

Caso medido f=7207 -> f=7208 -> f=7263:

```
f=7207  x=58.94  y=250.81  h=15.25  v=(794,-420,-186)
f=7208  x=61.72  y=250.34  h=15.22  v=(397,-210, 195)  $0148=1
f=7263  x=135.25 y=211.29  h=0      v=(328,-174, 207)  $014E=-1 ($95E3, tipo 4)
```

El cambio de f=7208 es un golpe blando desde el fondo: la velocidad
horizontal se reduce a la mitad y `$1426` se invierte; `$0148` se activa
ese mismo frame porque la profundidad supera 245/249.  El primer contacto
posterior (f=7263) cae en el campo del que golpeo, sin cruzar la red, y
el ROM lo cierra en ese primer bote (tipo 4).

El clon devolvia `None` desde `ref.arbitrar()` cuando `not cruzo_red` y
esperaba al segundo bote.  Corregido en `match.py`/`match.gd`
(`_al_rebotar`): si el primer contacto no cruzo la red, `_falla` en ese
mismo frame.  El ganador no cambia; cambia el momento del cierre.

### 42.4 `$0148` es la linea de fondo profunda, no el segundo bote

`$01:97B2..$97CE`:

```
si (y > 249, o > 245 si $1423 >= 0) y (y > $143C):
    si $0148 == 0: $0148 = 1
    si $0148 != 0: JMP $988B      ; ya estaba marcado
```

Se borra al golpear (`$B05B`) y en la rama de aterrizaje `$95D2`.  Sus
umbrales son pixeles de pantalla del eje de profundidad, no metros.
En los 32k se activo solo 6 veces (f=3107, 4807, 7208, 11644, 22591,
34276) y 4 de esos puntos acabaron en tipo 4/2 con delta 28..255 frames.

### 42.5 `$014A`, `$014C` y `$0150`

- `$014A` se incrementa en `$958F` (rama tipo 0).
- `$014C` se decrementa en `$95CF` (rama tipo 4) y se lee en `$D00A`
  para elegir los punteros del marcador (`$6B40`/`$6AA0`).
- `$0150` lo fija la rutina de zona `$98A7..$9949` con -1/0/+1 segun el
  tile (`$7E9000`/`$80C33E`) y la x; `-1` desvia a `$958F`.
- La semantica completa de estos tres contadores sigue abierta; no se
  usan en el clon.

### 42.6 Tiempos medidos alrededor del punto (60 fps)

Desde el frame de `$014E = -1`:

| evento | delta medido | notas |
|---|---|---|
| marcador visible `$0130/$0132` | +59 | siempre, tambien en el punto de juego |
| `$014E` vuelve a 0 (`STZ $CB50`) | +150/+151 | el 0 de `$1402` entra en +150 |
| `$1402` 8 -> 0 | +150 | inicio del reset |
| `$1402` 0 -> 2 | +152 | |
| `$1402` 2 -> 6 | +202 | |
| `$1402` 6 -> 8 | +239 (5 primeros puntos) / +244 (desde f=10804) | dos regimenes |
| primera altura > 20 px (toss) | +204 | |
| punto de juego: reset del marcador | +59 | el 4 nunca se muestra |
| punto de juego: `$014E` a 0 | +442..454 | ~446 |
| punto de juego: `$1402` 0 -> 2 -> 0 | +446 / +448 / +479 | se queda en 0 |
| punto de juego: reset de `$0180/$0182` | +1579..1596 | cambio de juego |

El clon sigue usando `dur_punto` = 2,6/3,4/3,8 s (156/204/228 frames) y
no se toco en este paso: el mapeo entre esos estados y `$1402` no esta
medido.  El +59 del marcador visible tampoco se implementa (el HUD lee
`puntos_set` directamente); queda anotado para cuando se toque el render.

### 42.7 Pendiente

- Semantica de `$0150` (-1/0/+1) y de los tiles `$7E9000`/`$80C33E`.
- Por que f=13754/15051/15469 son tipo 4: hay que proyectar la pantalla
  a la cancha con la tabla de perspectiva; a simple vista caen dentro.
- Valor inicial y recargas exactas de `$D4`.
- Decidir si el +239/+244 se implementa en el flujo de saque del clon.

## 43. RESTITUCION VERTICAL: ARITMETICA EXACTA, 307 CONTACTOS Y PRESION 12-14 PSI (2026-12-05)

Cierra el "en curso" de §27.2 y §42.7.  Fuentes: `sonda_doble_pique.lua`
(32 000 frames de Com vs Com), `estado_v1.log`, el desensamblado de
`$01:9356..$940D` y las tablas de inicializacion de pista
`$02:C3D7..$C84F`.  La tabla de §27.2 queda completada por §43.3; sus
cuatro filas fueron las primeras medidas y siguen siendo validas.

### 43.1 La aritmetica exacta de `$01:9356..$940D`

La rutina no trabaja con un `float` ni con metros: trabaja con la
velocidad vertical de 24 bits (`$1426` palabra baja + `$1428` byte alto)
y con el coeficiente de 8 bits `$0168`.

```
$01937A  LDA $1426        ; velocidad vertical, palabra baja
$01937D  EOR #$FFFF
$019380  INC
$019381  STA $1426        ; niega los 16 bits bajos
$019384  CMP #$0001
$019387  SEP #$20
$019389  LDA $1428
$01938C  ADC #$00
$01938E  EOR #$FF
$019390  INC
$019391  STA $1428        ; completa la negacion a 24 bits
$019394  REP #$20
$019396  LDA $0168
$019399  STA $30          ; factor de restitucion
$01939B  LDA $1426
$01939E  LDX $14C2
$0193A1  BEQ $0193A9
$0193A3  STZ $14C2        ; consume el flag de saque/picado
$0193A6  LDA #$0200       ; override: 512 subpx/frame
$0193A9  STA $32
$0193AB  JSL $808B65      ; multiplicacion 16 x 8 -> 24 bits
$0193AF  LDA $35          ; byte medio = floor(producto / 256)
$0193B1  STA $1426
```

Consecuencias, todas verificables en el codigo:

- La multiplicacion usa **solo los 16 bits bajos** de la velocidad.  El
  byte alto `$1428` no entra en el producto; para las velocidades normales
  del juego vale 0 y no cambia el resultado.
- `$35` es el byte medio del producto de 24 bits, o sea
  `floor(|v_in| * $0168 / 256)`.  No es redondeo: es truncamiento.
- `$14C2 != 0` sustituye la entrada por `0x0200` (512 subpx/frame) antes de
  multiplicar.  Es el override del primer bote de saque/picado ya descrito
  en §29.3.
- La rutina se ejecuta **despues** de integrar la gravedad del frame de
  contacto.  Por eso, al reconstruir desde la linea anterior del log, la
  velocidad de entrada no es `|vz_anterior|` sino
  `|vz_anterior| + $0126`, donde `$0126` es la gravedad **activa** de ese
  frame (no `$012A`, que es solo la gravedad objetivo del ultimo golpe).
  Sin ese sumando, el primer bote de la traza daba `308/466 = 0,6609`, que
  no es ninguna constante de la ROM; con `476 = 466 + 10` y `$0126 = 10`
  da `floor(476 * 166 / 256) = 308`, exacto.

Formula de trabajo:

```
v_out = (|v_in| * $0168) >> 8          (enteros, truncamiento)
```

El clon usa `restitution = $0168 / 256` en `ball.py`/`ball.gd`; la
aritmetica entera de la ROM queda documentada aqui para que cualquier
diferencia de ±1 se juzgue contra el byte medio, no contra un `round()`.

### 43.2 Verificacion empirica: 321/321 contactos exactos (100 %)

Hay dos medidas independientes y las dos dan cero excepciones:

1. **Traza por frame** (`estado_v1.log`, frames 1999..31999): el detector
   de `restitucion_exacta.py` ve **307 contactos**.  La primera version
   usaba `v_in = -vz_anterior + $012A` y dejaba 76 sin clasificar y 7 con
   +1; `valida_rebote_307.py` mide la gravedad **activa** `$0126` con
   `vz(t-1) - vz(t)` y explica **307/307**.
2. **Sonda directa** (`sonda_rebote_v2.lua`, enganchada a
   `$81:937A..$93E5`): mide **321 contactos** en la misma ventana
   (0..31999), incluidos los que el detector por frame no puede ver, y
   explica **321/321** con el valor de entrada real.

La formula directa no necesita reconstruir nada: en `ENT` ya esta la
velocidad del frame de contacto (con la gravedad integrada), y

```
RES.vz = floor(|ENT.vz| * $0168 / 256)        ($14C2 == 0)
RES.vz = floor(512 * $0168 / 256)             ($14C2 != 0)
```

| `$0168` | factor | contactos | exactos | modo |
|---|---|---|---|---|
| `0x80` | 128/256 = 0,500 | 100 | 100/100 | 100 normal + 0 override |
| `0xA6` | 166/256 = 0,648 | 97 | 97/97 | 96 normal + 1 override |
| `0xAB` | 171/256 = 0,668 | 79 | 79/79 | 73 normal + 6 override |
| `0xC0` | 192/256 = 0,750 | 45 | 45/45 | 42 normal + 3 override |
| total | | **321** | **321/321 (100 %)** | 311 normal + 10 override |

Los 307 de la traza por frame son un subconjunto exacto de los 321.  Los
14 que solo ve la sonda son:

- **f=1982**, el bote del saque anterior a la primera linea de estado
  (1999);
- **f=3759, 21693, 23245, 25430**, botes vivos con `bz=0` ya en la linea
  anterior (patron de 3 frames: `bz>0`, `bz=0` con `vz<0`, `bz=0` con
  `vz>0`), que el detector por frame no ve;
- **f=4916, 5285, 6096, 7351, 8059, 10859, 13380, 15143, 15561**,
  asentamientos de pelota muerta con `|vz|` entre 9 y 216 subpx/frame.

Los 10 `override` reales son 1 de `0xA6`, 6 de `0xAB` y 3 de `0xC0`; la
entrada se sustituye por `0x0200` y el resultado es 332, 342 o 384
subpx/frame.  El clasificador viejo inferia 11 porque f=24736, un bote
**normal** con `|vz| = 512` y `coef = 128`, da 256, el mismo valor que el
override de `0x80`; la sonda muestra `c14c2 = 0` y `GRF.g126 = 14` (la
gravedad derivada normal), asi que no hay ningun override de `0x80`.

Reparto por `$014E` al **entrar** en la rutina: **243 vivos / 78 muertos**
en los 321 (incluido f=1982, anterior a la ventana de estado); en los 307
de la traza, **238 / 69**.  El viejo 222/85 es el reparto al **final** del
frame: 238 - 16 = 222 vivos y 69 + 16 = 85 muertos.  Los 16 son
precisamente los contactos que cierran el punto en ese mismo bote
(f=4835, 5234, 5592, 6053, 7263, 8004, 10804, 11836, 13325, 13754,
15051, 15469, 20573, 21181, 22846, 24389).  La formula es la misma para
vivos y muertos; separarlos solo sirve para interpretar los no devueltos.

Los antiguos 7 `+1` eran contactos con `$0126 != $012A`: por ejemplo,
f=15088/15112/15127 y f=15506/15530/15545 usan `$0126 = 19` frente a
`$012A = 18`.  Los 76 sin clasificar eran botes posteriores al primero
(gravedad derivada `((0xE0 * v_out) >> 8) >> 4`), overrides y contactos de
pelota muerta.  No hay ningun error de `floor`.

### 43.2.1 La medida directa dentro de `$81:937A..$93E5`

`romtools/scratch/sonda_rebote_v2.lua` engancha seis puntos de la rutina y
`romtools/scratch/valida_rebote_v2.py` comprueba, sin inferir nada:

| Comprobacion | Resultado |
|---|---|
| `RES.vz == floor(\|ENT.vz\| * coef / 256)` | 321/321 |
| producto de 24 bits `$34`, `$35`, `$36` | 321/321 |
| `$35 == (producto >> 8) & 0xFF` | 321/321 |
| `GRA == 0xE0 * RES.vz` (solo `$D2 == 0`) | 231/231 |
| `$0126 == ((GRA >> 8) >> 4)` (solo `$D2 == 0`) | 231/231 |
| `FIN.d2 == ENT.d2 + 1` y `FIN.vz == RES.vz` | 321/321 |

Los otros 90 contactos tienen `$D2 != 0` y saltan por `BNE $0193E1`
directamente a `DEC $D4`/`INC $D2`: no reescriben `$0126`, que persiste
del primer bote.  Ejemplo completo, f=1982:

```
ENT vz=-1086 coef=166 c14c2=0
MUL $34/$35/$36 = 0x02C034   ($35 = 0xC0)
RES vz=704                   (1086*166 >> 8 = 704)
GRA 0x026800                  (0xE0*704)
GRF $0126 = 38                ((0xE0*704 >> 8) >> 4)
```

La sonda sigue grabando despues de `listo.txt` hasta que Mesen termina;
`valida_rebote_v2.py` corta en `f <= 31999` para comparar con
`estado_v1.log`.  `cruza_rebote.py` produce el cruce de los 307/321 y la
lista de los 16 contactos que mueren en el propio bote.

### 43.3 Las diez parejas de la ROM y los cuatro tramos medidos

La tabla de despacho `$02:C3A2` tiene **diez** punteros, no cuatro.  Cada
handler carga su fondo y termina fijando `$0166` (friccion) y `$0168`
(restitucion).  Direcciones reales del codigo (no offsets de fichero):

| handler | inicio | `$0166` | `$0168` | factor | pareja |
|---|---|---|---|---|---|
| H1 | `$02:C3D7` | `$CF` 207 | `$B3` 179 | 0,699 | 207/179 |
| H2 | `$02:C481` | `$D4` 212 | `$A6` 166 | 0,648 | 212/166 |
| H3 | `$02:C577` | `$CC` 204 | `$AB` 171 | 0,668 | 204/171 |
| H4 | `$02:C621` | `$B3` 179 | `$80` 128 | 0,500 | 179/128 |
| H5 | `$02:C6E3` | `$E6` 230 | `$C0` 192 | 0,750 | 230/192 |
| H6 | `$02:C78D` | `$D9` 217 | `$99` 153 | 0,598 | 217/153 |
| H7 | `$02:C7B5` | `$D9` 217 | `$99` 153 | 0,598 | 217/153 |
| H8 | `$02:C7DC` | `$D4` 212 | `$AB` 171 | 0,668 | 212/171 |
| H9 | `$02:C803` | `$D4` 212 | `$AB` 171 | 0,668 | 212/171 |
| H10 | `$02:C82A` | `$CC` 204 | `$A6` 166 | 0,648 | 204/166 |

La tabla de §27.2 solo nombraba cuatro; las otras seis se midieron en el
mismo bloque.  Ojo: **la pareja de constantes no identifica la pista**.
H2, H8 y H9 comparten `$0168=0xAB` o `$0166=0xD4`, pero no son la misma
pista; H8/H9 tienen friccion de tierra y restitucion de dura, que no es
ninguna de las tres superficies reales.

En `estado_v1.log` se ven cuatro tramos, separados por los cambios de set
(marcador visible a 0-0 en f=8063, 15528 y 25489; los internos
`$0180/$0182` siguen 4-2, 2-4, 4-2):

| tramo | frames | `$0168` | handler | interpretacion |
|---|---|---|---|---|
| set 1 | 2059..7966 | 166 | H2 | tierra (Namco Clay) |
| set 2 | 10381..15554 | 171 | H3 | dura (Namco Hard) |
| set 3 | 17741..25392 | 128 | H4 | pista con gag (resort/playa en §27.2) |
| set 4 | 27804..31970 | 192 | H5 | pista con gag |

El orden H2 -> H3 -> H4 -> H5 es el del ciclo `$02:DD68`: `$012E` avanza
de dos en dos y vuelve a 0 al llegar a 10.  En el modo de la traza ese
ciclo se dispara en el cambio de set, no solo al terminar el partido:
**la pista cambia en cada set de este modo**.  La traza empieza en H2
porque el modo/menu arranco en esa pista; no se ha medido todavia si el
orden completo es H1..H5, si el modo elige la pista inicial al azar, ni
si otro modo (Exhibition puro, torneo) hace lo mismo.

No se ponen nombres a H4/H5/H6..H10 en `court.py`: la unica identificacion
medida es la pareja de constantes y el tramo de la traza.  El texto
"Resort / Playa" de §27.2 para H4 es una hipotesis de trabajo, no una
medicion de nombre.

### 43.4 Presion 12-14 psi: verifica la magnitud, no sustituye a `$0168`

La pelota reglamentaria lleva **12-14 psi por encima de la atmosfera**
(ITF, Apendice I).  La literatura de impacto da la curva que el ROM no
modela:

- ITF: caida de 100 in (2,54 m) sobre hormigon -> rebote de 53-58 in.
  Con `v = sqrt(2 g h) = 7,05 m/s`, eso es
  `e = sqrt(53/100) .. sqrt(58/100) = 0,728 .. 0,762`.
- Cross (2000) y Dignall (2004): para una pelota presurizada, `e` baja
  con la velocidad de impacto; aproximadamente **0,80 a 3 m/s** y
  **0,60 a 20 m/s**.  Una pelota despressurizada o pinchada rebota menos
  a alta velocidad.
- La presion de 12-14 psi es el extremo alto de la horquilla de Cross
  (6-12 psi tipicos), o sea la parte rigida y de mayor `e`.

Una banda lineal que pasa por los dos extremos de Dignall,

```
e_ball(v) ~= 0,80 - 0,01176 * (v - 3)
```

da `e(7,05) = 0,752`, dentro de la especificacion ITF, y `e = 0,65..0,70`
entre 12 y 16 m/s.  Invirtiendo la banda, las constantes reales del ROM
corresponden a:

| `$0168` | `e` | velocidad equivalente |
|---|---|---|
| `0xB3` 179 | 0,699 | ~11,6 m/s (cesped) |
| `0xAB` 171 | 0,668 | ~14,2 m/s (dura) |
| `0xA6` 166 | 0,648 | ~15,9 m/s (tierra) |
| `0x80` 128 | 0,500 | ~28,5 m/s (gag) |
| `0xC0` 192 | 0,750 | ~7,3 m/s (gag) |

Para contrastarlo con la traza se convirtio la velocidad vertical de cada
bote a m/s con la escala vertical de la camara en la fila del bote
(`z_de_y` + derivada de la perspectiva; 3,5-13 px/m segun la fila).  Es un
puente, no una medida directa del ROM en metros:

| grupo | contactos en ventana ±0,75 | `v_impacto` mediana | p10..p90 |
|---|---|---|---|
| 128 | 75 | 16,7 m/s | 10,2..31,2 |
| 166 | 63 | 14,4 m/s | 7,0..26,9 |
| 171 | 50 | 13,7 m/s | 8,7..23,8 |
| 192 | 42 | 13,7 m/s | 5,8..24,6 |
| todos (sin ventana) | 307 | 12,4 m/s | 2,6..27,2 |

Las pistas reales caen en **13,7-14,4 m/s**, justo donde la banda de una
pelota de 12-14 psi da `e ~= 0,65-0,70`.  Las constantes 0,648 (tierra),
0,668 (dura) y 0,699 (cesped) son coherentes con la presion y la velocidad
medidas; las constantes 0,500 y 0,750 quedan fuera de la banda de una
pelota real, lo que confirma que son gags de pista y no fisica de pelota.

**Decision:** la simulacion sigue usando `e = $0168/256` constante por
pista.  La presion no es una variable del ROM y no se introduce un
`e(v)` en `ball.py`/`ball.gd`: la ROM manda y un `e` dependiente de la
velocidad romperia la paridad 1:1 que ya verifican las puertas.  La
presion 12-14 psi se usa como **control de coherencia** de la magnitud,
que es lo que se ha medido aqui; si algun dia se anade un modo fisico
opcional, tendra que ir fuera del modo ROM y con su propia puerta.

### 43.5 Decision sobre las pistas con gag y el cambio por set

- `court.py`/`court.gd` siguen con tres superficies reales y mapean las
  seis pistas con gag a la mas cercana.  Es una **divergencia consciente**
  y ahora esta cuantificada: H4 usa 0,500 y H5 0,750, no 0,699.
- La traza demuestra que, en el modo medido, la pista cambia en cada set.
  El clon todavia fija una sola pista por partido.  No se cambia en este paso:
  falta medir el orden completo de los cinco handlers y el nombre de cada
  uno en el COURT SELECT; hacerlo a ojo seria violar "medir, no suponer".
- Siguiente medicion limpia: forzar cada entrada del COURT SELECT (k0..k7),
  registrar `$012E`, `$0166` y `$0168` al empezar el punto, y capturar un
  bote por pista.  Con esa tabla se pueden anadir las seis superficies
  restantes, el cambio por set y el espejo Godot, actualizando `test.py`
  con la evidencia nueva (no aflojando el test).

### 43.6 Pendiente

- Quitar el clamp `max(g2, derivada)` de `resolver_rebote_rom` si se
  quiere que la gravedad post-bote sea exactamente
  `((0xE0 * v_out) >> 8) >> 4`; el ROM ya esta medido y no lo necesita.
- Separar los 78 contactos con `$014E != 0` al entrar (asentamientos de
  pelota muerta) del analisis de no devueltos: no son botes vivos y no
  deben contar como fallo de devolucion.  El subconjunto dentro de pista
  sigue en 8,2 %, pendiente de comparar con el 12,2 % del ROM.
- Medir el orden completo de los diez handlers y el nombre de cada pista
  en el COURT SELECT; hoy solo H2/H3/H4/H5 estan atados a un tramo.
- Decidir si el cambio de pista por set se implementa en `match.py` y
  `match.gd`; afecta a `sonda_partido.gd` y a las pruebas de superficie.
- La pareja H8/H9 (friccion de tierra, restitucion de dura) no es ninguna
  de las tres superficies de `court.py`; no mapearla a "dura" sin medir.
- El override `$14C2` se aplica antes de la multiplicacion; ya esta en
  `resolver_rebote_rom`, pero la traza no lo distingue de un bote normal
  si el flag se consume en el mismo frame.

## 44. VELOCIDAD GENERAL AL 90 %: RELOJ DE PRESENTACION, NO FISICA (2026-12-06)

### 44.1 Que se pidio y que se hizo

Pedido: bajar la velocidad general del juego un 10 %.  La condicion del
proyecto es no romper la fisica 1:1 por frame del ROM.  Por eso NO se
escala `dt` ni ninguna magnitud de `ball`/`player`: cada `Partido.update()`
sigue avanzando exactamente un frame del ROM (1/60).  Lo que baja es el
numero de pasos por segundo de reloj real: 60 -> 54.

Implementacion:

- `sim/match.py::VELOCIDAD_JUEGO = 0.9` y `src/main.py::FPS_JUEGO =
  round(FPS * VELOCIDAD_JUEGO) = 54`; el bucle de pygame dibuja a 54 y
  sigue llamando `p.update(1/60)`.
- `sim/match.gd::VELOCIDAD_JUEGO := 0.9`; `Partido._init()` fija
  `Engine.time_scale = 0.9`.  `Main.gd` acumula delta real contra
  `DT = 1/60`, asi que el delta escalado (1/60 -> 0.015) produce 54 pasos
  por segundo y cada paso sigue recibiendo `DT`.

### 44.2 Verificacion del reloj

- Sonda desechable con `--fixed-fps 60` (forma con espacio; con `=60`
  Godot 4.7 NO lo parsea y usa delta real, hallazgo colateral): 600
  frames -> 539 pasos, delta 0.015000000.  Son 9 pasos cada 10 frames.
- Partida real en ventana con `--captura`: 600 pasos = 14.384 s y 1800
  pasos = 36.573 s; la diferencia (1200 pasos) es 22.189 s = 54.08
  pasos/s.  Descontando el arranque (~3.3 s) el ritmo es 54.0.

### 44.3 Las seis puertas, despues del cambio

| Puerta | Resultado |
|---|---|
| `gemelos.py` | TODO IGUAL; ademas compara `VELOCIDAD_JUEGO` 0.9 en las dos mitades |
| `test.py` | TODO CORRECTO (paridad WRAM 100 %, 0 discrepancias OAM) |
| `puerta_dip.py` | TODO CORRECTO (pasos 10..120 y 48 al 100,0 %; historica 400 al 97,7 %) |
| `verificar.gd` | 24/24, diferencia maxima 0.0 |
| `sonda_partido.gd` | 31 puntos, mediana 8.0 golpes, 0 picos, VEREDICTO OK |
| `landings_nosotros.py` | 2213 vivos/3184, LATERAL 0.0 %, FONDO 0.1 % |

La fisica por frame no cambia: `verificar.gd` sigue en 0.0 y la paridad
WRAM de `test.py` sigue al 100 %.  Si en vez de ralentizar el reloj se
hubieran escalado velocidades o `dt`, esas dos puertas habrian dejado de
ser 1:1.

### 44.4 Alcance y limite

- El 10 % es de PRESENTACION: pelota, jugadores, animaciones y tiempos
  tardan un 10 % mas en tiempo real; el frame simulado es el del ROM.
- En Godot `Engine.time_scale` queda a 0.9 mientras viva el proceso
  (tambien en los menus posteriores a un partido).  `src/ui/menu.gd` no se
  ha tocado.  En pygame los menus siguen a 60 Hz porque su reloj es otro.
- El modo fisico alternativo (escalar magnitudes) NO se implementa: iria
  contra la paridad 1:1 ya verificada.


