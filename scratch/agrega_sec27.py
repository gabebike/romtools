import sys
sys.stdout.reconfigure(encoding='utf-8')

nueva_seccion = """
---

## 27. FÍSICA DETERMINISTA DEL REBOTE EN SUELO Y FRICCIÓN POR SUPERFICIE ($01:996A / $01:9360)

### 27.1 Opcodes y flujo del rebote en SNES
Cuando la pelota impacta el suelo ($Z \le 0$):
1. **Clampeo de altura:** Se anulan los subpíxeles y píxeles enteros ($Z = 0$, STZ `$1432`/`$1433`).
2. **Inversión y restitución vertical:**
   - La velocidad vertical se invierte en complemento a dos ($V_z = -V_z$).
   - Se carga el coeficiente de restitución vertical de la superficie activa desde `$0168`.
   - Se ejecuta `$80:8B65` (multiplicación hardware SNES $16 \times 8 \gg 8$).
   - Fórmula determinista de rebote vertical:
     $$V_{z, \text{rebote}} = \left\lfloor \frac{|V_{z, \text{impacto}}| \times \text{REST\_V}}{256} \right\rfloor$$
3. **Fricción horizontal tangencial:**
   - Se carga el coeficiente de fricción horizontal de la superficie desde `$0166`.
   - Se ejecuta `$80:8B9C` sobre $V_x$ y $V_y$.
   - Debido a la propagación del borrow en el complemento a dos con residuo fraccionario, la operación equivale exactamente a la división entera con suelo (floor division):
     $$V_{x, \text{rebote}} = \left\lfloor \frac{V_x \times \text{FRIC\_H}}{256} \right\rfloor$$
     $$V_{y, \text{rebote}} = \left\lfloor \frac{V_y \times \text{FRIC\_H}}{256} \right\rfloor$$

### 27.2 Coeficientes exactos por superficie extraídos de ROM
Extraídos de las rutinas de inicialización de pista en banco 01 de la ROM:

| Pista / Superficie | Offset ROM | FRIC_H (Hex / Dec) | FRIC_H Factor | REST_V (Hex / Dec) | REST_V Factor |
|---|---|---|---|---|---|
| **Namco Grass (Césped)** | `$01:4477` | `$CF` (207) | $207/256 \approx 0.8086$ | `$B3` (179) | $179/256 \approx 0.6992$ |
| **Namco Clay (Tierra)** | `$01:4568` | `$D4` (212) | $212/256 \approx 0.8281$ | `$A6` (166) | $166/256 \approx 0.6484$ |
| **Namco Hard (Dura)** | `$01:4617` | `$CC` (204) | $204/256 \approx 0.7969$ | `$AB` (171) | $171/256 \approx 0.6680$ |
| **Resort / Playa** | `$01:46D7` | `$B3` (179) | $179/256 \approx 0.6992$ | `$80` (128) | $128/256 = 0.5000$ |

### 27.3 Verificación de paridad contra WRAM (1200 frames de rally)
Verificado en `test_paridad_emulador.py` contra los botes reales de `wram.bin`:
- F2756: $V_x: -116 \to -94$ (Error: 0), $V_y: +972 \to +785$ (Error: 0), $V_z: -588 \to +411$ (Error: 0).
- F2856: $V_x: -121 \to -98$ (Error: 0), $V_y: +526 \to +425$ (Error: 0), $V_z: -564 \to +394$ (Error: 0).
- F2899: $V_x: -350 \to -284$ (Error: 0), $V_y: -889 \to -719$ (Error: 0), $V_z: -833 \to +582$ (Error: 0).
- F2938: $V_x: +284 \to +229$ (Error: 0), $V_y: +597 \to +482$ (Error: 0), $V_z: -515 \to +360$ (Error: 0).
- F2992: $V_x: +179 \to +144$ (Error: 0), $V_y: -541 \to -438$ (Error: 0), $V_z: -706 \to +493$ (Error: 0).
- F3041: $V_x: -910 \to -736$ (Error: 0), $V_y: +682 \to +551$ (Error: 0), $V_z: -545 \to +381$ (Error: 0).
- F3169: $V_x: +459 \to +371$ (Error: 0), $V_y: -695 \to -562$ (Error: 0), $V_z: -588 \to +411$ (Error: 0).
- F3252: $V_x: -806 \to -652$ (Error: 0), $V_y: -492 \to -398$ (Error: 0), $V_z: -535 \to +374$ (Error: 0).

Paridad bit a bit: **100.0% (Error tolerado = 0)**.
"""

with open(r"R:\Documents\Proyecto predeterminado\romtools\HALLAZGOS.md", "a", encoding="utf-8") as f:
    f.write(nueva_seccion)
print("HALLAZGOS.md actualizado con Sección 27.")
