import sys
sys.stdout.reconfigure(encoding='utf-8')

nueva_seccion = """
---

## 28. APUNTADO CON CRUCETA (D-PAD STEERING) Y DIVISIÓN HARDWARE ($81:B1D3 / $80:8D0D / $01:B247)

### 28.1 Tabla de desvío horizontal por D-Pad ($01:B247)
Durante la ventana de preparación del swing, la dirección de la cruceta indexa la tabla `$01:B247` compuesta por 12 palabras de 16 bits con signo:
$$\\Delta X_{\\text{steer}} = [+30, +23, +17, +12, +8, +4, +1, 0, 0, -1, -4, -8] \\text{ px}$$

Este valor se suma o resta al objetivo base $X_{\\text{dest}}$ en la pista contraria:
$$X_{\\text{target}} = X_{\\text{base}} \\pm \\Delta X_{\\text{steer}}$$

### 28.2 División hardware de 16 bits ($80:8D0D)
El motor no calcula senos ni cosenos trigonométricos continuos; calcula la distancia requerida en punto fijo 8.8 y divide por el tiempo de vuelo estimado $T$ (en frames) utilizando la unidad de división hardware del chip 65816 de la SNES:
1. Dividendo en `$4204`: $\\Delta X = (X_{\\text{target}} - X_{\\text{actual}}) \\ll 8$ (16 bits)
2. Divisor en `$4206`: $T$ (8 bits)
3. Tras 16 ciclos de espera (3 NOPs), el cociente entero se lee en `$4214`:
   $$V_x = \\left\\lfloor \\frac{(X_{\\text{target}} - X_{\\text{actual}}) \\times 256}{T} \\right\\rfloor$$
   $$V_y = \\left\\lfloor \\frac{(Y_{\\text{target}} - Y_{\\text{actual}}) \\times 256}{T} \\right\\rfloor$$

### 28.3 Tablas de modulación por profundidad ($01:B277 y $01:B2A7)
- **`$01:B277`:** Vector de 24 palabras modulando la velocidad horizontal en decrementos de 32 unidades de punto fijo (`0x2000`, `0x1FE0`, `0x1FC0`, ...).
- **`$01:B2A7`:** Vector de 24 palabras modulando la aceleración vertical según la coordenada $Y$ del impacto del tenista (`0x4040` a `0x5F5E`).

### 28.4 Verificación de paridad
Incorporado en `test_paridad_emulador.py` y verificado en la Sección 10 de `test.py`:
- Índices 0, 1, 6, 7 y 11 del D-Pad con desvíos $+30, +23, +1, 0, -8\\text{ px}$.
- Paridad matemática contra división hardware SNES: **100.0% (Error = 0 bit a bit)**.
"""

with open(r"R:\Documents\Proyecto predeterminado\romtools\HALLAZGOS.md", "a", encoding="utf-8") as f:
    f.write(nueva_seccion)
print("HALLAZGOS.md actualizado con Sección 28.")
