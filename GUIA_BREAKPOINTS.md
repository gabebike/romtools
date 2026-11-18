# GUÍA DE CAPTURA — bsnes-plus + WRAM

Emulador instalado: `C:\Users\gab3\AppData\Local\Programs\bsnes-plus\bsnes-accuracy.exe`
Acceso directo en el Escritorio: `bsnes-plus.lnk` (limpio, sin ROM)
ROM: `R:\win\Smash Tennis (Europe).sfc`

Todos los comandos son de línea de órdenes de bsnes-plus. Formato verificado
leyendo el código fuente (`bsnes/ui-qt/application/arguments.cpp`):

```
<addr>[-<addr fin>][=<valor>][:<rwx>[:<fuente>]]
   rwx = read / write / execute
   fuente = cpu, smp, vram, oam, cgram, sa1, sfx, sgb
```

Ejemplos: `018D26:w:cpu` · `1D90-1DA0:w:cpu` · `0110-012E:w:cpu`

---

## PASO 0 — Arrancar el emulador

```powershell
$p = "C:\Users\gab3\AppData\Local\Programs\bsnes-plus\bsnes-accuracy.exe"
Start-Process $p -ArgumentList '--show-debugger','--break-immediately','R:\win\Smash Tennis (Europe).sfc'
```

Qué debería pasar:
- Se abre el emulador con el juego cargado
- Se abre la ventana del depurador
- **El juego queda PARADO** (por `--break-immediately`), no avanza

Si no ves la ventana del depurador: menú `Debug > Show debugger`.

---

## PASO 1 — Identificar el mapa de WRAM

Antes de capturar física, confirmar **para qué sirve cada variable**.
Esto es lo que el debugger nos va a decir y yo no puedo saberlo sin ejecutar.

En la ventana del depurador busca el panel de memoria (WRAM / RAM bank 0).
Direcciones de interés (de WRAM bank 0, se muestran como `1D94` sin el `$`):

| Dirección | Qué creo que es | Cómo confirmarlo |
|---|---|---|
| `$1D90`-`$1D9A` | parámetros origen de la pelota | breakpoint `w`, ver quién escribe |
| `$0110`-`$0116` | posición/estado de la pelota en juego | breakpoints `w` durante un saque |
| `$0106` | flag de dobles (74 accesos, el más usado) | — |
| `$0108`, `$010C` | flags (se pone a `$FFFF`) | — |
| `$0120`, `$0124` | 19-21 accesos, sin escritura → variables de solo lectura | — |
| `$1094` + índice Y | flags de golpe (decideFore/back) | breakpoint `w` al golpear |

---

## PASO 2 — Los cuatro breakpoints que necesito

En el diálogo de breakpoints del depurador, añade estos cuatro:

```
1D90-1DA0:w:cpu
0110-0116:w:cpu
0108:w:cpu
010C:w:cpu
```

`w` = para cuando se ESCRIBE. `cpu` = fuente CPU.

Luego quita el "break immediately" para dejar correr el juego.

---

## PASO 3 — Qué hacer en el juego

1. **Deja correr** hasta que aparezca la pantalla de selección de jugador
2. Elige **1 jugador**, **Modo Exhibition**, **1 set**
3. **Elige la pista**: clay / tierra batida primero (es la que más documentó el manual)
4. Llegamos a la pantalla de saque
5. **Aquí el juego va a parar en cada breakpoint.** Eso es lo que queremos.

---

## PASO 4 — Capturar: qué anotar

Cada vez que para en `1D90-1DA0:w:cpu`:
- Mira **la dirección del PC** → eso es la RUTINA que escribe. Anótala.
- Mira **el valor** que se está escribiendo en cada slot → anótalo

Cada vez que para en `0110-0116:w:cpu`:
- Mira el valor → es la posición/estado de la pelota en curso
- Si se repite el mismo patrón cada frame → es posición, no velocidad

Anotar como tabla:

| Slot | Dirección que escribe | Valor | En qué momento |
|---|---|---|---|
| $1D94 | $02XXXX | 0x____ | init |
| $1D96 | $02XXXX | 0x____ | init |
| $1D98 | $02XXXX | 0x____ | init |
| $1D9A | $02XXXX | 0x____ | init |

Repetir en clay / grass / hard court → tres juegos de parámetros.

---

## PASO 5 — Lo que hago yo con los datos

Con las direcciones que escriben y los valores, puedo:
1. Volver al ROM y desensamblar **esas rutinas concretas** (ahora sí, con punto de entrada real)
2. Entender la aritmética: si `$1D94 = 0x1234` y se usa con `MUL`, es un multiplicador 16.16
3. Reimplementar la física en Python con los valores exactos

---

## Notas prácticas

- **Si el emulador se cuelga**, mata el proceso:
  ```powershell
  Get-Process bsnes* -EA SilentlyContinue | ForEach-Object { $_.Kill() }
  ```
- **Para hacer una captura a la vez**: quita los breakpoints, captura, vuelve a ponerlos
- El depurador de bsnes-plus es una herramienta de homebrew; la documentación es escasa.
  Si algo del GUI no aparece como espero, lo resolvemos mirando el resultado, no la documentación.