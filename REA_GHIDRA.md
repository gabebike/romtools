# REA + Ghidra para Smash Tennis (SNES)

Estado: **medido el 14 nov 2026**. Este documento dice lo que se probó, lo que
funciona y lo que no, con números, para que nadie vuelva a recorrer el camino
largo.

Resumen en una línea: **REA no puede abrir un `.sfc`**, así que la vía real es
Ghidra 12.1.4 + la extensión `ghidra-snes` en modo headless, con desensamblado
propio porque el análisis automático de Ghidra aborta en esta ROM.

---

## 1. REA: qué es y qué se midió con la ROM

REA (`rea-agents` 6.4.0, servidor MCP `rea`) está conectado y su proveedor
Ghidra figura como *available* (`binary_session` lo reporta así). Pero **no
acepta la ROM**:

```
open_binary("R:\win\Smash Tennis (Europe).sfc", provider_id="ghidra")
→ error target_unavailable
  "Cannot open artifact: unsupported binary format."
  reason: "unsupported binary format"
```

Formatos que declara soportar: ELF, PE, Mach-O, DOS MZ/COM, ZIP/IPA/APK/MSIX/
AppX, ASAR, DMG/PKG, plist, JavaScript y source map. **No hay 65816 ni SNES.**
Un `.sfc` no tiene cabecera que REA reconozca, así que ni siquiera llega a
Ghidra: la puerta de formato lo corta antes.

Conclusión honesta: REA **no sirve como vía de entrada** para esta ROM. Sirve
para binarios nativos, apps Electron/JS y paquetes, que no es el caso. En
`HALLAZGOS.md` §16 quedó registrado el intento con un ZIP contenedor: eso solo
da evidencia de identidad (hashes), no desensamblado.

---

## 2. Lo que hay instalado (verificado)

| pieza | valor |
|---|---|
| Ghidra | `C:\herramientas\ghidra_12.1.4_PUBLIC` (variable `GHIDRA_INSTALL_DIR`) |
| Extensión | `Ghidra\Extensions\ghidra-snes` v12.0.4 |
| Lenguaje | `65816:LE:24:snes` (espacio de 24 bits del CPU) |
| JDK | Temurin 21.0.12.1 |
| Loader | `ghidra_snes.loader.SnesRomLoader` (clase `ghidra_snes.loader.SnesRomLoader`) |

El loader detecta LoROM/HiROM por score de cabecera y mapea la ROM al espacio
del CPU: LoROM en `80–FF:8000–FFFF` (más el espejo `00:8000–FFFF`), WRAM en
`7E–7F:0000–FFFF` y los registros MMIO. Lo que informa al importar:

```
SNES ROM Loader: mode=LoROM source=INTERNAL_HEADER romOffset=0x0 romSize=0x100000
Using Language/Compiler: 65816:LE:24:snes:default
```

Los bloques ROM ya vienen con `x=true` (ejecutables), así que **no hace falta
marcar permisos**.

**Las direcciones de Ghidra son las mismas que las de las sondas de Mesen**:
`$81:88A1` se ve como `8188a1`.

---

## 3. Los dos escollos medidos

### 3.1 El análisis automático aborta (y no se puede apagar por opciones)

Con `-import` + análisis estándar:

```
ERROR caught exception (ConstantPropagationAnalyzer)
  ghidra.util.exception.AssertException: Not a valid Address on instruction at 808078
```

Es el `SymbolicPropogator` del 65816 tropezando con una dirección del espacio
de 24 bits. Se intentó desactivarlo por la vía normal, listando las opciones de
`Program.ANALYSIS_PROPERTIES`:

```
opcion: Constant Propagation: existia=false
```

**La opción no existe**: ese analizador es prototipo y no registra opciones, así
que no se puede apagar. Desactivar `Decompiler Switch Analysis`, `Call
Convention ID` y `Stack` (esas sí existen) no evita el aborto.

Solución adoptada: **`-noanalysis`** y desensamblado propio (§4). El
`Disassembler` de Ghidra **sí funciona** sobre esta ROM; lo que falla es el
analizador de propagación, no el desensamblador. Medido: desde los 4 vectores
reales salieron 425 instrucciones en la primera corrida, sin errores.

### 3.2 `analyzeHeadless.bat` se rompe con rutas con espacios

`analyzeHeadless.bat` parte los argumentos por espacios. Con
`R:\Documents\Proyecto predeterminado\...` el `.sfc` queda como token suelto:

```
analyzeHeadless.bat : No se esperaba .sfc en este momento.
```

Por eso el proyecto, la copia de la ROM, las semillas y la salida temporal viven
en `%LOCALAPPDATA%\ghidra_smash` (ruta sin espacios). Al final los CSV se copian
a `romtools\ghidra\salida\`, que es lo que leen las herramientas del repo.

---

## 4. La cadena implementada

```
romtools\ghidra\importar.ps1
   ├─ copia la ROM a %LOCALAPPDATA%\ghidra_smash\rom\smash_eu.sfc
   ├─ copia semillas.txt a %LOCALAPPDATA%\ghidra_smash\semillas.txt
   ├─ analyzeHeadless + SnesRomLoader -noanalysis
   ├─ DesensamblarSnes.java <semillas>   (postScript 1)
   └─ ExportarSnes.java <salida>         (postScript 2)
        └─ funciones.csv, simbolos.csv, llamadas.csv, cadenas.csv, resumen.txt
             └─ se copian a romtools\ghidra\salida\
```

Resultado de la corrida completa (14 nov 2026):

```
funciones sembradas por vectores :   4   (80:8000, 80:81E0, 80:8276, 80:82C5)
funciones nuevas por semillas    :  18
pasada 0                         : 148 funciones nuevas (216 referencias)
pasada 1                         : sin destinos nuevos
total funciones                  : 165
total instrucciones              : 2062
exportado                        : 165 funciones, 338 simbolos, 47 llamadas
```

### 4.1 Cómo desensambla (`DesensamblarSnes.java`)

Descenso recursivo desde raíces reales, no barrido ciego:

1. **Los 10 vectores del 65816** (`00:FFE4..00:FFFF`, espejo de la cabecera
   LoROM). En esta ROM:

   | vector | valor | destino |
   |---|---|---|
   | COP / BRK / ABORT (nativos) | `81E0` | `80:81E0` |
   | NMI (nativo) | `8276` | `80:8276` |
   | IRQ (nativo) | `82C5` | `80:82C5` |
   | COP / ABORT (emulación) | `81E0` | `80:81E0` |
   | NMI (emulación) | `8276` | `80:8276` |
   | **RESET** | **`8000`** | **`80:8000` = fichero `0x0000`** |
   | IRQ/BRK (emulación) | `82C5` | `80:82C5` |

   Que el RESET apunte a `80:8000` (fichero `0x0000`) es correcto: ahí empieza
   `18 FB E2 20 C2 10 4B AB F4 00 00 2B A9 01 8D 0D 42 …`
   (CLC / XCE / SEP #$20 / REP #$10 / PHK / PLB / PEA $0000 / PLD / LDA #$01 /
   STA $420D …), que es el arranque estándar de un juego de SNES.

2. **Semillas medidas con Mesen** (`romtools\ghidra\semillas.txt`): las
   direcciones que las sondas ya identificaron (`81:88A1` empaquetador,
   `81:92A2` integración 3D, `81:B439` impulso, `80:8B0C` PRNG, `81:996A`
   rebote…). Cada una se desensambla y se marca como función si se puede.

3. **Pasadas siguiendo llamadas y saltos**: cada destino de `JSR`/`JSL`/`JMP`
   que todavía no sea entrada de función se define como función y se
   desensambla. Se repite hasta que no aparecen destinos nuevos (tope: 8
   pasadas). Los destinos que no se pueden definir (porque caen dentro de otra
   función) se recuerdan para no reintentarlos en cada pasada.

### 4.2 Uso

```powershell
$env:GHIDRA_INSTALL_DIR = "C:\herramientas\ghidra_12.1.4_PUBLIC"
powershell -ExecutionPolicy Bypass -File "R:\Documents\Proyecto predeterminado\romtools\ghidra\importar.ps1"
# forzar reimportación desde cero:
powershell ... -File importar.ps1 -Reimportar
```

Salidas en `romtools\ghidra\salida\`:

| archivo | columnas |
|---|---|
| `funciones.csv` | `entrada,nombre,tamano,convencion` |
| `simbolos.csv` | `direccion,nombre,tipo,espacio` |
| `llamadas.csv` | `desde,hasta` (grafo de llamadas, deduplicado) |
| `cadenas.csv` | `direccion,texto` |
| `resumen.txt` | lenguaje, bloques, conteos |
| `importar.log` | salida completa de Ghidra + tiempo |

Además hay dos scripts de diagnóstico que **no** corren en la cadena, pero
quedan como evidencia de las mediciones:

| script | para qué |
|---|---|
| `PrepararSnes.java` | imprime bloques y opciones de análisis (sirvió para ver que `Constant Propagation` no existe como opción) |
| `DiagnosticoSnes.java` | verifica que el `Disassembler` crea instrucciones y muestra los mensajes de error (sirvió para separar "falla el análisis" de "falla el desensamblador") |

### 4.3 Consultas

```powershell
python romtools\ghidra\que.py 819239          # ficha: tamaño, quién la llama, a quién llama
python romtools\ghidra\que.py --llama 819239  # quién llama
python romtools\ghidra\que.py --desde 819239  # a quién llama
python romtools\ghidra\que.py --busca gravedad
python romtools\ghidra\que.py --cerca 8188A1  # funciones a ±32 bytes
```

### 4.4 Comprobación (puerta)
```powershell
python romtools\ghidra\comprobar.py
```

Coteja 16 direcciones ya medidas con Mesen contra el desensamblado y distingue
dos niveles, y la diferencia importa:

* **funcion**: la dirección es entrada de función (destino de `JSR`/`JSL` o
  vector).
* **codigo**: la dirección cae dentro de una función desensamblada, pero no es
  su entrada (es una instrucción del medio).
* **AUSENTE**: no está cubierta. Solo esto es fallo.

Ejemplo real: `8192EB` ("escritura de la altura") no es entrada de función,
cae dentro de `FUN_8192a9`; `81B46F` ("escritura de la gravedad del golpe")
cae dentro de `FUN_81b466`. Exigirles "ser función" sería pedirle al
desensamblador algo que no es cierto.

### 4.5 Lo que ya se verificó con esto

`81:9239` reproduce exactamente §25.3 (gravedad `$1426 -= $0126`, recarga
desde `$012A`, `JSR $9496`, `DEC $14BC`, `DEC $DA`) y además muestra, después
de la integración, una **tabla de 4 factores de escala horizontal** elegida por
`$142F` (`0xCC/0xD9/0xE6/0xF3` = 0,797/0,848/0,898/0,949) que se aplica dentro
de `80:8B9C` con el multiplicador por hardware (`$4202`/`$4203`), y que se
saltea cuando `$142F >= 0x140`. Está documentado en `HALLAZGOS.md` §34.5.

Ojo: **los tamaños de función que da el descenso recursivo son cotas
inferiores**. A `80:8B9C` Ghidra le asigna 11 bytes porque el flujo se corta en
un `BPL`, pero la rutina sigue por caída al menos hasta `808BC6`.

---

## 5. Qué aporta y qué no

Aporta:

* Disassembly 65816 con etiquetas, xrefs y grafo de llamadas, **en el mismo
  espacio de direcciones que las sondas de Mesen**.
* Poder preguntar "quién llama a `$81:9239`" sin escribir otra sonda.
* Nombres automáticos para rutinas nuevas y detección de tablas de datos.
* Un mapa estable (`funciones.csv`) para citar en `HALLAZGOS.md`.

No aporta:

* **No hay descompilador para 65816** en Ghidra: se obtiene ensamblador y
  grafo, no pseudocódigo C. Cualquier afirmación sobre "el código C del juego"
  sería inventada.
* No reemplaza a Mesen: la física real (valores de `$0126`, `$1433`, etc.) se
  mide en ejecución. Ghidra dice *qué* hace una rutina; Mesen dice *cuánto*
  vale en un frame concreto.
* El desensamblado es **recursivo desde semillas**, no exhaustivo: hay código
  al que solo se llega por punteros en tablas (indirectos), y eso queda sin
  descubrir hasta que se siembre esa dirección a mano.

---

## 6. Regla de direcciones

Para pasar de una dirección de Ghidra a offset de fichero (LoROM):

```
offset = ((banco & 0x7F) << 15) | (direccion & 0x7FFF)
```

Es la misma fórmula que usa `romtools\snes.py`, así que los CSV de Ghidra y los
desensamblados de `des_rango.py` se pueden cruzar sin traducción. Ejemplos de
esta ROM: `81:88A1 → 0x88A1`, `80:8000 → 0x0000`, `81:996A → 0x996A`.

---

## 7. Reproducir en otra máquina

1. Instalar Ghidra 12.x y JDK 21.
2. Copiar `ghidra-snes` a `Ghidra\Extensions\ghidra-snes` (o instalarla desde
   *File → Install Extensions*).
3. `GHIDRA_INSTALL_DIR` apuntando a la instalación.
4. Correr `importar.ps1`.

REA no hace falta para nada de esto; si se quiere igual, se registra como
servidor MCP y se usa para binarios nativos/JS, no para la ROM.
