import csv

def main():
    with open(r'R:\Documents\Proyecto predeterminado\romtools\paridad_oam_real.csv') as f:
        rows = list(csv.DictReader(f))

    vuelo = []
    for r in rows:
        fr = int(r['frame'])
        if 2685 <= fr <= 2715:
            vuelo.append({
                'frame': fr,
                'x': int(r['ball_x']),
                'y_scr': int(r['ball_y_screen']),
                'y_gnd': int(r['shadow_y_ground']),
                'z': int(r['ball_z_altura']),
                'tile': r['ball_tile']
            })

    print(f"Analizando vuelo de {len(vuelo)} frames:")
    print("Frame | X  (dx) | Y_gnd (dy) | Z  (dz, d2z) | Y_scr | Tile")
    prev = None
    prev_dz = None
    for v in vuelo:
        dx = v['x'] - prev['x'] if prev else 0
        dy = v['y_gnd'] - prev['y_gnd'] if prev else 0
        dz = v['z'] - prev['z'] if prev else 0
        d2z = dz - prev_dz if prev_dz is not None else 0
        print(f"{v['frame']:5d} | {v['x']:3d} ({dx:+2d}) | {v['y_gnd']:5d} ({dy:+2d}) | {v['z']:2d} ({dz:+2d}, {d2z:+2d}) | {v['y_scr']:5d} | {v['tile']}")
        prev = v
        prev_dz = dz

if __name__ == '__main__':
    main()
