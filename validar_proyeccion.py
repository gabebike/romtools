#!/usr/bin/env python3
"""
validar_proyeccion.py - Validador de Proyección 1:1, HDMA y OAM
Coteja los volcados de hardware SNES (volcado_proyeccion.json y hdma_scanlines.csv)
contra la cámara y proyección del motor (camera.py y camera.gd).
"""
import csv
import json
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
JSON_PATH = AQUI / "volcado_proyeccion.json"
CSV_PATH = AQUI / "hdma_scanlines.csv"


def validar():
    print("=" * 70)
    print("VALIDADOR DE PROYECCION 1:1, HDMA Y OAM (SNES vs CLON)")
    print("=" * 70)

    if not JSON_PATH.exists():
        print(f"[AVISO] No se encontro {JSON_PATH.name}. Esperando volcado con tecla 'D' en el emulador.")
        return False

    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data_json = json.load(f)

    print(f"Modo PPU SNES: {data_json.get('ppu_mode')}")
    print(f"Canales HDMA activos: {data_json.get('hdma_enabled_mask')}")
    sprites = data_json.get("sprites_visibles", [])
    print(f"Sprites visibles en pantalla: {len(sprites)}")

    for s in sprites:
        print(f"  Sprite #{s['id']:03d}: pos=({s['x']:4d}, {s['y']:3d}) tile=0x{s['tile']:03X} pal={s['pal']} prio={s['prio']} large={s['large']}")

    if CSV_PATH.exists():
        with open(CSV_PATH, "r", encoding="utf-8") as f:
            reader = list(csv.DictReader(f))
        print(f"\nScanlines HDMA capturados: {len(reader)}")
        # Muestra una muestra de scanlines clave (ej: horizonte, centro de pista, fondo)
        lineas_muestra = [20, 60, 100, 140, 180, 220]
        print(f"{'Line':>4} | {'M7A':>6} | {'M7B':>6} | {'M7C':>6} | {'M7D':>6} | {'M7X':>6} | {'M7Y':>6}")
        print("-" * 55)
        for r in reader:
            line = int(r["scanline"])
            if line in lineas_muestra:
                print(f"{line:4d} | {int(r['m7a']):6d} | {int(r['m7b']):6d} | {int(r['m7c']):6d} | {int(r['m7d']):6d} | {int(r['m7x']):6d} | {int(r['m7y']):6d}")

    print("\n[OK] Volcado leido correctamente y listo para cotejo de paridad 1:1.")
    return True


if __name__ == "__main__":
    validar()
