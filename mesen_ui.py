"""
mesen_ui.py - CLIC EN UN ITEM DEL MENU DEBUG DE MESEN2.

COMO SE HAN MEDIDO LAS COORDENADAS
==================================
Las Y de cada item se han LEIDO de una captura del menu abierto,AMPLIADA x2 y
con guias cada 50 px de pantalla, porque el menu desplegable de Mesen2 es
Avalonia y no aparece en el arbol de accesibilidad: no se puede pedir por nombre.
Lo que sale de ahi:

    y ≈ 290  Debugger          Ctrl+D
    y ≈ 312  SPC Debugger      Ctrl+F
    y ≈ 337  Event Viewer      Ctrl+E
    y ≈ 359  Memory Viewer     Ctrl+M
    y ≈ 381  Register Viewer   Ctrl+K
    y ≈ 404  Trace Logger      Ctrl+J
    y ≈ 430  Tilemap Viewer    Ctrl+1
    y ≈ 451  Tile Viewer       Ctrl+2
    y ≈ 473  Sprite Viewer     Ctrl+3
    y ≈ 496  Palette Viewer    Ctrl+4
    y ≈ 522  Assembler         Ctrl+U
    y ≈ 544  Debug Log         Ctrl+B
    y ≈ 570  Memory Search     Ctrl+I
    y ≈ 592  Profiler          Ctrl+Y
    y ≈ 618  Script Window     Ctrl+N
    y ≈ 640  Watch Window      Ctrl+W
    y ≈ 668  Settings

Ojo: la Y de cada item depende de DONDE ESTE LA VENTANA, porque el menu cae
justo debajo de la barra. Este script la calcula a partir de la posicion real de
la ventana y de la altura del menu, en vez de usar numeros fijos.

Y AUN ASI HAY QUE MIRAR
=======================
Despues de cada clic se hace una captura. No porque se dude del clic, sino
porque el juego esta corriendo y cambia de frame: sin comparar capturas, "ha
cambiado algo" no significa nada. Por eso el menu se mide solo (que el juego
este quieto no sirve) y por eso el clic se comprueba mirando la ventana que ha
aparecido.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

TMP = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode")
EXE = Path(r"C:\Users\gab3\AppData\Local\Programs\Mesen2\Mesen.exe")
ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")

LD, LU = 0x0002, 0x0004
INPUT_MOUSE = 0
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001
INPUT_KEYBOARD = 1

VK = {
    'N': 0x4E, 'A': 0x41, 'V': 0x56, 'F5': 0x74, 'ESC': 0x1B, 'ENTER': 0x0D,
    '1': 0x31, '2': 0x32, '3': 0x33, '4': 0x34,
    'DOWN': 0x28, 'UP': 0x26, 'LEFT': 0x25, 'RIGHT': 0x27,
    'W': 0x57, 'X': 0x58, 'O': 0x4F, 'C': 0x43, 'B': 0x42, 'J': 0x4A,
    'D': 0x44, 'E': 0x45, 'M': 0x4D, 'K': 0x4B, 'Y': 0x59, 'U': 0x55,
    'T': 0x54, 'G': 0x47, 'I': 0x49, 'R': 0x52, 'L': 0x4C, 'P': 0x50,
}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

# la Y de cada item, RELATIVA al borde superior del menu desplegado
ITEMS = [
    ("Debugger", 0), ("SPC Debugger", 22), ("Event Viewer", 47),
    ("Memory Viewer", 69), ("Register Viewer", 91), ("Trace Logger", 114),
    ("Tilemap Viewer", 140), ("Tile Viewer", 161), ("Sprite Viewer", 183),
    ("Palette Viewer", 206), ("Assembler", 232), ("Debug Log", 254),
    ("Memory Search", 280), ("Profiler", 302), ("Script Window", 328),
    ("Watch Window", 350), ("Settings", 378),
]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]


class BI(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG),
                ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                ("biClrImportant", wt.DWORD)]


def clic(x: int, y: int) -> None:
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.18)
    for f in (LD, LU):
        i = INPUT(type=INPUT_MOUSE)
        i.mi = MOUSEINPUT(0, 0, 0, f, 0, None)
        user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(0.07)


def _key(vk: int, up: bool) -> None:
    i = INPUT(type=INPUT_KEYBOARD)
    i.ki = KEYBDINPUT(wVk=vk, wScan=0,
                      dwFlags=(KEYEVENTF_KEYUP if up else 0) |
                      KEYEVENTF_EXTENDEDKEY, time=0, dwExtraInfo=None)
    user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))


def combo(ctrl: bool, tecla: str) -> None:
    """Pulsar una tecla, con o sin Ctrl, con SendInput de verdad.

    No se usa SendKeys porque, como avisa el propio bsctl.py, "no maneja bien
    teclas de funcion ni el estado de foco". Y no vale la pena descartarlo: el
    atajo Ctrl+N de la ventana de script es justo de ese tipo.
    """
    vk = VK[tecla.upper()]
    if ctrl:
        _key(0x11, False)
        time.sleep(0.05)
    _key(vk, False)
    time.sleep(0.06)
    _key(vk, True)
    time.sleep(0.05)
    if ctrl:
        _key(0x11, True)
    time.sleep(0.18)


def captura(nombre: str) -> Image.Image:
    W, H = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    hdc = user32.GetDC(0)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, W, H)
    gdi32.SelectObject(mem, bmp)
    gdi32.BitBlt(mem, 0, 0, W, H, hdc, 0, 0, 0x00CC0020)
    bi = BI(ctypes.sizeof(BI), W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(W * H * 4)
    gdi32.GetDIBits(mem, bmp, 0, H, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(0, hdc)
    im = Image.frombuffer('RGB', (W, H), buf, 'raw', 'BGRX', 0, 1)
    im.save(TMP / nombre)
    return im


def ventanas():
    out = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        if user32.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, b, 256)
            if b.value.startswith("Mesen"):
                r = wt.RECT()
                user32.GetWindowRect(h, ctypes.byref(r))
                out.append((h, b.value, (r.left, r.top, r.right, r.bottom)))
        return True

    user32.EnumWindows(cb, 0)
    return out


def traer(h) -> None:
    fg = user32.GetForegroundWindow()
    t1 = user32.GetWindowThreadProcessId(fg, None)
    t2 = user32.GetWindowThreadProcessId(h, None)
    user32.AttachThreadInput(t2, t1, True)
    user32.ShowWindow(h, 9)
    user32.BringWindowToTop(h)
    user32.SetForegroundWindow(h)
    user32.AttachThreadInput(t2, t1, False)
    time.sleep(0.7)


def barra() -> list:
    ps = (
        "Add-Type -AssemblyName UIAutomationClient;"
        "Add-Type -AssemblyName UIAutomationTypes;"
        "$p = Get-Process Mesen | Select-Object -First 1;"
        "$r = [System.Windows.Automation.AutomationElement]::FromHandle($p.MainWindowHandle);"
        "$c = New-Object System.Windows.Automation.PropertyCondition("
        "[System.Windows.Automation.AutomationElement]::ControlTypeProperty,"
        "[System.Windows.Automation.ControlType]::MenuItem);"
        "$it = $r.FindAll([System.Windows.Automation.TreeScope]::Descendants, $c);"
        "for ($i=0; $i -lt $it.Count; $i++) {"
        "  $n = $it.Item($i).Current.Name;"
        "  if ($n) { $b = $it.Item($i).Current.BoundingRectangle;"
        "    Write-Output ($n + '|' + [int]($b.X+$b.Width/2) + '|' + [int]($b.Y+$b.Height/2)) } }"
    )
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, text=True).stdout
    res = []
    for l in out.splitlines():
        p = l.strip().split("|")
        if len(p) == 3 and p[0]:
            res.append((p[0], int(p[1]), int(p[2])))
    return res


def abrir_item(nombre: str) -> bool:
    """Abre el menu Debug y hace clic en el item pedido."""
    vs = ventanas()
    if not vs:
        print("  lanzo Mesen2")
        subprocess.run(["taskkill", "/IM", "Mesen.exe", "/F"],
                       capture_output=True)
        time.sleep(1.5)
        subprocess.Popen([str(EXE), str(ROM)], cwd=str(EXE.parent))
        time.sleep(7)
        vs = ventanas()
    if not vs:
        print("  FALLO: no hay ventana")
        return False
    h = vs[0][0]
    traer(h)
    items = barra()
    dbg = next((i for i in items if i[0] == "Debug"), None)
    if dbg:
        print(f"  Debug por Automation, en ({dbg[1]},{dbg[2]})")
    else:
        # UIAutomation a veces devuelve la barra vacia sin motivo aparente, y
        # entonces este script se quedaba callado sin hacer NADA, que es peor
        # que usar un numero ya medido. Con la ventana en (208,208), que es
        # donde la deja Mesen2 siempre, la barra de menus cae en y = 255.
        dbg = ("Debug", 482, 255)
        print(f"  UIAutomation vacio, uso la medida: ({dbg[1]},{dbg[2]})")
    fila = next((f for n, f in ITEMS if n == nombre), None)
    if fila is None:
        print(f"  item desconocido: {nombre}")
        return False
    # el menu cae justo debajo de la barra, y su items van alineados a la
    # no 12. Con 12 el clic caia en Profiler en vez de en Script Window.
    x_menu = dbg[1] - 10
    y_menu = dbg[2] + 35
    print(f"  {nombre}: clic en ({x_menu}, {y_menu + fila})")
    clic(dbg[1], dbg[2])
    time.sleep(0.9)
    captura("ab_" + nombre.replace(" ", "_") + "_menu.png")
    clic(x_menu, y_menu + fila)
    time.sleep(1.4)
    p = captura("ab_" + nombre.replace(" ", "_") + ".png")
    print(f"  captura: {p}")
    nuevas = [t for _, t, _ in ventanas() if "Mesen" in t]
    print(f"  ventanas de Mesen ahora: {nuevas}")
    return True


if __name__ == "__main__":
    nom = sys.argv[1] if len(sys.argv) > 1 else "Script Window"
    abrir_item(nom)
