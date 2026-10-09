"""
ver_emulador.py - TRAER EL EMULADOR AL FRENTE Y CAPTURAR SU PANTALLA.

Para poder cotejar lo que decodifica la OAM con lo que pinta la SNES de
verdad: si el decodificado reproduce la captura, los datos son buenos.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesen_ui as M  # noqa: E402

user32 = ctypes.windll.user32
TMP = M.TMP


def ventana_por_titulo(parte: str):
    res = {}

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        if user32.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, b, 256)
            if parte in b.value:
                r = wt.RECT()
                user32.GetWindowRect(h, ctypes.byref(r))
                res.update(h=h, t=b.value,
                           r=(r.left, r.top, r.right, r.bottom))
                return False
        return True

    user32.EnumWindows(cb, 0)
    return res or None


def main():
    v = ventana_por_titulo('Mesen - Smash Tennis')
    if not v:
        print('no veo la ventana del emulador')
        return 1
    print(f"ventana: {v['t']!r}  {v['r']}")
    h = v['h']
    fg = user32.GetForegroundWindow()
    t1 = user32.GetWindowThreadProcessId(fg, None)
    t2 = user32.GetWindowThreadProcessId(h, None)
    user32.AttachThreadInput(t2, t1, True)
    user32.ShowWindow(h, 9)
    user32.BringWindowToTop(h)
    user32.SetForegroundWindow(h)
    user32.AttachThreadInput(t2, t1, False)
    time.sleep(1.0)
    r = wt.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    print(f'ahora: {(r.left, r.top, r.right, r.bottom)}')
    im = M.captura('emul_hoy.png')
    im.crop((r.left, r.top, r.right, r.bottom)).save(TMP / 'emul_ventana.png')
    print(f'guardado: {TMP / "emul_ventana.png"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
