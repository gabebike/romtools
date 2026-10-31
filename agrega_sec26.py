# -*- coding: utf-8 -*-
"""
agrega_sec26.py - Incorpora la Seccion 26 completa a HALLAZGOS.md
"""
import sys

sec26 = """

## 26. El modelo físico completo: tabla de los 24 golpes, arquitectura del motor y cálculo 3D

Medido y desensamblado el 31 oct 2026 directamente del ROM (`M:\\win\\Smash Tennis (Europe).sfc`, bank 01 y bank 80/81) y validado contra WRAM completa (`wram_full\\wram_f02750.bin`) y la secuencia del Com vs Com. Resuelve de forma definitiva los cuatro pendientes de §25.6.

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
     $$Y_{\\text{pantalla}} = Y_{\\text{suelo}} ($142F) - Z_{\\text{altura}} ($1433)$$
   - La sombra se proyecta directamente al suelo:
     $$Y_{\\text{sombra}} = Y_{\\text{suelo}} ($142F)$$
   - El sprite del balón conmuta entre 3 tiles (`$82`, `$81`, `$80`) en 8 tramos de 4 px de $Z$ vía tabla `$9F8C`.

3. **Escalado por perspectiva según profundidad ($Y$ en la pista):**
   En `$01:925E..$01:92A7`, la velocidad horizontal no es lineal: se multiplica por un factor de escala de Modo 7/perspectiva usando el multiplicador hardware de la SNES (`$004202/$004203`, subrutina `JSL $808B9C`):
   - Si $Y < 200$ px: escala horizontal = $204 / 256$ (0.797)
   - Si $200 \\le Y < 240$ px: escala horizontal = $217 / 256$ (0.848)
   - Si $240 \\le Y < 280$ px: escala horizontal = $230 / 256$ (0.898)
   - Si $280 \\le Y < 320$ px: escala horizontal = $243 / 256$ (0.949)
   - Si $Y \\ge 320$ px: escala horizontal = $256 / 256$ (1.000, fondo de pista cercano a cámara)

### 26.3 Gravedad por tramos (parábola no uniforme)

En cada frame `$1426 -= $0126`:
$$Z_{t+1} = Z_t + V_{z,t}$$
$$V_{z,t+1} = V_{z,t} - G_t$$
$$G_t = \\begin{cases} G_1 & \\text{mientras } V_{z,t} \\ge 0 \\text{ o } D_2 > 0 \\\\ G_2 & \\text{cuando } V_{z,t} < 0 \\text{ y } D_2 == 0 \\end{cases}$$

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
- `G1` = Gravedad inicial ($V_z \\ge 0$) en unidades de $1/256\\text{ px/frame}^2$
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
   $$\\Delta X_{\\text{steer}} \\in [30, 23, 17, 12, 8, 4, 1, 0, 0, -1, -4, -8]$$
   Permite al jugador desplazar el punto objetivo de caída hasta 30 píxeles a la izquierda o derecha en la pista contraria.

2. **Reparto de velocidades por división hardware (`$80:8D0D`):**
   El motor no dispara con un ángulo ciego prefijado; calcula el tiempo de vuelo estimado $T$ y resuelve las componentes de velocidad con la unidad de división hardware de la SNES (`$4204` dividend / `$4206` divisor):
   $$V_x = \\frac{X_{\\text{dest}} - X_{\\text{actual}}}{T}$$
   $$V_y = \\frac{Y_{\\text{dest}} - Y_{\\text{actual}}}{T}$$
"""

path = r'K:\Documents\Proyecto predeterminado\romtools\HALLAZGOS.md'
with open(path, 'a', encoding='utf-8') as f:
    f.write(sec26)

print("Section 26 appended successfully to HALLAZGOS.md!")
