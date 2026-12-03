import sys
sys.stdout.reconfigure(encoding='utf-8')

with open(r'R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv', 'r') as f:
    header = f.readline().strip()
    print(header)
    for l in f:
        parts = l.strip().split(',')
        fr = int(parts[0])
        if 2644 <= fr <= 2675:
            bx = int(parts[1]) + int(parts[2]) / 256.0
            by = int(parts[3]) + int(parts[4]) / 256.0
            bz = int(parts[5]) + int(parts[6]) / 256.0
            vx, vy, vz = int(parts[7]), int(parts[8]), int(parts[9])
            print(f"{fr:5d} | Pos=({bx:7.2f}, {by:7.2f}, {bz:7.2f}) | Vel=({vx:+5d}, {vy:+5d}, {vz:+5d}) | OAM=({parts[14]},{parts[15]},${int(parts[16]):02X})")
