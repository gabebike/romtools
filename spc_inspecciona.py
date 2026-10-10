#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mira dentro de un .spc: registros del SPC700, estado del DSP y que hace el driver.

POR QUE EXISTE ESTE FICHERO
===========================
De los 30 .spc que vuelco spc_saca.lua, spc-converter convirtio 6 y dio
"SPC emulation error" en 24. Esa cadena sale de un unico sitio en el emulador
(blargg/snes_spc, snes_spc/SPC_CPU.h, opcode 0xEF/0xF0):

    case 0xEF: // STOP/SLEEP
        SUSPICIOUS_OPCODE( "STOP/SLEEP" );
        m.cpu_error = "SPC emulation error";

O sea: al reproducir, el SPC700 llego a un STOP o un SLEEP. Eso o es que el
driver esta durmiendo (musica parada) o que el estado no es reproducible. Para
separar una cosa de la otra hace falta mirar DENTRO del fichero, y no suponer:

  * FLG (DSP 0x6C): bit 6 = MUTE. Si esta a 1, el juego habia bajado el volumen.
  * KON (0x4C): que voces estan sonando. Si es 0, no hay nada sonando.
  * MVOLL/MVOLR (0x0C/0x1C): volumen maestro que escribio el driver.
  * PC: si el byte que hay en la PC es 0xEF/0xF0, el driver estaba ya parado.
  * CONTROL ($F1): bit 7 = IPL ROM mapeada, que cambia que se ejecuta en $FFC0+.

QUE IMPRIME
===========
Por cada .spc: cabecera, registros del CPU, un desglose del DSP global, las
voces con volumen/pitch no nulos, y el byte que espera encontrar en la PC.
Al final, un resumen que separa "silencio del juego" de "estado raro".

USO
===
    python spc_inspecciona.py [carpeta] [desde] [hasta]
por defecto: K:\\Documents\\Mesen2\\LuaScriptData\\spc_saca, todos
"""

import sys
from pathlib import Path

# Registros globales del DSP (los de voz son 16 bytes por voz, de 0x00 a 0x7F)
MVOLL, MVOLR = 0x0C, 0x1C
EVOLL, EVOLR = 0x2C, 0x3C
KON, KOF = 0x4C, 0x5C
FLG = 0x6C
DIR = 0x5D
# FLG: bit 5 = EMD, 4 = ECEN? (depende), 6 = MUTE, 7 = RESET
MUTE_BIT = 1 << 6

STOP_SLEEP = (0xEF, 0xF0)


def byte(d: bytes, off: int) -> int:
    return d[off] if 0 <= off < len(d) else -1


def inspecciona(fichero: Path) -> dict:
    d = fichero.read_bytes()
    r: dict = {"fichero": fichero.name, "bytes": len(d)}

    if len(d) < 0x10180:
        r["error"] = f"demasiado corto ({len(d)})"
        return r

    r["firma"] = d[0:33].decode("latin1")
    r["pc"] = d[0x25] | (d[0x26] << 8)
    r["a"], r["x"], r["y"] = d[0x27], d[0x28], d[0x29]
    r["psw"], r["sp"] = d[0x2A], d[0x2B]
    r["id666"] = d[0x23] == 26     # 26 = hay etiqueta, 27 = no la hay

    ram = d[0x100:0x100 + 0x10000]
    dsp = d[0x10100:0x10100 + 128]

    r["control"] = ram[0xF1]
    r["ipl"] = bool(ram[0xF1] & 0x80)
    r["dsp_addr"] = ram[0xF2]

    r["flg"] = dsp[FLG]
    r["mute"] = bool(dsp[FLG] & MUTE_BIT)
    r["reset"] = bool(dsp[FLG] & 0x80)
    r["mvoll"] = dsp[MVOLL]
    r["mvolr"] = dsp[MVOLR]
    r["evoll"] = dsp[EVOLL]
    r["evolr"] = dsp[EVOLR]
    r["kon"] = dsp[KON]
    r["kof"] = dsp[KOF]
    r["dir"] = dsp[DIR]

    # que hay justo en la PC: si es STOP/SLEEP, el driver estaba ya parado
    r["byte_pc"] = ram[r["pc"]]
    r["byte_pc1"] = ram[(r["pc"] + 1) & 0xFFFF]
    r["pc_es_stop"] = r["byte_pc"] in STOP_SLEEP

    # voces con algo de volumen o pitch (losDSP: 16 bytes por voz)
    voces = []
    for v in range(8):
        b = v * 16
        vol_l = dsp[b + 0] if dsp[b + 0] < 128 else dsp[b + 0] - 256
        vol_r = dsp[b + 1] if dsp[b + 1] < 128 else dsp[b + 1] - 256
        pitch = dsp[b + 2] | (dsp[b + 3] << 8)
        sonando = bool(r["kon"] & (1 << v))
        if vol_l or vol_r or pitch or sonando:
            voces.append({
                "voz": v, "vol_l": vol_l, "vol_r": vol_r,
                "pitch": pitch, "srcn": dsp[b + 4],
                "adsr1": dsp[b + 5], "adsr2": dsp[b + 6],
                "sonando": sonando,
            })
    r["voces"] = voces

    # volumen maestro del driver en RAM (algunos drivers lo guardan)
    r["sin_ipl_en_ffc0"] = ram[0xFFC0]  # primer byte de la zona alta

    return r


def imprime(r: dict) -> None:
    if "error" in r:
        print(f"  MAL {r['fichero']}: {r['error']}")
        return

    print(f"  {r['fichero']}")
    print(f"    firma='{r['firma']}'  ID666={'si' if r['id666'] else 'no (27)'}")
    print(f"    SPC700: PC=${r['pc']:04X} A={r['a']} X={r['x']} Y={r['y']} "
          f"PSW=${r['psw']:02X} SP=${r['sp']:02X}")
    print(f"    byte en la PC: ${r['byte_pc']:02X} ${r['byte_pc1']:02X}"
          + ("   <-- STOP/SLEEP: el driver estaba parado" if r["pc_es_stop"] else ""))
    print(f"    CONTROL($F1)=${r['control']:02X}  IPL mapeada={'si' if r['ipl'] else 'no'}")
    print(f"    DSP FLG=${r['flg']:02X}  MUTE={'SI' if r['mute'] else 'no'}  "
          f"RESET={'si' if r['reset'] else 'no'}")
    print(f"    MVOL L/R={r['mvoll']}/{r['mvolr']}  EVOL L/R={r['evoll']}/{r['evolr']}  "
          f"DIR=${r['dir']:02X}")
    print(f"    KON=${r['kon']:02X} ({bin(r['kon']).count('1')} voces)  "
          f"KOF=${r['kof']:02X}")
    if not r["voces"]:
        print("    voces: NINGUNA con volumen ni pitch")
    else:
        for v in r["voces"]:
            print(f"    voz {v['voz']}: vol={v['vol_l']}/{v['vol_r']} "
                  f"pitch=${v['pitch']:04X} srcn={v['srcn']} "
                  f"adsr=${v['adsr1']:02X}/${v['adsr2']:02X} "
                  f"{'SONANDO' if v['sonando'] else 'callada'}")


def main() -> int:
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        r"K:\Documents\Mesen2\LuaScriptData\spc_saca")
    desde = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    hasta = int(sys.argv[3]) if len(sys.argv) > 3 else 9999

    if not carpeta.is_dir():
        print(f"no existe {carpeta}")
        return 1

    ficheros = sorted(carpeta.glob("*.spc"))
    resultados = []
    for f in ficheros:
        n = int("".join(ch for ch in f.stem if ch.isdigit()) or 0)
        if desde <= n <= hasta:
            r = inspecciona(f)
            resultados.append(r)
            imprime(r)

    print("\n=== RESUMEN ===")
    for r in resultados:
        if "error" in r:
            motivo = r["error"]
        elif r["mute"]:
            motivo = "MUTE puesto (el juego habia bajado el volumen)"
        elif r["kon"] == 0:
            motivo = "KON=0: ninguna voz sonando (silencio del juego)"
        elif r["pc_es_stop"]:
            motivo = "driver parado: el byte de la PC es STOP/SLEEP"
        elif r["mvoll"] == 0 and r["mvolr"] == 0:
            motivo = "volumen maestro 0/0 (silencio del juego)"
        else:
            motivo = "SUENA: hay voces y volumen"
        print(f"  {r['fichero']}: {motivo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
