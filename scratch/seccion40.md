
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
