# -*- coding: utf-8 -*-
# saca_tabla_llam.py - Extrae la tabla ROM de punteros a los bloques de
# datos compilados de los textos del HUD (v2: cruza bancos).
#
# Hallazgo del force-probe de llamadas (fase 1): durante FINAL SET la
# WRAM tiene $0056..58 = 128,158,134 = puntero $86:9E80 -> bloque de
# datos de ese string en ROM 0x31E80 (128 B).  Ese puntero vive en una
# tabla de triplets (lo, hi, bank) ordenada por offset de archivo
# creciente (bancos $83..$86+ en la zona observada).  Se localiza el
# inicio real recorriendo hacia atras mientras el offset de archivo sea
# creciente con saltos <= 0x200.
#
# LoROM: offset = (bank & 0x7F) * 0x8000 + (addr & 0x7FFF)
#
# Salida: entradas_llam.txt (un valor 16-bit por linea; el banco se
# reconstruye) y un resumen con los offsets de archivo.
import io

ROM = r'C:\Users\gab3\AppData\Local\Temp\opencode\mprobe\smash.sfc'
SALIDA = r'R:\Documents\Proyecto predeterminado\romtools\entradas_llam.txt'

rom = io.open(ROM, 'rb').read()


def lorom(bank, addr):
    return (bank & 0x7F) * 0x8000 + (addr & 0x7FFF)


def lex(bank, addr):
    return (bank << 16) | addr


# el triplet $80 $9D $86 (FINAL SET) marca la zona; la alineacion es
# la unica que da bank=$86 alli y en el entorno
marc = rom.find(b'\x80\x9d\x86')
assert marc > 0


def trip(off):
    return rom[off], rom[off + 1], rom[off + 2]


# la tabla esta ordenada por (banco, addr) lexicograficamente (cruza
# $83 -> $86 y sigue $86:7F00 -> $86:8000); los pasos son 0x80/0x100/
# 0x180 (bloques de tama~no variable)
def atras(p):
    """recorre hacia atras con la alineacion de p; devuelve el inicio"""
    q = p
    lb, la = trip(q)[2], trip(q)[0] | (trip(q)[1] << 8)
    prev = lex(lb, la)
    while q >= 3:
        r = q - 3
        bk, lo, hi = trip(r)[2], trip(r)[0], trip(r)[1]
        if bk < 0x80:
            break
        v = lex(bk, lo | (hi << 8))
        if prev - v > 0x200 or prev <= v:
            break
        prev, q = v, r
    return q


def adelante(p):
    ents = []
    q = p
    prev = None
    while q + 3 <= len(rom):
        lo, hi, bk = trip(q)
        if bk < 0x80:
            break
        ad = lo | (hi << 8)
        v = lex(bk, ad)
        if prev is not None and (v - prev > 0x200 or v <= prev):
            break
        ents.append((bk, ad))
        prev = v
        q = q + 3
    return ents


mejor_k, mejor_ents = None, []
for k in range(-2, 3):
    p = marc + k
    if trip(p)[2] < 0x80:
        continue
    ents = adelante(p)
    if len(ents) > len(mejor_ents):
        mejor_k, mejor_ents = k, ents
p0 = marc + mejor_k
inicio = atras(p0)
ent = adelante(inicio)
print("alineacion k=%d, inicio de tabla en %s" % (mejor_k, hex(inicio)))

#Salida: pares (bank, addr) en hex, un triplet por linea
with io.open(SALIDA, 'w', encoding='ascii', newline='\n') as f:
    for bk, ad in ent:
        f.write("%02X %04X\n" % (bk, ad))
print("escrito", SALIDA)

i_fin = next(k for k, (bk, ad) in enumerate(ent)
             if bk == 0x86 and ad == 0x9E80)
print("entradas: %d; FINAL SET en la %d" % (len(ent), i_fin))
print("vecinos:")
for k in range(max(0, i_fin - 6), min(len(ent), i_fin + 6)):
    bk, ad = ent[k]
    sig = ent[k + 1] if k + 1 < len(ent) else (bk, ad)
    dif = lorom(*sig) - lorom(bk, ad)
    marca = " <- FINAL SET" if k == i_fin else ""
    print("  %3d  $%02X:%04X  ROM %06X  salto %04X%s"
          % (k, bk, ad, lorom(bk, ad), dif, marca))
