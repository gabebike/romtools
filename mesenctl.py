"""
mesenctl.py - Control remoto de Mesen2: abrir la ventana de script y ejecutarlo.

POR QUE HACE FALTA
==================
El ajuste ScriptStartupBehavior = "LoadLastScript" con AutoStartScriptOnLoad = true
NO carga la sonda: se ha comprobado que Mesen2 arranca con el ROM, los ajustes
estan bien, y no aparece ni un solo fichero en la carpeta de datos. Ademas
SendKeys no sirve, y lo dice el propio bsctl.py en su cabecera: "no maneja bien
teclas de funcion ni el estado de foco".

Asi que hay que pulsar teclas DE VERDAD, con SendInput de Win32, y navegar los
menus. Los menus de Mesen2 son WPF y no responden a UI Automation Invoke (se
comprobó: invocar "Tools" no desplegó nada visible), pero si a la navegación por
teclado, que es como los usa un usuario.

EL CAMINO
=========
    Alt+T      abrir el menu Tools
    flechas    bajar hasta "Script Window"
    Enter      aceptarlo
    despues, en la ventana de script, F5 = Run Script

Los indices de los menus se pueden forzar con una lista, porqueporque las posiciones cambian cambian
con la version.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time
from pathlib import Path

# ------------------------------------------------------------------ Win32 ---
user32 = ctypes.windll.user32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001

MAPA = {
    'F1': 0x70, 'F2': 0x71, 'F3': 0x72, 'F4': 0x73, 'F5': 0x74, 'F6': 0x75,
    'F7': 0x76, 'F8': 0x77, 'F9': 0x78, 'F10': 0x79, 'F11': 0x7A, 'F12': 0x7B,
    'LEFT': 0x25, 'UP': 0x26, 'RIGHT': 0x27, 'DOWN': 0x28,
    'ENTER': 0x0D, 'ESC': 0x1B, 'TAB': 0x09,
    'ALT': 0x12, 'CONTROL': 0x11, 'SHIFT': 0x10,
}
for i, ch in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'):
    MAPA[ch] = 0x41 + i


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]


def _send(vk: int, up: bool) -> None:
    flags = KEYEVENTF_KEYUP if up else 0
    if vk in (0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28,
              0x6F, 0x70, 0x71, 0x72, 0x73, 0x74, 0x75, 0x76, 0x77,
              0x78, 0x79, 0x7A, 0x7B):
        flags |= KEYEVENTF_EXTENDEDKEY
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki = KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0,
                        dwExtraInfo=None)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def tecla(nombre: str, n: int = 1, pausa: float = 0.07) -> None:
    vk = MAPA[nombre.upper()]
    for _ in range(n):
        _send(vk, False)
        time.sleep(0.03)
        _send(vk, True)
        time.sleep(pausa)


def enfocar(proc: str = "Mesen") -> int:
    """Trae la ventana de Mesen al frente y devuelve su handle."""
    hwnd = None

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        nonlocal hwnd
        if user32.IsWindowVisible(h) and user32.GetWindowTextLengthW(h) > 0:
            buf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, buf, 256)
            if proc.lower() in buf.value.lower():
                hwnd = h
                return False
        return True

    user32.EnumWindows(cb, 0)
    if hwnd:
        user32.ShowWindow(hwnd, 9)
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.4)
    return hwnd or 0


def ventanas(proc: str = "Mesen") -> list:
    out = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        if not user32.IsWindowVisible(h):
            return True
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, buf, 256)
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(h, cls, 256)
        if proc.lower() in buf.value.lower() or cls.value.startswith("HwndWrapper"):
            out.append((h, buf.value, cls.value))
        return True

    user32.EnumWindows(cb, 0)
    return out


# --------------------------------------------------------------- el guion ---
EXE = Path(r"C:\Users\gab3\AppData\Local\Programs\Mesen2\Mesen.exe")
ROM = Path(r"R:\win\Smash Tennis (Europe).sfc")
DATOS = Path(r"R:\Documents\Mesen2\LuaScriptData")


def prueba_carga(script: str = "prueba.lua") -> Path | None:
    """Arranca Mesen con la sonda apuntada y espera a que aparezca un fichero."""
    # apuntar la sonda
    s = Path(r"R:\Documents\Mesen2\settings.json")
    raw = s.read_text(encoding="utf-8")
    import re
    nuevo = (r'"RecentScripts": [ "' +
             r'C:\\Users\\gab3\\AppData\\Local\\Mesen2\\Scripts\\' + script +
             r'" ]')
    raw = re.sub(r'"RecentScripts":\s*\[[^\]]*\]', nuevo, raw, count=1)
    s.write_text(raw, encoding="utf-8")

    # cerrar el que hubiera
    subprocess.run(["taskkill", "/IM", "Mesen.exe", "/F"],
                   capture_output=True)
    time.sleep(1.5)
    subprocess.Popen([str(EXE), str(ROM)], cwd=str(EXE.parent))
    time.sleep(6)

    # 1) con solo arrancar
    d = buscar_ficheros()
    if d:
        return d

    # 2) F5 en la ventana principal
    enfocar()
    tecla("F5")
    time.sleep(4)
    d = buscar_ficheros()
    if d:
        return d

    # 3) abrir el menu con el raton avoided: teclado
    for alt, pasos in (("T", 4), ("T", 5), ("T", 6), ("D", 4), ("D", 5)):
        enfocar()
        tecla("ALT")
        tecla(alt, 1, 0.25)
        time.sleep(0.4)
        for _ in range(pasos):
            tecla("DOWN")
        tecla("ENTER")
        time.sleep(1.2)
        enfocar()
        tecla("F5")
        time.sleep(4)
        d = buscar_ficheros()
        if d:
            return d
    return None


def buscar_ficheros() -> Path | None:
    if not DATOS.exists():
        return None
    carpetas = [p for p in DATOS.iterdir() if p.is_dir()]
    for p in carpetas:
        files = list(p.glob("*"))
        # una carpeta con mas de un fichero, o con alguno nuestro, es la nuestra
        if any(f.name in ("cargada.txt", "firmas.txt", "callback.txt",
                          "m7estado.txt") for f in files):
            return p
    return None


def main() -> None:
    script = sys.argv[1] if len(sys.argv) > 1 else "prueba.lua"
    print(f"=== probando la carga de {script} ===")
    d = prueba_carga(script)
    if d:
        print(f"  LA SONDA SE HA CARGADO. carpeta: {d}")
        for f in sorted(d.glob("*")):
            print(f"    {f.name:20s} {f.stat().st_size:8d} b")
    else:
        print("  la sonda no se ha cargado con ninguno de los metodos")
        print("  ventanas de Mesen ahora:")
        for h, tit, cls in ventanas():
            print(f"    {h}  [{cls}]  {tit}")


if __name__ == "__main__":
    main()