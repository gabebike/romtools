# Emulador exacto de $80:8B65 (16-bit x 8-bit >> 8)
def mul_8b65(factor_u8: int, v_u16: int) -> int:
    v_lo = v_u16 & 0xFF
    v_hi = (v_u16 >> 8) & 0xFF
    
    prod_a = factor_u8 * v_lo       # hardware 4216 (16-bit)
    prod_b = factor_u8 * v_hi       # hardware 4216 (16-bit)
    
    # En 8B65:
    # A5 35 (byte alto de prod_a, o sea prod_a >> 8)
    # CLC; ADC prod_b_lo
    res_lo = (prod_a >> 8) + (prod_b & 0xFF)
    carry = (res_lo >> 8)
    res_lo &= 0xFF
    
    res_hi = carry + (prod_b >> 8)
    res_hi &= 0xFF
    
    return res_lo | (res_hi << 8)

# Probemos con vz = 588
print("mul_8b65(179, 588) =", mul_8b65(179, 588))
# Probemos con vz = 587
print("mul_8b65(179, 587) =", mul_8b65(179, 587))
