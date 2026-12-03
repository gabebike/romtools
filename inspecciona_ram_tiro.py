"""
inspecciona_ram_tiro.py - Decodifica WRAM frame a frame en 16 y 24 bits.
"""
from pathlib import Path
import re

CAMBIOS = Path(r"R:\Documents\Mesen2\LuaScriptData\todo\cambios.txt")

def main():
    tiro = {}
    with open(CAMBIOS, "r") as f:
        for line in f:
            if not line.startswith("F"):
                continue
            parts = line.strip().split()
            fr = int(parts[0][1:])
            if 2680 <= fr <= 2715:
                vals = {}
                for tok in parts[2:]:
                    if "=" in tok:
                        a, v = tok.split("=")
                        vals[int(a, 16)] = int(v, 16)
                tiro[fr] = vals

    print(f"Frames encontrados en cambios.txt: {sorted(tiro.keys())}")
    print("Frame | Vz (16b) | X (24b)   | Y (24b)   | Z (24b)   | OAM Ball (X,Y) | OAM Shadow (X,Y)")
    print("-" * 85)

    for fr in sorted(tiro.keys()):
        m = tiro[fr]
        # Vz: $1426 (low), $1427 (high), $1428 (sign/carry)
        vz_l = m.get(0x1426, None)
        vz_h = m.get(0x1427, 0)
        vz = None
        if vz_l is not None:
            raw_vz = vz_l | (vz_h << 8)
            vz = raw_vz if raw_vz < 0x8000 else raw_vz - 0x10000

        # X: $142A (frac), $142B (int), $142C (high)
        x_f = m.get(0x142A, None)
        x_i = m.get(0x142B, None)

        # Y: $142E (frac), $142F (int)
        y_f = m.get(0x142E, None)
        y_i = m.get(0x142F, None)

        # Z: $1432 (frac), $1433 (int)
        z_f = m.get(0x1432, None)
        z_i = m.get(0x1433, None)

        # OAM
        obx = m.get(0x05A0, None)
        oby = m.get(0x05A1, None)
        osx = m.get(0x05A4, None)
        osy = m.get(0x05A5, None)

        vz_str = f"{vz:6d}" if vz is not None else "  --- "
        x_str = f"({x_i:3d}.{x_f:02X})" if x_i is not None and x_f is not None else "  ---  "
        y_str = f"({y_i:3d}.{y_f:02X})" if y_i is not None and y_f is not None else "  ---  "
        z_str = f"({z_i:3d}.{z_f:02X})" if z_i is not None and z_f is not None else "  ---  "
        ob_str = f"({obx:3d},{oby:3d})" if obx is not None else " --- "
        os_str = f"({osx:3d},{osy:3d})" if osx is not None else " --- "

        print(f"{fr:5d} | {vz_str} | {x_str:9s} | {y_str:9s} | {z_str:9s} | {ob_str:14s} | {os_str:16s}")

if __name__ == "__main__":
    main()
