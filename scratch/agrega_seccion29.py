p = r"R:\Documents\Proyecto predeterminado\romtools\HALLAZGOS.md"
with open(p, "r", encoding="utf-8") as f:
    c = f.read()

seccion29 = """

---

## 29. FÍSICA DETERMINISTA DEL SAQUE: TOSS, IMPULSO PICADO Y OVERRIDE DE REBOTE ($01:B430..$01:B466 / $01:9A8D)

### 29.1 Dinámica exacta del Toss ($01:9218..$922D)
En el lanzamiento del saque (frames 2644 a 2684 en `traza_rally_1200.csv`), la pelota no sigue una aceleración continua libre sino un acumulador discreto de 16 bits en punto fijo 8.8 (`$1432`/`$1433` para $Z$ y `$1426` para $V_z$):
1. **Condición de inicio (Frame 2644):**
   - Altura de salida en mano: $Z = 16.0\\text{ px}$ (`$1433=16, $1432=0$).
   - Impulso vertical inicial: $V_{z0} = +896\\text{ subpx/frame}$ ($3.5\\text{ px/frame}$).
2. **Gravedad fija del Toss:**
   $$G_{\\text{toss}} = 32\\text{ subpx/frame}^2 = 0.125\\text{ px/frame}^2$$
   En cada frame exacto de los 41 frames de subida y bajada:
   $$V_{z, t+1} = V_{z, t} - 32$$
   $$Z_{t+1} = Z_t + V_{z, t+1}$$
3. **Cenit exacto (Frame 2672):**
   - $V_z = 0$, $Z = 63\\text{ px} + 64/256\\text{ px} = 63.25\\text{ px}$.
   - OAM sincronizado frame a frame: `$82` ($Z \\le 41$), `$81` ($44 \\le Z \\le 56$), `$80` ($Z \\ge 57$).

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
Cuando la pelota de saque impacta el suelo en el Frame 2708 ($Z \\le 0$):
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
$$V_{z, \\text{rebote}} = \\lfloor (512 \\times 179) / 256 \\rfloor = \\lfloor 91648 / 256 \\rfloor = 358\\text{ subpx/frame}$$
Coincidencia **100.0% bit a bit** con WRAM `$1426 = +358` en el frame 2708.

### 29.4 Paridad determinista
Certificado en `test_paridad_emulador.py` y verificado en la Sección 10 de `test.py`:
- `test_paridad_toss_wram()`: 41/41 frames con 0 error bit a bit.
- `test_paridad_saque_vuelo_wram()`: 30/30 frames con 0 error bit a bit (vuelo con $G_1=41$, bote en suelo con override `$14C2` y subida con $G_2=19$).
"""

with open(p, "a", encoding="utf-8") as f:
    f.write(seccion29)

print("HALLAZGOS.md Seccion 29 agregada con exito")
