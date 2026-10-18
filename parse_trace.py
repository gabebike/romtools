# -*- coding: utf-8 -*-
"""Parsea la traza --animtrace y imprime idx/lado/estado/px/pz por frame.

USO:  python parse_trace.py [f0=855] [f1=945]

Cada frame de render imprime dos lineas ANIM (idx=0 e idx=1, de lejos a
cerca), asi que el frame N = lineas ANIM[(N-1)*2 .. (N-1)*2+1].
"""
import re
import sys
from pathlib import Path

TRAZA = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\animtrace.txt")
PAT = re.compile(
    r"ANIM idx=(\d+) lado=(\w+) saque=(\S+) toss=(\S+) swing=([-\d.]+) "
    r"dive=([-\d.]+) caido=([-\d.]+) vel=([-\d.]+) est=(\d+) "
    r"px=([-\d.]+) pz=([-\d.]+) ball_y=([-\d.]+) ball_vy=([-\d.]+) "
    r"ball_x=([-\d.]+) ball_z=([-\d.]+) clk=(\S+)")


def main():
    f0 = int(sys.argv[1]) if len(sys.argv) > 1 else 855
    f1 = int(sys.argv[2]) if len(sys.argv) > 2 else 945
    lineas = TRAZA.read_text(encoding="utf-8-sig").splitlines()
    anim = [l for l in lineas if l.startswith("ANIM")]
    print("lineas ANIM:", len(anim), "-> ultimo frame:",
          len(anim) // 2)
    est_ant = None
    for i, l in enumerate(anim):
        frame = i // 2 + 1
        if not (f0 <= frame <= f1):
            continue
        m = PAT.search(l)
        if not m:
            print(frame, "SIN PARSE:", l[:120])
            continue
        (idx, lado, saque, toss, swing, dive, caido, vel, est,
         px, pz, by, bvy, bx, bz, clk) = m.groups()
        marca = ""
        if est != est_ant and idx == "0":
            marca = "   <<< ESTADO"
        if idx == "0":
            est_ant = est
        print("f%4d idx=%s %s est=%s pz=%+6s px=%+6s | ball z=%+7s y=%5s | %s%s"
              % (frame, idx, lado, est, pz, px, bz, by, clk[:40], marca))


if __name__ == "__main__":
    main()
