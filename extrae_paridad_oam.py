"""
extrae_paridad_oam.py - Extrae la traza de OAM real del emulador para los tests de paridad.
"""
from pathlib import Path
import csv

TRAZA_TXT = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_pelota\traza.txt")
SALIDA_CSV = Path(r"R:\Documents\Proyecto predeterminado\romtools\paridad_oam_real.csv")

def extraer():
    if not TRAZA_TXT.exists():
        print(f"No existe {TRAZA_TXT}")
        return

    frames = {}
    with open(TRAZA_TXT, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            p = line.split()
            if len(p) >= 4:
                fr = int(p[0])
                addr = p[2]
                val = int(p[3], 16)
                if fr not in frames:
                    frames[fr] = {}
                frames[fr][addr] = val

    rally_frames = [fr for fr in sorted(frames.keys()) if "8105A0" in frames[fr]]
    print(f"Total frames con pelota activa: {len(rally_frames)}")

    with open(SALIDA_CSV, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["frame", "ball_x", "ball_y_screen", "ball_tile", "shadow_x", "shadow_y_ground", "ball_z_altura"])
        for fr in rally_frames:
            bx = frames[fr].get("8105A0")
            by = frames[fr].get("8105A1")
            bt = frames[fr].get("8105A2")
            sx = frames[fr].get("8105A4")
            sy = frames[fr].get("8105A5")
            z = sy - by if sy is not None and by is not None else 0
            writer.writerow([fr, bx, by, hex(bt) if bt is not None else "0", sx, sy, z])

    print(f"Guardado {SALIDA_CSV} con {len(rally_frames)} frames de verdad fundamental.")

if __name__ == "__main__":
    extraer()
