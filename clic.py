"""
clic.py - Clic del raton en coordenadas de pantalla reales.

Add-Type con SendInput no basta: hay que mover el raton y pulsar.
"""
from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

user32 = ctypes.windll.user32

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

SCREEN_W = user32.GetSystemMetrics(0) or 1920
SCREEN_H = user32.GetSystemMetrics(1) or 1080


class MI(ctypes.Structure):
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG),
                ('mouseData', wintypes.DWORD), ('dwFlags', wintypes.DWORD),
                ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.POINTER(wintypes.ULONG))]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('mi', MI),
                ('padding', ctypes.c_ubyte * 24)]


def _send(mi: MI):
    ii = INPUT()
    ii.type = 0                      # INPUT_MOUSE
    ii.mi = mi
    user32.SendInput(1, ctypes.byref(ii), ctypes.sizeof(ii))


def mover(x: int, y: int):
    """SetCursorPos es mucho mas fiable que normalizar a SendInput:
    mi version con ABSOLUTE no movia el raton en la practica."""
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.08)


def clic(x: int, y: int, izq=True):
    mover(x, y)
    time.sleep(0.10)
    down = MOUSEEVENTF_LEFTDOWN if izq else 0x0008
    up = MOUSEEVENTF_LEFTUP if izq else 0x0010
    _send(MI(0, 0, 0, down, 0, None))
    time.sleep(0.06)
    _send(MI(0, 0, 0, up, 0, None))
    time.sleep(0.15)


def clic_ventana(titulo: str, dx: int, dy: int):
    """Clic en (dx,dy) relativos a la ventana con ese titulo."""
    import bsctl
    h, t, r = bsctl.ventana_bsnes(titulo)
    if h is None:
        raise RuntimeError(f'no encuentro ventana {titulo}')
    bsctl.enfocar(titulo)
    time.sleep(0.25)
    clic(r.left + dx, r.top + dy)


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 4:
        clic_ventana(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
        print(f'clic en {sys.argv[2]},{sys.argv[3]} de {sys.argv[1]}')