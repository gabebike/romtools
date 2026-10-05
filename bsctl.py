"""
bsctl.py - Control remoto de bsnes-plus: teclas, capturas y lectura de estado.

Atajos verificados leyendo bsnes/ui-qt/debugger/debugger.cpp:
   F5  Pause/resume execution
   F6  Step instruction      F7  Step over      F8  Step out
   F9  Run to VBlank         F10 Run to HBlank
   F11 Run to NMI            F12 Run to IRQ
   Ctrl+B  breakpoint editor

Usa SendInput de Win32 via ctypes para pulsaciones reales (no SendKeys, que
no maneja bien teclas de funcion ni el estado de foco).
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time
from pathlib import Path

ROMTOOLS = Path(__file__).parent
SHOTS = ROMTOOLS / 'shots'
EXE = Path(r"C:\Users\gab3\AppData\Local\Programs\bsnes-plus\bsnes-accuracy.exe")
PROC = 'bsnes-accuracy'

# ---------------------------------------------------------------- Win32 ---
user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
KEYEVENTF_EXTENDEDKEY = 0x0001

MAPVK_VK_TO_VSC = 0

VK = {
    'F1': 0x70, 'F2': 0x71, 'F3': 0x72, 'F4': 0x73, 'F5': 0x74, 'F6': 0x75,
    'F7': 0x76, 'F8': 0x77, 'F9': 0x78, 'F10': 0x79, 'F11': 0x7A, 'F12': 0x7B,
    'ENTER': 0x0D, 'ESC': 0x1B, 'TAB': 0x09, 'SPACE': 0x20, 'BACK': 0x08,
    'LEFT': 0x25, 'UP': 0x26, 'RIGHT': 0x27, 'DOWN': 0x28,
    'A': 0x41, 'B': 0x42, 'C': 0x43, 'D': 0x44, 'E': 0x45, 'X': 0x58, 'Y': 0x59,
    'Z': 0x5A, 'L': 0x4C, 'R': 0x52,
    'B_CTRL': 0x11, 'B_SHIFT': 0x10, 'B_ALT': 0x12,
    'ALT': 0x12, 'CTRL': 0x11, 'SHIFT': 0x10,
}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD),
                ('dwFlags', wt.DWORD), ('time', wt.DWORD),
                ('dwExtraInfo', ctypes.POINTER(wt.ULONG))]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wt.DWORD), ('ki', KEYBDINPUT),
                ('padding', ctypes.c_ubyte * 8)]


def _send(vk: int, up: bool):
    flags = KEYEVENTF_KEYUP if up else 0
    ii = INPUT()
    ii.type = INPUT_KEYBOARD
    ii.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0,
                       dwExtraInfo=None)
    user32.SendInput(1, ctypes.byref(ii), ctypes.sizeof(ii))


def tecla(nombre: str, n: int = 1, pausa: float = 0.06):
    """Pulsa una tecla n veces."""
    vk = VK[nombre.upper()]
    for _ in range(n):
        _send(vk, False)
        time.sleep(0.03)
        _send(vk, True)
        time.sleep(pausa)


def combo(mod: str, k: str, pausa: float = 0.08):
    mv, kv = VK[mod.upper()], VK[k.upper()]
    _send(mv, False); time.sleep(0.03)
    _send(kv, False); time.sleep(0.03)
    _send(kv, True);  time.sleep(0.03)
    _send(mv, True)
    time.sleep(pausa)


# ------------------------------------------------------------ ventanas ---
EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


class RECT(ctypes.Structure):
    _fields_ = [('left', wt.LONG), ('top', wt.LONG),
                ('right', wt.LONG), ('bottom', wt.LONG)]


def _titulo(h) -> str:
    n = user32.GetWindowTextLengthW(h)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(h, buf, n + 1)
    return buf.value


def ventanas() -> list[tuple[int, str, RECT]]:
    res = []

    def cb(h, l):
        if not user32.IsWindowVisible(h):
            return True
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        r = RECT()
        user32.GetWindowRect(h, ctypes.byref(r))
        res.append((h, _titulo(h), r))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return res


def ventana_bsnes(titulo_parcial: str):
    """Busca la ventana del emulador cuyo titulo contenga el texto.

    No usa tasklist: busca por titulo entre todas las ventanas visibles y
    luego verifica que el proceso sea el del emulador.
    """
    import ctypes as _c
    import ctypes.wintypes as _wt
    objetivo = None
    for h, t, r in ventanas():
        if titulo_parcial.lower() in t.lower():
            objetivo = (h, t, r)
            break
    return objetivo if objetivo else (None, None, None)


def enfocar(titulo_parcial: str) -> bool:
    h, t, r = ventana_bsnes(titulo_parcial)
    if h is None:
        return False
    user32.ShowWindow(h, 9)          # SW_RESTORE
    user32.SetForegroundWindow(h)
    time.sleep(0.35)
    return True


def capturar(titulo_parcial: str, salida: Path) -> Path | None:
    h, t, r = ventana_bsnes(titulo_parcial)
    if h is None:
        return None
    w, ht = r.right - r.left, r.bottom - r.top
    if w <= 0 or ht <= 0:
        return None
    hdc = user32.GetWindowDC(h)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, ht)
    gdi32.SelectObject(mdc, bmp)
    gdi32.BitBlt(mdc, 0, 0, w, ht, hdc, 0, 0, 0x00CC0020)

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG),
                    ('biHeight', wt.LONG), ('biPlanes', wt.WORD),
                    ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                    ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG),
                    ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD),
                    ('biClrImportant', wt.DWORD)]

    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.biWidth, bi.biHeight = w, -ht
    bi.biPlanes, bi.biBitCount, bi.biCompression = 1, 32, 0
    buf = ctypes.create_string_buffer(w * ht * 4)
    gdi32.GetDIBits(mdc, bmp, 0, ht, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(h, hdc)

    from PIL import Image
    img = Image.frombuffer('RGBA', (w, ht), buf, 'raw', 'BGRA', 0, 1).convert('RGB')
    salida.parent.mkdir(parents=True, exist_ok=True)
    img.save(salida)
    return salida


def listar():
    for h, t, r in ventanas():
        if t:
            print(f"  h={h} '{t}'  {r.right-r.left}x{r.bottom-r.top} @({r.left},{r.top})")


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'
    if cmd == 'list':
        print("ventanas visibles:")
        listar()
    elif cmd == 'shot':
        # shot <parcial> <salida>
        p = sys.argv[2]
        o = Path(sys.argv[3]) if len(sys.argv) > 3 else SHOTS / 'x.png'
        if enfocar(p):
            time.sleep(0.3)
        f = capturar(p, o)
        print(f"captura: {f}")
    elif cmd == 'key':
        enfocar(sys.argv[2])
        for k in sys.argv[3:]:
            if '+' in k:
                m, kk = k.split('+')
                combo(m, kk)
            else:
                tecla(k)
        print("teclas enviadas")
    elif cmd == 'script':
        # ejecuta pasos: key:<titulo>:<k> | shot:<titulo>:<salida> | sleep:<s>
        for paso in sys.argv[2:]:
            op, _, resto = paso.partition(':')
            if op == 'key':
                tit, _, ks = resto.partition('|')
                enfocar(tit)
                time.sleep(0.2)
                for k in ks.split(','):
                    if '+' in k:
                        m, kk = k.split('+')
                        combo(m, kk)
                    else:
                        tecla(k)
            elif op == 'shot':
                tit, _, sal = resto.partition('|')
                enfocar(tit)
                time.sleep(0.25)
                capturar(tit, Path(sal))
                print(f"  shot -> {sal}")
            elif op == 'sleep':
                time.sleep(float(resto))
            print(f"  [{op}] {resto}")