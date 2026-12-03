p = r"R:\Documents\Proyecto predeterminado\romtools\HALLAZGOS.md"

seccion30 = """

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
| `0x000E` | `$01:A704` | Buceo / Tirada al suelo (Dive) | Activado cuando distancia $> 1.50\\text{ m}$ |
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
"""

with open(p, "a", encoding="utf-8") as f:
    f.write(seccion30)

print("HALLAZGOS.md Seccion 30 agregada con exito")
