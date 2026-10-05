# HALLAZGOS DEL ROM — Smash Tennis (Europe) / Super Family Tennis

ROM: `M:\win\Smash Tennis (Europe).sfc`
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

## Pendiente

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
