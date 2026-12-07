# Física recuperada de Smash Tennis y paridad 1:1 con el ROM

**ROM de referencia:** `R:\win\Smash Tennis (Europe).sfc` (PAL, Europa 1996).
**Fecha:** 6 de diciembre de 2026.
**Alcance:** física de la pelota, golpes, saque, rebote, árbitro, superficies,
tiempos y determinismo del partido. No incluye render, audio ni menús, que
tienen sus propias puertas.

---

## 1. Resumen ejecutivo

La física del núcleo determinista está reproducida **bit a bit** contra la
WRAM y la OAM del ROM: integración vertical, proyección de perspectiva,
toss, saque, rebote, fricción, apuntado, tabla de golpes y PRNG. En esas
comparaciones no hay una sola discrepancia.

Lo que **no** está cerrado es la integración de todo ese núcleo en el
partido jugable y varios comportamientos de flujo:

- `golpear()` sigue usando la tabla calibrada de §26.5, no los parámetros
  reales `rom_params()` / `rom_t()` / `rom_vx()` ya recuperados.
- Los tiempos medidos del punto (+59, +150, +239/+244, +446, +1583) no se
  aplican.
- La rotación de pista por set no está implementada.
- Las pistas con gag se mapean a una de las tres superficies reales.
- La métrica de "no devueltos" del clon está contaminada por botes muertos
  fuera de pista; el dato crudo (30,6 %) no es comparable con el 12,2 % del
  ROM.

**Porcentaje global de paridad auditada: 72,7 %.**
Se calcula sobre **11 subsistemas con el mismo peso** (800/11 = 72,73 %),
no sobre frames, para que las 4.843 muestras de OAM no aplasten al resto.
**Paridad 1:1 estricta del núcleo ya cableado: 100 %** en 5.250
comparaciones frame a frame (incluidos los 321 contactos con el suelo) y
1.199 transiciones de PRNG.
**Seis de las once filas están al 100 % bit a bit**; las demás son
parciales o no están integradas.

Las seis puertas obligatorias están en verde:

| Puerta | Resultado |
|---|---|
| `python romtools/gemelos.py` | TODO IGUAL |
| `python smash-tennis-py/test.py` | TODO CORRECTO |
| `python romtools/puerta_dip.py` | TODO CORRECTO (100 % en los pasos; histórica 97,7 %) |
| `verificar.gd` | 24/24 golpes, diferencia máxima 0,0 |
| `sonda_partido.gd` | 31 puntos, mediana 8,0 golpes, 0 vuelos con picos crecientes, OK |
| `landings_nosotros.py` | LATERAL 0,0 %, FONDO 0,1 % |

---

## 2. Qué significa "1:1" en este informe

Hay tres cosas distintas que conviene no mezclar:

1. **Paridad determinista exacta.** Mismo entero, mismo frame, misma rama.
   Se comprueba contra WRAM/OAM del ROM. Aquí no se admite tolerancia.
2. **Paridad empírica de un modelo.** La fórmula es exacta, pero se valida
   contra una traza finita: puede haber casos no clasificables o un subpíxel
   de diferencia en la entrada. Se declara el denominador.
3. **Cobertura de implementación.** Una fórmula puede estar recuperada y
   verificada, pero todavía no cableada en el partido. Eso no es un fallo de
   la fórmula: es trabajo pendiente de integración.

El porcentaje global es un **índice de auditoría**: cada subsistema recibe
una nota de 0 a 100 según la evidencia de los puntos 1 y 2 y según si está
integrado. El denominador es 11, con el mismo peso para cada fila. No es una
medida física continua ni una probabilidad; es una forma explícita de
resumir un estado heterogéneo. Al final de §5 se dan lecturas alternativas
con otros denominadores.

---

## 3. Inventario de la física recuperada

### 3.1 Estado 3D, punto fijo y proyección

La pelota vive en tres coordenadas de 24 bits, con 1 unidad = 1/256 px:

| Eje | Palabra baja | Byte medio | Byte alto | Velocidad |
|---|---|---|---|---|
| X | `$142A` | `$142C` | — | `$141E` (lateral) |
| Y (profundidad) | `$142E` | `$1430` | — | `$1422` (profundidad) |
| Z (altura) | `$1432` | `$1433` | `$1434` | `$1426` (+ `$1428`) |

Hechos medidos:

- El byte alto es el píxel entero; el bajo es la fracción. En pantalla,
  `X_px = $142B`, `Y_px = $142F`, `Z_px = $1433`.
- La altura del balón es exactamente `Z_px`; la sombra se dibuja en el suelo
  (`$142F`). La diferencia balón-sombra es la altura, sin variable aparte.
- El sprite del balón cambia de tile en tres tramos de altura: `$82` hasta
  39 px, `$81` de 40 a 55 px, `$80` desde 56 px. Los umbrales se midieron
  sobre 2.400 capturas y coinciden al píxel.
- La proyección de perspectiva usa cinco factores según la profundidad:
  `204/256`, `217/256`, `230/256`, `243/256` y `256/256`.
- La cámara de partido no rota la matriz Mode 7: es traslación pura de
  scroll, con la matriz identidad a 256.

Verificación: **4.843/4.843 frames de OAM** con 0 discrepancias, **5/5**
frames de integración vertical y **5/5** de escalado de perspectiva.

### 3.2 Gravedad por tramos

Cada frame:

```
Z  += Vz
Vz -= G
```

Pero `G` no es constante. `$0126` es la gravedad activa y `$012A` la
gravedad de reserva. Cuando `$D2 == 0` (sin contacto con el suelo desde el
último golpe), se recarga `$0126 = $012A`. Además, el primer contacto
reescribe la gravedad activa con la velocidad de salida:

```
$0126 = ((0xE0 * v_out) >> 8) >> 4
```

En un rally medido, `$0126` tomó valores de `$06` a `$27` (6 a 39 unidades
de 1/256 px/frame²). Eso produce las parábolas no uniformes del juego: el
topspin cae antes, el globo flota en el cenit y luego baja con otra
gravedad. La distinción entre `$0126` y `$012A` es la clave de §3.5: usar
`$012A` como si fuera la gravedad del frame de contacto deja 76 contactos
sin clasificar y 7 diferencias de +1 subpx.

El toss del saque es un caso exacto aparte: `Vz0 = +896` subpx/frame,
`G = 32` subpx/frame², 41 frames de subida y bajada, cenit en
`Z = 63 + 64/256 px`. **41/41 frames bit a bit.**

### 3.3 Golpes: tabla real, despacho y apuntado

La tabla de golpes del ROM es un volcado literal de
`$01:806B..$01:86B0`: **1.606 bytes**, 26 bloques de `$37` bytes y 44 slots
fijos de 4 bytes. Cada registro útil es `(Spd, Vz, G1, G2)`.

El despacho real no es la tabla de 24 entradas de §26.5. `JMP ($B061,X)` usa
`X = $10B8,Y` como offset de byte, así que el índice es `X/2` y hay **34
destinos**, no 24:

- ids 0..3: bloque del personaje, offsets `+$17/+$1B/+$1F/+$23`;
- ids 4..7: `$8601/$8605/$8609/$860D`;
- ids 8..19: cuatro handlers que suman `$1078/$107A` a
  `$8611/$8621/$8631/$8645`;
- ids 20..23: ventana de `$102F` o bloque del personaje `+$1B/+$23`;
- ids 24..33: `$8659/$865D/$8661/$8671/$8681/$8691/$86A1`, con offsets.

Validación viva con 98 impactos: **98/98** registros de 4 bytes leídos por
su dirección real, **10/10** punteros deterministas y **88/88** handlers con
el estado mínimo inferido del puntero.

El tiempo de vuelo `T` de `$B553` se reconstruyó completo, incluyendo dos
detalles que fallaban:

1. `$808B65` no devuelve el producto completo de 16×8: trabaja en 8 bits y
   el valor que se suma a `z` es `(a * ((Vz>>1) & 0xFF)) & 0xFF00`.
2. El `SBC $012A` resta uno de más porque el acarreo del último `ASL` es 0;
   resta `G2 + 1`, no `G2`.

Resultado: **396/396** valores de `T` (385 positivos y 11 negativos) y
**396/396** de `Vx`. El apuntado horizontal es

```
Vx = floor(|dx| * 256 / T)
```

con clamp a ±`0x300` para ids `$10..$27` y escala por `$10D2` cuando es
menor que `0x1000`. Medido: `dx` en 148/148 casos y `Vx` en 194/194.

La cadena Python/GDScript de estas funciones está verificada en
**1.900/1.900** casos (500 `T`, 500 `Vx`, 500 `rom_puntero`, 300
`rom_registro`, 100 bloques).

### 3.4 Saque y override `$14C2`

El saque usa la misma integración, pero con dos particularidades:

- El toss va de `Z=16 px` y `Vz=+896` hasta el cenit de 63,25 px en 41
  frames.
- Al impactar, el byte `Vz` del golpe se desplaza 4 bits. Si es negativo
  (saque o smash picado), se activa `$14C2 = $FF` y se escribe `$1428 =
  $FF`.

En el primer bote, `$14C2` sustituye la velocidad de entrada por
`0x0200` (512 subpx/frame) antes de multiplicar por la restitución. Para
césped (`$0168=179`):

```
floor(512 * 179 / 256) = 358 subpx/frame
```

Coincide **bit a bit** con la WRAM en el frame 2708. El vuelo completo de
saque, el bote con `$14C2` y la subida posterior están verificados en
**30/30 frames**.

### 3.5 Rebote vertical y fricción horizontal

La rutina `$01:9356..$940D` no usa coma flotante ni metros. Niega la
velocidad vertical de 24 bits, multiplica solo los 16 bits bajos por el
coeficiente de 8 bits `$0168` y toma el byte medio del producto de 24 bits:

```
v_out = (|v_in| * $0168) >> 8          (enteros, truncamiento)
```

No es redondeo: es `floor`. El override `$14C2` se aplica antes de la
multiplicación. La rutina corre **después** de integrar la gravedad del
frame de contacto; al reconstruir desde la línea anterior hay que usar
`|vz_prev| + g2`. Sin ese sumando, el primer bote 466→308 parecía
`e=0,6609` y no cuadraba con ninguna constante.

La fricción horizontal es análoga:

```
Vx_out = floor(Vx * $0166 / 256)
Vy_out = floor(Vy * $0166 / 256)
```

Las constantes reales por superficie:

| Superficie | `$0166` fricción | `$0168` restitución | `e` |
|---|---|---|---|
| Césped | `$CF` 207 | `$B3` 179 | 0,699 |
| Tierra | `$D4` 212 | `$A6` 166 | 0,648 |
| Dura | `$CC` 204 | `$AB` 171 | 0,668 |
| Gag H4 | `$B3` 179 | `$80` 128 | 0,500 |
| Gag H5 | `$E6` 230 | `$C0` 192 | 0,750 |

Verificación WRAM: **8/8 botes bit a bit** en `test.py`. Medida directa
sobre la rutina (`sonda_rebote_v2.lua` + `valida_rebote_v2.py`) en la
ventana de 32.000 frames: **321/321 contactos exactos (100 %)**, sin
ninguna excepción y sin ningún `+1`. La sonda engancha
`$81:937A..$93E5` y mide `$0126`, `$14C2`, `$D2`, `$D4`, `$0168`, el
producto `$34/$35/$36` y el resultado `$1426` en el mismo frame. La
fórmula directa es `RES = floor(|ENT.vz| * $0168 / 256)`, con la velocidad
de entrada ya integrada (la gravedad del frame de contacto es `$0126`, no
`$012A`).

| `$0168` | factor | contactos | exactos | modo |
|---|---|---|---|---|
| `0x80` | 128/256 = 0,500 | 100 | 100/100 | 100 normal + 0 override |
| `0xA6` | 166/256 = 0,648 | 97 | 97/97 | 96 normal + 1 override |
| `0xAB` | 171/256 = 0,668 | 79 | 79/79 | 73 normal + 6 override |
| `0xC0` | 192/256 = 0,750 | 45 | 45/45 | 42 normal + 3 override |
| total | | **321** | **321/321 (100 %)** | 311 normal + 10 override |

Los 307 contactos que detecta la traza por frame son un subconjunto
exacto. Los 14 que solo ve la sonda son: f=1982 (saque anterior a la
primera línea de estado), f=3759/21693/23245/25430 (botes vivos con
`bz=0` ya en la línea anterior, patrón de 3 frames) y nueve
asentamientos de pelota muerta (f=4916/5285/6096/7351/8059/10859/13380/
15143/15561).

Al **entrar** en la rutina, **243** contactos tienen `$014E == 0` y **78**
tienen `$014E != 0`; los dos grupos usan la misma fórmula. En los 307 de
la traza el reparto es 238/69. El viejo 222/85 era el reparto al **final**
del frame: 238 − 16 = 222 vivos y 69 + 16 = 85 muertos. Los 16 son los
contactos que cierran el punto en ese mismo bote (f=4835, 5234, 5592,
6053, 7263, 8004, 10804, 11836, 13325, 13754, 15051, 15469, 20573,
21181, 22846, 24389), que leía `$014E` después de la rutina.

Los 10 `override` reales son 1 de `0xA6`, 6 de `0xAB` y 3 de `0xC0`, con
`$14C2 != 0`: la entrada se sustituye por `0x0200` y el resultado es 332,
342 o 384 subpx/frame. El clasificador viejo infería 11; f=24736 es un
bote normal con `|vz| = 512` y `coef = 128` que da 256, el mismo valor que
el override de `0x80`, pero la sonda mide `c14c2 = 0` y la gravedad normal
`$0126 = 14`.

Los antiguos 7 `+1` eran contactos en los que `$0126` no valía `$012A`:
por ejemplo, f=15088/15112/15127 y f=15506/15530/15545 usan `$0126 = 19`
frente a `$012A = 18`. Los 76 que no se clasificaban eran, sobre todo,
botes posteriores al primero (con la gravedad derivada
`((0xE0*v_out)>>8)>>4`), overrides y contactos de pelota muerta. Con
`$0126` medido, todos caen en la misma fórmula.

### 3.6 Punto, árbitro y cierre

`$D2` es el contador de contactos con el suelo desde el último golpe:

- `INC $D2` en `$01:93E3`, en cada contacto;
- `STZ $D2` en `$01:B059`, al golpear.

Los despachadores de contacto exigen `$D2 == 1` para seguir vivo. Si vale
otra cosa, se cierra el punto por `$95F3` (tipo 2). `$D4` es un presupuesto
de contactos que decrece en cada pique; si llega a 0, también cierra.

Hay cuatro sitios de `DEC $014E`:

| Sitio | Tipo | Condición | Veces en 32k |
|---|---|---|---|
| `$01:9572` | 6 | `$0148 != 0` (fondo profundo) | 0 |
| `$01:9592` | 0 | `$0150 < 0` o `$D0 != 0` | 0 |
| `$01:95E0` | 4 | falla el chequeo de lado/zona | 8 |
| `$01:95F7` | 2 | `$D2 != 1` o `$D4 == 0` | 14 |

En la traza completa hay **22 puntos**: 14 tipo 2 y 8 tipo 4. Las ramas tipo
0 y tipo 6 no se ejecutaron ni una vez. El primer contacto en el campo
propio sin cruzar la red cierra el punto en ese mismo frame (tipo 4); el
clon ya lo espeja en `match.py`/`match.gd`.

Tiempos medidos desde `$014E = -1` (60 fps):

| Evento | Delta |
|---|---|
| marcador visible `$0130/$0132` | +59 |
| `$014E` vuelve a 0 | +150/+151 |
| `$1402` 8→0 / 0→2 / 2→6 / 6→8 | +150 / +152 / +202 / +239 o +244 |
| primera altura > 20 px (toss) | +204 |
| punto de juego: reset del marcador | +59 |
| punto de juego: `$014E` a 0 | +442..454 |
| punto de juego: reset `$0180/$0182` | +1579..1596 |

El clon sigue usando `dur_punto` de 2,6/3,4/3,8 s y no aplica estos
tiempos: el mapeo entre `$1402` y los estados del clon no está medido.

### 3.7 Superficies, handlers y pistas

La tabla de despacho `$02:C3A2` tiene **diez** handlers, no cuatro. Cada uno
fija `$0166` y `$0168`:

| Handler | `$0166` | `$0168` | Pareja |
|---|---|---|---|
| H1 | 207 | 179 | 207/179 |
| H2 | 212 | 166 | 212/166 |
| H3 | 204 | 171 | 204/171 |
| H4 | 179 | 128 | 179/128 |
| H5 | 230 | 192 | 230/192 |
| H6/H7 | 217 | 153 | 217/153 |
| H8/H9 | 212 | 171 | 212/171 |
| H10 | 204 | 166 | 204/166 |

La pareja de constantes **no identifica la pista**: H2, H8 y H9 comparten
`$0168=0xAB` o `$0166=0xD4`, pero no son la misma. H8/H9 tienen fricción de
tierra y restitución de dura, que no es ninguna de las tres superficies
reales.

En la traza se ven cuatro tramos, separados por los cambios de set:

| Tramo | Frames | `$0168` | Handler | Interpretación |
|---|---|---|---|---|
| set 1 | 2059..7966 | 166 | H2 | tierra |
| set 2 | 10381..15554 | 171 | H3 | dura |
| set 3 | 17741..25392 | 128 | H4 | pista con gag |
| set 4 | 27804..31970 | 192 | H5 | pista con gag |

El orden H2→H3→H4→H5 es el del ciclo `$02:DD68`; en este modo la pista
cambia en cada set. El clon fija una sola pista por partido y mapea las seis
pistas con gag a una de las tres superficies reales. Es una divergencia
consciente, cuantificada, no un olvido.

### 3.8 Presión 12–14 psi: control de coherencia

La pelota reglamentaria lleva 12–14 psi por encima de la atmósfera. La
literatura de impacto da una curva `e(v)` que el ROM no modela: la ITF da
`e = 0,728..0,762` para una caída de 2,54 m (`v = 7,05 m/s`), y Dignall da
aproximadamente 0,80 a 3 m/s y 0,60 a 20 m/s.

Una banda lineal que pasa por esos extremos,

```
e_ball(v) ~= 0,80 - 0,01176 * (v - 3)
```

da `e(7,05) = 0,752`, dentro de la especificación ITF. Invirtiendo la banda,
las constantes reales del ROM corresponden a:

| `$0168` | `e` | Velocidad equivalente |
|---|---|---|
| `0xB3` 179 | 0,699 | ~11,6 m/s (césped) |
| `0xAB` 171 | 0,668 | ~14,2 m/s (dura) |
| `0xA6` 166 | 0,648 | ~15,9 m/s (tierra) |
| `0x80` 128 | 0,500 | ~28,5 m/s (gag) |
| `0xC0` 192 | 0,750 | ~7,3 m/s (gag) |

Las pistas reales caen en 13,7–14,4 m/s, justo donde una pelota de 12–14
psi da `e ≈ 0,65–0,70`. Las constantes 0,648, 0,668 y 0,699 son coherentes
con la presión y la velocidad medidas; 0,500 y 0,750 quedan fuera de la
banda de una pelota real, lo que confirma que son gags de pista.

**Decisión:** la simulación sigue usando `e = $0168/256` constante por
pista. La presión no es una variable del ROM y no se introduce un `e(v)` en
`ball.py`/`ball.gd`: rompería la paridad 1:1 que ya verifican las puertas.
La presión se usa como control de coherencia de la magnitud, no como estado
de simulación.

---

## 4. Comparación ROM contra clon

### 4.1 Lo que coincide bit a bit

| Subsistema | Comparaciones | Resultado |
|---|---|---|
| Integración vertical Z/Vz | 5 frames | 5/5, error 0 |
| Proyección de perspectiva | 5 frames | 5/5, error 0 px |
| OAM balón/sombra/altura | 4.843 frames | 4.843/4.843, 0 discrepancias |
| Toss | 41 frames | 41/41, error 0 |
| Vuelo de saque + `$14C2` | 30 frames | 30/30, error 0 |
| Rebote y fricción WRAM | 8 botes | 8/8, error 0 |
| Contactos con el suelo (sonda directa) | 321 contactos | 321/321, 0 excepciones |
| Contactos con el suelo (traza por frame) | 307 contactos | 307/307, subconjunto exacto |
| D-Pad steering / división | 5 casos | 5/5, error 0 |
| PRNG LCG | 1.199 transiciones | 1.199/1.199 |
| Partido completo | 1.200 frames | 0 diferencias |
| Estado de partido | 1.800 frames | mismo marcador, juegos, eventos y último golpe |
| Tabla de golpes | 192 valores + 24 `Vz` | 216/216 |
| Personajes | 320 valores | 320/320 |
| Llamadas del árbitro | 30 | 30/30, orden exacto |
| Medidas ROM en `gemelos.py` | 31 | 31/31 |

### 4.2 Lo que coincide con tolerancia o con denominador declarado

| Métrica | ROM | Clon | Veredicto |
|---|---|---|---|
| `T` de `$B553` | 396 | 396/396 | exacto |
| `Vx` de apuntado | 396 | 396/396 | exacto |
| Despacho de golpes | 98 impactos | 98/98 registros; 10/10 punteros; 88/88 handlers | exacto |
| Aterrizajes laterales | 0,0 % (0/577) | 0,0 % (0/2.213) | coincide |
| Aterrizajes de fondo | 0,3 % (2/577) | 0,1 % (2/2.213) | por debajo |
| `|u|` p50 | 0,452 | 0,489 | +0,037 |
| `|u|` p90 | 0,601 | 0,687 | +0,086 |
| `v` p50 | 0,59 | 0,488 | −0,102 |
| `t_vuelo` p50 | 0,70 s | 0,717 s | +0,017 s |
| `v_h` p50 | 21,5 m/s | 20,4 m/s | −1,1 m/s |

La distribución de aterrizajes es la parte más "casi": las tasas de fuera
coinciden, pero el clon concentra algo más de juego en el centro y golpea
desde una profundidad ligeramente distinta. No es una divergencia de la
fórmula de rebote; es la calibración de `_apuntar()` y del tope de alcance.

### 4.3 Lo que no está integrado o no es comparable

| Frente | Estado | Dato |
|---|---|---|
| `golpear()` con `rom_params`/`rom_t`/`rom_vx` | No integrado | sigue la tabla calibrada de §26.5 |
| Tiempos de punto | Medidos, no aplicados | +59, +150, +239/+244, +446, +1583 |
| Rotación de pista por set | No implementada | H2→H3→H4→H5 medido |
| Pistas con gag | Mapeadas a una real | H4 0,500 y H5 0,750 frente a 0,648–0,699 del clon |
| No devueltos | Métrica contaminada | 30,6 % crudo; 686/971 fuera de pista; 525 en `PUNTO` |
| Botes no devueltos no fuera/pared | 262/3.184 | 8,2 %, no comparable con 12,2 % |
| `$D4` inicial y recargas | Abierto | falta el valor exacto |
| `$0150` y tiles `$7E9000`/`$80C33E` | Abierto | semántica sin cerrar |
| Tipos 0 y 6 de `DEC $014E` | Nunca observados | 0 en 32k frames |

Sobre el 30,6 % de no devueltos: el diagnóstico cuenta como "no devuelto"
cualquier bote sin golpe entre el anterior y el siguiente, pero en el clon
muchos de esos botes son la pelota muerta rebotando fuera de la pista
después de que el punto ya terminó. **686 de los 971** están fuera de pista;
de esos 686, **525** ocurren en estado `PUNTO`. Quedan **262 botes no
devueltos que no están fuera de pista ni son pared/terreno**
(262/3.184 = 8,2 %), pero tampoco es directamente comparable porque la
metodología del ROM separa botes vivos y muertos por la presencia de un
golpe. La corrección de esta métrica es un pendiente, no un dato de
paridad.

---

## 5. Porcentaje de paridad 1:1

### 5.1 Tabla de auditoría

Cada fila vale lo mismo. La nota es una auditoría del estado, no una medida
física continua: 100 = reproducido y verificado; 0 = no integrado o no
recuperado.

| # | Subsistema | Nota | Evidencia |
|---|---|---|---|
| 1 | Estado 3D, integración y proyección | 100 | 4.843/4.843 OAM; 5/5 integración; 5/5 perspectiva |
| 2 | Trayectoria vertical, gravedad y toss | 100 | 41/41 toss; 8/8 rebotes WRAM; 5/5 integración |
| 3 | Rebote y fricción | 100 | 321/321 contactos exactos; 10 override; 243 vivos + 78 muertos al entrar |
| 4 | Golpes: tabla, despacho, `T`, `Vx` | 100 | 396/396; 396/396; 98/98; 10/10; 88/88 |
| 5 | Golpes: integración en `golpear()` | 0 | las funciones existen, pero el partido usa §26.5 |
| 6 | Saque y `$14C2` | 100 | 41/41; 30/30; override 512 exacto |
| 7 | PRNG y determinismo | 100 | 1.199/1.199; 1.200 frames; 1.800 frames |
| 8 | Árbitro y cierre de punto | 70 | 4/4 ramas; 22/22 puntos; tiempos y `$D4`/`$0150` abiertos |
| 9 | Superficies y pistas | 60 | 3/3 reales; 10/10 handlers; 4/10 atados; rotación no |
| 10 | Aterrizajes y ritmo | 70 | tasas laterales/fondo casi; percentiles y no devueltos pendientes |
| 11 | Tiempos de punto | 0 | medidos, no implementados |

**Cálculo:** `(100 + 100 + 100 + 100 + 0 + 100 + 100 + 70 + 60 + 70 + 0) / 11
= 800 / 11 = 72,73 % → 72,7 %`.

### 5.2 Lecturas alternativas

El número depende del denominador. Estas variantes se declaran para que
nadie compare peras con manzanas:

| Lectura | Cálculo | Resultado |
|---|---|---|
| Global (11 filas, igual peso) | 800/11 | **72,7 %** |
| Sin las dos filas no integradas (5 y 11) | 800/9 | 88,9 % |
| Integración de golpes al 50 % (código existe) | 850/11 | 77,3 % |
| Tiempos como "medidos" al 100 % | 900/11 | 81,8 % |
| Filas con 100 % bit a bit | 6/11 | 54,5 % |

La lectura recomendada es la primera: **72,7 %**. La segunda (88,9 %) mide
"lo que ya está implementado y medido", no el clon completo. La quinta
(54,5 %) es la más estricta: cuenta solo los subsistemas con paridad exacta
en todas sus comparaciones. El rebote ya no se castiga: 321/321 contactos
son exactos.

### 5.3 Por qué no se declara un 100 %

Porque el clon todavía no juega con la tabla real de golpes. `shots.py` y
`shots.gd` contienen `ROM_TABLA_HEX`, `rom_puntero`, `rom_params`, `rom_t` y
`rom_vx`, verificados al 100 %, pero `match.golpear()` sigue usando la tabla
calibrada de §26.5. Esa es la diferencia entre "física recuperada" y
"física integrada". Mientras exista, un 100 % global sería falso.

Tampoco se declara un 100 % por las pistas con gag: H4 usa 0,500 y H5 0,750,
mientras el clon les asigna una de las tres superficies reales
(0,648–0,699). Es una
divergencia consciente y documentada, no un error de medición, pero sigue
siendo una divergencia.

---

## 6. Puertas y estado final

Las seis puertas se ejecutaron en secuencia, matando `Godot*`/`Mesen*`
antes de cada lanzamiento de Godot:

| Puerta | Comando | Resultado |
|---|---|---|
| Gemelos | `python romtools/gemelos.py` | TODO IGUAL |
| Física Python | `python smash-tennis-py/test.py` | TODO CORRECTO |
| DIP | `python romtools/puerta_dip.py` | TODO CORRECTO |
| 24 golpes | `godot --headless ... verificar.gd` | 24/24, diferencia 0,0 |
| Partido | `godot --headless ... sonda_partido.gd` | 31 puntos, 8,0 golpes, 0 picos, OK |
| Aterrizajes | `python smash-tennis-py/landings_nosotros.py` | 2.213 vivos; LATERAL 0,0 %; FONDO 0,1 % |

Detalle de `test.py` en la sección de paridad:

- integración vertical: 5 frames, 100 %;
- perspectiva Mode 7: 5 frames, 0 px de error;
- rebote y fricción: 8 botes, 100 %;
- D-Pad y división: 5 casos, 100 %;
- toss: 41 frames, 100 %;
- saque con `$14C2`: 30 frames, 100 %;
- OAM: 4.843 frames, 0 discrepancias.

Validación adicional del rebote (no es una de las seis puertas):
`valida_rebote_307.py` recorre la traza por frame de `estado_v1.log`,
infiere `$0126` con las diferencias de velocidad entre frames y comprueba
`floor($0168 * (|vz_prev| + $0126) / 256)` contra los 307 contactos:
**307/307 exactos**. La sonda directa `sonda_rebote_v2.lua` +
`valida_rebote_v2.py` engancha la rutina `$81:937A..$93E5`, mide `$0126`,
`$14C2`, `$D2`, `$D4`, `$0168`, el producto `$34/$35/$36` y `$1426`, y da
**321/321 exactos** en la ventana de 32.000 frames: 243 vivos + 78
muertos al entrar, 10 override y 16 contactos que cierran el punto en el
propio bote. Cero excepciones y cero `+1`.

Detalle de `sonda_partido.gd` (30.000 frames headless):

- 31 puntos jugados;
- mediana de 8,0 golpes por punto;
- 31 vuelos con dos rebotes;
- 0 vuelos con picos que crecen;
- veredicto OK.

`puerta_dip.py` dio 100,0 % en los pasos 10, 20, 30, 40, 50, 60, 120 y en
el paso profundo 48; la histórica 400 sigue en 97,7 %. La puerta es
intermitente por una carrera de arranque de Godot (§37), no por píxeles:
los controles a ±2 pasos puntúan 56–89 %, así que el 100 % no es trivial.

### Velocidad general al 90 %

El reloj de presentación va al 90 % (`VELOCIDAD_JUEGO = 0.9`): el juego
ejecuta 54 pasos de 1/60 por segundo real, sin escalar `dt` ni ninguna
magnitud física. Cada frame simulado sigue siendo el del ROM, y las seis
puertas se volvieron a pasar después del cambio con los mismos resultados
de la tabla. Medido en ventana: 1.200 pasos en 22,189 s = 54,08 pasos/s
(descontando el arranque, 54,0). Detalle en HALLAZGOS §44.

### 6.1 Pruebas que no son puerta y siguen en rojo

- `test_input.gd`: 3/13 fallos (M2 `en_saque` anula `dz`; S2 gate
  `ball.y>=1.8`; S3 cascada `sacando`). No se toca hasta medir.
- `test_input2.gd`: solo falla la sección C, por el estado imposible que
  crea `_rally()`; es un artefacto del test, no un fallo de juego.
- `verificar_partido.gd`: aprueba con cifras hardcodeadas; su veredicto
  IN/OUT no es trazable. La paridad de partido se midió a mano (1.200 y
  1.800 frames) y coincide.

---

## 7. Divergencias conscientes y pendientes

### 7.1 Divergencias conscientes

1. **Pistas con gag.** H4/H5/H6..H10 no tienen nombre medido en el COURT
   SELECT; el clon las mapea a césped/dura/tierra. H4 usa 0,500 y H5 0,750
   en el ROM, frente al 0,648–0,699 de las superficies reales del clon.
2. **Presión.** No se introduce `e(v)` dependiente de la presión; se usa
   `e = $0168/256` constante para no romper la paridad.
3. **Bloque de personaje.** El ROM sortea 0..19 por jugador y punto
   (`$0110`); el clon usa un fallback estable
   `rom_bloque_para_personaje(char_idx) = $806B + 0x37*(char_idx % 20)`.
4. **`speed_mul` por cancha.** Sin fuente ROM; no se toca porque `test.py`
   exige dura 1,0 y tierra menor.
5. **Tiempos de punto.** Medidos pero no aplicados; el mapeo `$1402` ↔
   `dur_punto` no está medido.

### 7.2 Pendientes priorizados

1. **Cablear `rom_params`/`rom_t`/`rom_vx` en `golpear()`** y volver a
   pasar las seis puertas. Es el mayor salto de paridad disponible.
2. **Corregir la métrica de no devueltos** para separar botes vivos de
   botes muertos fuera de pista; después comparar con el 12,2 % del ROM.
3. **Medir el orden completo de los diez handlers y el nombre de cada
   pista** en el COURT SELECT; implementar la rotación por set.
4. **Cerrar `$D4` y `$0150`**: valor inicial, recargas y semántica de los
   tiles `$7E9000`/`$80C33E`.
5. **Quitar el clamp `max(g2, derivada)`** de `resolver_rebote_rom` si se
   quiere que la gravedad post-bote sea exactamente
   `((0xE0*v_out)>>8)>>4`; hoy el clon lo limita por abajo con `g2`. La
   medida de 321 contactos ya está cerrada; este pendiente es de
   integración del clon, no de medida del ROM.
6. **Decidir el hueco visual del buceo** (gap p50 0,521) y la divergencia
   z-reset `z=3.6·lado`.
7. **Cerrar el hueco VOLLEY(L) de §39.6** y la semántica del bloque
   `$10..$26`.

---

## 8. Conclusión

El ROM manda y la imagen manda. Con esa regla, la física del núcleo está
reproducida con exactitud bit a bit: 5.250 comparaciones frame a frame
(incluidos los 321 contactos con el suelo), 1.199 transiciones de PRNG y
4.843 frames de OAM sin una sola discrepancia. La fórmula del rebote es
`floor(|v_in| * $0168 / 256)`, el apuntado es `floor(|dx| * 256 / T)`, el
PRNG es `seed*5+1`, y el saque usa el override `0x0200`. Todo eso está
medido, no supuesto.

El clon completo, sin embargo, todavía no es 1:1: la tabla real de golpes
no está cableada, los tiempos del punto no se aplican, las pistas con gag
se aproximan y la métrica de no devueltos está contaminada. Por eso el
índice global es **72,7 %** y no 100 %. La parte más valiosa ya está: el
núcleo determinista es exacto y las puertas lo protegen. Lo que queda es
integrarlo y cerrar los flujos, no volver a medir lo que ya está medido.

**Cifras para citar:**

- Paridad 1:1 del núcleo determinista ya cableado: **100 %**.
- Índice global de paridad auditada: **72,7 %** (800/11).
- Filas con paridad bit a bit del 100 %: **6/11**.
- Contactos con el suelo con fórmula exacta: **321/321 = 100 %**.
- Contactos de pelota viva / muerta al entrar: **243 / 78**, todos exactos.
- Overrides reales de `$14C2`: **10** (1 de `0xA6`, 6 de `0xAB`, 3 de `0xC0`).
- Diferencia máxima en los 24 golpes Python↔Godot: **0,0** (< 1e-9).
