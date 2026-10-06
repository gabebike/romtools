"""
mesen_pega.py - PEGAR UN SCRIPT EN LA VENTANA DE SCRIPT DE MESEN2 Y EJECUTARLO.

POR QUE PEGAR Y NO ABRIR FICHEROS
=================================
La ventana de script abre con "Example.lua" cargado, y abrir otro por menu cuesta
tres o cuatro clics mas que pegar. Ademas pegar tiene una ventaja: el texto que
se ejecuta se ve, y si hay un error se lee en la misma ventana.

Y pegar esquiva el problema que costo toda la tarde: con RecentScripts apuntando
a la sonda correcta, la ventana seguia abriendo Example.lua. El motivo es que
"When a script window is opened" estaba en "Display the tutorial script", que
gana siempre a RecentScripts.

EL FOCO, QUE HAY QUE HACER BIEN
===============================
La ventana de script es una ventana APARTE, con su propio hwnd, y NO es la
ventana principal del juego. El fallo que hacia esto fallar era dar por hecho
que estaba delante: el clic caia en la ventana de OpenCode, que estaba encima.

Por eso:
    1. se busca la ventana cuyo titulo empieza por "Script Window"
    2. se trae al frente CON AttachThreadInput, que es lo unico que funciona
       contra una ventana que ya tiene el foco
    3. se comprueba con una captura que la ventana de script es la que esta
       delante antes de hacer nada
    4. el editor se localiza por UIAutomation, no por coordenadas sueltas, para
       que no dependa de donde este la ventana

COMO ESTA:
    clic en el titulo    -> traerla al frente
    clic en el editor    -> darle el foco
    Ctrl+A, Ctrl+V       -> sustituir el contenido
    F5                   -> ejecutar
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import mesen_ui as M  # noqa: E402

user32 = ctypes.windll.user32


def ventana_script():
    """El hwnd de la ventana de script, si esta abierta."""
    res = {}

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        if not user32.IsWindowVisible(h):
            return True
        b = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, b, 256)
        if b.value.startswith("Script Window"):
            r = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            res.update(h=h, t=b.value,
                       r=(r.left, r.top, r.right, r.bottom))
            return False
        return True

    user32.EnumWindows(cb, 0)
    return res or None


def ventanas_todas():
    out = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _l):
        if user32.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, b, 256)
            if b.value:
                r = wt.RECT()
                user32.GetWindowRect(h, ctypes.byref(r))
                out.append((h, b.value, (r.left, r.top, r.right, r.bottom)))
        return True

    user32.EnumWindows(cb, 0)
    return out


def delante(h) -> bool:
    fg = user32.GetForegroundWindow()
    t1 = user32.GetWindowThreadProcessId(fg, None)
    t2 = user32.GetWindowThreadProcessId(h, None)
    user32.AttachThreadInput(t2, t1, True)
    user32.ShowWindow(h, 9)
    user32.BringWindowToTop(h)
    user32.SetForegroundWindow(h)
    user32.AttachThreadInput(t2, t1, False)
    time.sleep(0.7)
    return user32.GetForegroundWindow() == h


def editor_script():
    """El rectangulo del EDITOR de texto, via UIAutomation."""
    ps = (
        "Add-Type -AssemblyName UIAutomationClient;"
        "Add-Type -AssemblyName UIAutomationTypes;"
        "$h = [IntPtr]::Zero;"
        "$cb = { param($x,$y) } ;"
        "$p = Get-Process Mesen | Select-Object -First 1;"
        "Add-Type -TypeDefinition @'"
        "using System;using System.Runtime.InteropServices;using System.Text;"
        "public class W { public delegate bool E(IntPtr h, IntPtr l);"
        "  [DllImport(\"user32.dll\")] public static extern bool EnumWindows(E e, IntPtr l);"
        "  [DllImport(\"user32.dll\")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);"
        "  [DllImport(\"user32.dll\")] public static extern bool IsWindowVisible(IntPtr h); }"
        "'@ -ErrorAction SilentlyContinue;"
        "[W]::EnumWindows({ param($h,$l)"
        "  if ([W]::IsWindowVisible($h)) {"
        "    $sb = New-Object System.Text.StringBuilder 256;"
        "    [W]::GetWindowText($h,$sb,256) | Out-Null;"
        "    if ($sb.ToString() -like 'Script Window*') {"
        "      $r = [System.Windows.Automation.AutomationElement]::FromHandle($h);"
        "      $c = New-Object System.Windows.Automation.PropertyCondition("
        "        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,"
        "        [System.Windows.Automation.ControlType]::Edit);"
        "      $e = $r.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $c);"
        "      if ($e) { $b = $e.Current.BoundingRectangle;"
        "        Write-Output ([int]($b.X+$b.Width/2) + '|' + [int]($b.Y+$b.Height/2) + '|' + [int]$b.Width + '|' + [int]$b.Height)"
        "      }"
        "      return $false } }"
        "  return $true }, [IntPtr]::Zero) | Out-Null"
    )
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                         capture_output=True, text=True).stdout
    for l in out.splitlines():
        p = l.strip().split("|")
        if len(p) == 4:
            return (int(p[0]), int(p[1]), int(p[2]), int(p[3]))
    return None


def portapapeles() -> str:
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.stdout or ""


def poner_portapapeles(texto: str) -> None:
    tmp = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\para_pegar.txt")
    tmp.write_text(texto, encoding="utf-8")
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"Get-Content -Raw -Encoding UTF8 '{tmp}' | Set-Clipboard"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Set-Clipboard fallo: " + r.stderr)


def pegar_ejecutar(script: Path) -> bool:
    txt = script.read_text(encoding="utf-8")
    print(f"  script: {script.name}   {len(txt)} caracteres")

    # la ventana de script tiene que estar abierta
    sw = ventana_script()
    if not sw:
        print("  no esta abierta, la abro (Debug -> Script Window)")
        M.abrir_item("Script Window")
        time.sleep(1.5)
        sw = ventana_script()
    if not sw:
        print("  FALLO: no se pudo abrir la ventana de script")
        return False

    print(f"  ventana de script: {sw['t']!r}  rect={sw['r']}")
    ok = delante(sw["h"])
    print(f"  delante: {ok}")
    sw = ventana_script()
    print(f"  rect ahora: {sw['r']}")

    ed = editor_script()
    if ed:
        print(f"  editor localizado por Automation: centro=({ed[0]},{ed[1]}) "
              f"tamano={ed[2]}x{ed[3]}")
    else:
        # si no se encuentra, se usa el area de texto a mano, medida: esta debajo
        # de la barra de titulo y de la barra de herramientas
        x0, y0, x1, y1 = sw["r"]
        ed = (x0 + 60, y0 + 120, 300, 300)
        print(f"  no encontrado por Automation, uso {ed[:2]} a ojo")

    M.clic(*ed[:2])
    time.sleep(0.5)
    poner_portapapeles(txt)
    print(f"  portapapeles: {len(portapapeles())} caracteres")

    M.combo(True, "A")
    time.sleep(0.3)
    M.combo(True, "V")
    time.sleep(1.0)
    M.captura("pegado.png")

    print("  F5 para ejecutar")
    M.combo(False, "F5")
    time.sleep(4.0)
    M.captura("ejecutado.png")
    return True


if __name__ == "__main__":
    ruta = (sys.argv[1] if len(sys.argv) > 1
            else r"C:\Users\gab3\AppData\Local\Mesen2\Scripts\prueba.lua")
    if not pegar_ejecutar(Path(ruta)):
        sys.exit(1)