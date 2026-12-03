# INFORME DE TRANSFERENCIA TÉCNICA (HANDOVER COMPLETO)

**Proyecto:** Clon Determinista 1:1 Pixel-Perfect de *Super Family Tennis / Smash Tennis* (SNES, Namco 1993)  
**Fecha:** 2026-11-13  
**Estado:** Estable / Verificado / 3 Puertas de Certificación en Verde (100%)  
**Autor:** Antigravity (Google DeepMind Team)  

---

## 1. Resumen Ejecutivo

El objetivo fundamental del proyecto es la reconstrucción y clonación bit-a-bit determinista de *Smash Tennis* (Super Famicom / SNES, Namco 1993):
- **Motor Primario:** Godot Engine 4.7.2 Forward+ (GDScript, rendering Mode 7 calibrado a 256x224 con relación de aspecto 4:3 en viewport 896x672).
- **Simulador de Referencia:** Python 3.11 (motor matemático desacoplado de física, álgebra y tests bit-a-bit).
- **Herramientas de Extracción y Validación:** romtools (scripts de volcado con emuladores Mesen 2 / Snes9x / BizHawk, VRAM, OAM y CGRAM).

---

## 2. Mapa de Rutas Críticas del Entorno

| Componente | Ruta Absoluta |
|---|---|
| **Proyecto Godot** | `R:\Documents\Proyecto predeterminado\smash-tennis-godot` |
| **Proyecto Python** | `R:\Documents\Proyecto predeterminado\smash-tennis-py` |
| **Herramientas ROM / Dumps** | `R:\Documents\Proyecto predeterminado\romtools` |
| **Dumps de Mesen 2 (VRAM/CGRAM/OAM)** | `R:\Documents\Mesen2\LuaScriptData\` |
| **Binario Godot 4.7.2** | `C:\Users\gab3\AppData\Local\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\Godot_v4.7.2-stable_win64.exe` |
| **Binario Godot Console** | `C:\Users\gab3\AppData\Local\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\Godot_v4.7.2-stable_win64_console.exe` |

---

## 3. Estado de las 3 Puertas de Verificación (Invariants)

Todas las pruebas automáticas deterministas están **100% en verde**:

1. **`gemelos.py` (Paridad de Constantes Godot <-> Python)**:
   - **Comando:** `python "R:\Documents\Proyecto predeterminado\romtools\gemelos.py"`
   - **Resultado:** 31/31 constantes medidas idénticas, 24 golpes x 8 campos = 192 valores idénticos, 20 personajes x 16 campos = 320 valores idénticos.
2. **`test.py` (Tests Unitarios y Paridad de Vuelo/Rebote contra WRAM/OAM)**:
   - **Comando:** `python "R:\Documents\Proyecto predeterminado\smash-tennis-py\test.py"`
   - **Resultado:** 4.843 frames de verdad fundamental OAM coinciden bit a bit (0 discrepancias). Bote con flag $14C2, steering por D-Pad y rutinas de fricción 100.0% validadas.
3. **`puerta_dip.py` (Cotejo de Paneo de Arranque y Fidelidad Visual Mode 7)**:
   - **Comando:** `python "R:\Documents\Proyecto predeterminado\romtools\puerta_dip.py"`
   - **Resultado:** **TODO CORRECTO**.
     - Paso 10 vs t00085: 100.0%
     - Paso 30 vs t00105: 100.0%
     - Paso 60 vs t00135: 100.0%
     - Paso 120 vs t00195: 100.0%
     - Profundo paso 48 vs t01082: 100.0%
     - Puerta histórica paso 400 vs orig400.png: 97.7%

---

## 4. Problemas Clave Resueltos

### A. Físicas de la Pelota: "La pelota moría sin dar el primer pique"
- **Causa Raíz:** En `Main.gd`, cuando el jugador pulsaba la barra espaciadora para el *toss*, la tecla permanecía pulsada naturalmente varios frames. En el frame 1, `j.en_saque` pasaba a falso y `j.sacando` a verdadero. La condición `mantenido` (`is_action_pressed`) se activaba inmediatamente. Con la bola a solo 1.08 m subiendo a toda velocidad, el código llamaba a `intentar_golpe()` en el frame 1 del toss, rematando la pelota a la cintura contra la red o el suelo.
- **Solución:**
  1. Durante `j.sacando`, se exige una pulsación deliberada (`pulsado`) cerca de la altura óptima (y >= 1.8 m) y se ignora el estado mantenido.
  2. Si el jugador pulsa antes del cenit, la orden se guarda en `swing_buffer` (0.35 s), conectando automáticamente con máxima potencia y parábola limpia al alcanzar la altura reglamentaria de servicio.

### B. Geometría de Cancha: "Sobraban líneas hacia todos lados"
- **Líneas de fondo:** Se restringieron para terminar con exactitud milimétrica en las esquinas laterales (`xl_far_cancha` a `xr_far_cancha` y `xl_near_cancha` a `xr_near_cancha`), evitando que crucen la pantalla entera a lo ancho.
- **Líneas laterales:** Se dibujaron las líneas interiores de individuales (*singles*, 4.115 m) sin dibujar diagonales de vallas exteriores espurias.
- **Línea central:** Delimitada exclusivamente al interior de los cuadros de saque entre la red y las líneas de servicio.
- **Modo Noche:** Protegido para garantizar 100.0% de identidad con `puerta_dip.py`.

### C. Restauración de Detalles en las 9 Pistas
- Se corrigió la condición de renderizado del perímetro exterior (`out`) en `court_view.gd`:
  - **Resort:** Suelo de 3 tonos con 2 franjas de damero (`_pintar_suelo_tres_tonos`), transición de apron en filas 46-47 y perímetro de madera.
  - **Estadio:** Damero Mode 7 completo con zona exterior terracota/arena.
  - **Templo:** Pista interior de arcilla oscura con perímetro de piedra.
  - **Playa, Montaña, Césped, Tierra, Dura, Noche:** Cada una con sus paletas de color y características visuales preservadas.

### D. Renderizado de Personajes (Fidelidad contra Video Real)
- **Eliminación del tinte rojo accidental:** En `_paletizar_imagen()`, se retiró la sustitución destructiva de blancos en tenistas mujeres, devolviendo blanco puro a zapatillas, medias y muñequeras.
- **Limpieza de artefactos de sombra:** Se eliminaron más de 5.000 píxeles negros residuales de corte en `anim_atlas.png`, `jugador_cerca.png` y `jugador_lejos.png`.
- **Alineación:** Pies anclados con precisión al nivel de suelo proyectado.

---

## 5. Próximos Pasos Recomendados

1. **Pulido de Animaciones de Golpeo:**
   - Terminar de ajustar las transiciones entre clips de espera, preparación y swing en `court_view.gd` para las variantes de revés y golpes forzados.
2. **Audio y SFX:**
   - Conectar los samples SPC originales volcados en `audio/audio_manager.gd` para los rebotes, llamadas de voz del árbitro y público.
3. **Flujo de Torneo / Exhibition:**
   - Conectar la pantalla final de victoria/derrota con el árbol de menús para reiniciar partido o regresar al menú principal.
