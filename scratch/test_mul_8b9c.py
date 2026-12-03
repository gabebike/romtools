def mul_snes_8b9c(factor_u8: int, v_s16: int) -> int:
    # 1. Valor absoluto
    es_neg = (v_s16 < 0)
    abs_v = (-v_s16) if es_neg else v_s16
    abs_v &= 0xFFFF
    
    v_lo = abs_v & 0xFF
    v_hi = (abs_v >> 8) & 0xFF
    
    # 2. Producto A = factor * v_lo (16-bit)
    prod_a = factor_u8 * v_lo
    p34 = prod_a & 0xFFFF
    
    # 3. Producto B = factor * v_hi (16-bit)
    prod_b = factor_u8 * v_hi
    
    # 4. Suma: $35 = ($34 >> 8) + (prod_b & 0xFF)
    val35 = (p34 >> 8) + (prod_b & 0xFF)
    carry = (val35 >> 8)
    val35 &= 0xFF
    
    val36 = carry + ((prod_b >> 8) & 0xFF)
    val36 &= 0xFF
    
    res_u16 = val35 | (val36 << 8)
    
    # 5. Signo en complemento a dos si v original era negativo
    if es_neg:
        res_u16 = (-res_u16) & 0xFFFF
        # Convertir a s16
        res_s16 = res_u16 if res_u16 < 0x8000 else res_u16 - 0x10000
        return res_s16
    else:
        res_s16 = res_u16 if res_u16 < 0x8000 else res_u16 - 0x10000
        return res_s16

casos = [
    (207, -116, -94),
    (207, +972, +785),
    (207, -121, -98),
    (207, +526, +425),
    (207, -350, -284),
    (207, -889, -719),
    (179, +587, +411),
    (179, +563, +394),
    (179, +832, +582),
]

for f, v_in, exp in casos:
    calc = mul_snes_8b9c(f, v_in)
    print(f"mul_snes({f}, {v_in:+5d}) = {calc:+5d} | exp = {exp:+5d} | {'OK' if calc == exp else 'DIFF'}")
