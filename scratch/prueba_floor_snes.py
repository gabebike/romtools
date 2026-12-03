casos = [
    (2756, -116, +972, -588,  -94, +785, +411),
    (2856, -121, +526, -564,  -98, +425, +394),
    (2899, -350, -889, -833, -284, -719, +582),
    (2938, +284, +597, -515, +229, +482, +360),
    (2992, +179, -541, -706, +144, -438, +493),
    (3041, -910, +682, -545, -736, +551, +381),
    (3169, +459, -695, -588, +371, -562, +411),
    (3252, -806, -492, -535, -652, -398, +374),
]

FRIC_H = 207
REST_V = 179

print("Frame | Vx_sim | Vx_exp | Vy_sim | Vy_exp | Vz_sim | Vz_exp | Estado")
print("-" * 65)

fallos = 0
for fr, vx_in, vy_in, vz_in, exp_vx, exp_vy, exp_vz in casos:
    sim_vx = (vx_in * FRIC_H) // 256
    sim_vy = (vy_in * FRIC_H) // 256
    sim_vz = (abs(vz_in) * REST_V) // 256
    
    ok = (sim_vx == exp_vx) and (sim_vy == exp_vy) and (sim_vz == exp_vz)
    if not ok:
        fallos += 1
    print(f"{fr:5d} | {sim_vx:+6d} | {exp_vx:+6d} | {sim_vy:+6d} | {exp_vy:+6d} | {sim_vz:+6d} | {exp_vz:+6d} | {'OK (BIT A BIT)' if ok else 'DIFF'}")

print("-" * 65)
print(f"Total fallos: {fallos}")
