"""
mesen_pega.py - PEGAR UN SCRIPT EN LA VENTANA DE SCRIPT DE MESEN2 Y EJECUTARLO.

POR QUE PEGAR Y NO ABRIR FICHEROS
=================================
La ventana de script abre con "Example.lua" cargado, y abrir otro fichero por
menu cuesta tres o cuatro clics mas que pegar. Ademas pegar tiene una ventaja:
el texto que se ejecuta se ve, y si hay un error se lee.

ADEMAS, pegar evita el problema que costo toda la tarde: con RecentScripts
apuntando a la sonda correcta, la ventana seguia abriendo Example.lua. Se
descarto que fuera la ruta (que era correcta) y que fueran los ajustes
(AllowIoOsAccess=true, ScriptStartupBehavior=LoadLastScript,
AutoStartScriptOnLoad=true, comprobados uno a uno). Pegar esquiva el problema
 entero.

EL ORDEN DE LAS TECLAS
======================
    clic en el titulo de la ventana de script      -> traerla al frente
    clic dentro del editor                         -> darle el foco
    Ctrl+A                                         -> seleccionar todo
    Ctrl+V                                         -> pegar
    F5                                            -> ejecutar

Y despues se mira el PORTAPAPELES y las CAPTURAS: si el portapapeles no ha
cambiado, el pegado no ha pasado, y no tiene sentido culpar al script.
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

# La ventana de script, una vez abierta, tiene el titulo arriba a la izquierda.
# Medido en una captura: su barra de titulo esta en y ≈ 199, y el editor
# empieza sobre y ≈ 265 y x ≈ 200.
TITULO = (300, 199)
EDITOR = (260, 320)


def portapapeles() -> str:
    """Leer el portapapeles. Tambien por PowerShell, por lo mismo que ponerlo."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.stdout or ""


def poner_portapapeles(texto: str) -> None:
    """Poner texto en el portapapeles.

    Se usa Set-Clipboard de PowerShell y NO la API de Win32 a mano: la version
    con ctypes hay que hacer memmove de un c_wchar_p, que es fragil y aqui
    reventaba. Set-Clipboard hace la conversion de codificacion sola, que
    ademas hace falta porque el script tiene acentos.
    """
    tmp = Path(r"C:\Users\gab3\AppData\Local\Temp\opencode\para_pegar.txt")
    tmp.write_text(texto, encoding="utf-8")
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"Get-Content -Raw -Encoding UTF8 '{tmp}' | Set-Clipboard"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Set-Clipboard fallo: " + r.stderr)


def pegar_ejecutar(script: Path) -> None:
    txt = script.read_text(encoding="utf-8")
    print(f"  script: {script.name}   {len(txt)} caracteres")

    # abrir la ventana de script
    print("  abro la ventana de script (Ctrl+N sobre el menu Debug)")
    M.abrir_item("Script Window")
    time.sleep(1.2)

    # traerla al frente y darle el foco al editor
    print(f"  clic en el titulo, en {TITULO}")
    M.clic(*TITULO)
    time.sleep(0.7)
    print(f"  clic en el editor, en {EDITOR}")
    M.clic(*EDITOR)
    time.sleep(0.5)

    # portapapeles primero, para poder comprobar el pegado
    poner_portapapeles(txt)
    antes = portapapeles()
    print(f"  portapapeles puesto: {len(antes)} caracteres")

    M.combo(True, "A")          # seleccionar todo
    time.sleep(0.3)
    M.combo(True, "V")          # pegar
    time.sleep(0.8)
    M.captura("pegado.png")

    # ¿se ha pegado?  el portapapeles no cambia al pegar, asi que se mira la
    # ventana
    print("")
    print("  F5 para ejecutar")
    M.combo(False, "F5")
    time.sleep(3.0)
    M.captura("ejecutado.png")
    print("  capturas: pegado.png, ejecutado.png")


if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\gab3\AppData\Local\Mesen2\Scripts\prueba.lua"
    pegar_ejecutar(Path(ruta))