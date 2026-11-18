# -*- coding: utf-8 -*-
# fuerza_llam_diff.py - Dif de la fase 1 del force-probe de llamadas.
#
# Compara el WRAM de un momento con llamada activa (act_e1_a1_f1875.bin,
# texto FINAL SET en pantalla) contra dos snapshots sin llamada
# (idle_base_f120.bin al arranque e idle_e1_f1949.bin al terminar la
# llamada).  Candidatos = bytes donde las dos idle COINCIDEN pero el
# activo difiere: asi el churn de jugadores/pelota (que cambia entre
# las dos idle) queda fuera.  Sale la lista de addrs con valores
# base/activo/idle para barerlos en la fase 2.
from pathlib import Path

D = Path(r"R:\Documents\Mesen2\LuaScriptData\fuerza_llam1")


def cargar(nom):
    b = (D / nom).read_bytes()
    assert len(b) == 131072, (nom, len(b))
    return b


def main():
    base = cargar("idle_base_f120.bin")
    a1 = cargar("act_e1_a1_f1875.bin")
    a2 = cargar("act_e1_a2_f1935.bin")
    fin = cargar("idle_e1_f1949.bin")
    cands = []
    for i in range(131072):
        if base[i] == fin[i] and a1[i] != base[i]:
            cands.append(i)
    print("candidatos: %d bytes" % len(cands))
    print("addr   hex    base act  a2   idle")
    for i in cands:
        print("$%04X  %04X   %3d  %3d  %3d  %3d" % (i, i, base[i], a1[i],
                                                   a2[i], fin[i]))
    # barrio tipico de estado: banks $7E:0000-3FFF
    bajos = [i for i in cands if i < 0x4000]
    print("en $0000..$3FFF: %d" % len(bajos))


if __name__ == "__main__":
    main()
