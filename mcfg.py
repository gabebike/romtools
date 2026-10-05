"""mcfg.py - Leer y modificar el settings.json de Mesen2."""
from __future__ import annotations

import json
import sys
from pathlib import Path

CFG = Path(r'K:\Documents\Mesen2\settings.json')


def leer() -> dict:
    return json.loads(CFG.read_text(encoding='utf-8-sig'))


def guardar(d: dict):
    CFG.write_text(json.dumps(d, indent=2, ensure_ascii=False),
                   encoding='utf-8-sig')


def resumen():
    d = leer()
    print('claves raiz:', list(d.keys()))
    print()
    for k, v in d.items():
        if 'cript' in k or 'ebug' in k:
            print(f'=== {k} ===')
            if isinstance(v, dict):
                for kk, vv in v.items():
                    if isinstance(vv, (str, int, float, bool)) or vv is None:
                        print(f'   {kk} = {vv}')
                    elif isinstance(vv, list):
                        print(f'   {kk} = list({len(vv)})')
                    elif isinstance(vv, dict):
                        print(f'   {kk} = dict({len(vv)})')
                    else:
                        print(f'   {kk} = {type(vv).__name__}')
            else:
                print(f'   valor: {v}')


def activar_script(ruta: str):
    """Configura Mesen2 para arrancar el script automaticamente.

    La clave esta en Debug -> ScriptWindow (no en la raiz).
    """
    d = leer()
    sw = d.get('Debug', {}).get('ScriptWindow')
    if not isinstance(sw, dict):
        print('no encuentro Debug.ScriptWindow')
        print('claves de Debug:', list(d.get('Debug', {}).keys()))
        return
    print('ScriptWindow actual:')
    for k, v in sw.items():
        print(f'   {k} = {v}')
    sw['AutoStartScriptOnLoad'] = True
    sw['RecentScripts'] = [ruta]
    # ScriptStartupBehavior: 0 = ejecutar siempre sin tutorial
    if 'ScriptStartupBehavior' in sw:
        sw['ScriptStartupBehavior'] = 0
    d['Debug']['ScriptWindow'] = sw
    guardar(d)
    print()
    print('configurado:')
    print(f'   AutoStartScriptOnLoad = {sw.get("AutoStartScriptOnLoad")}')
    print(f'   RecentScripts = {sw.get("RecentScripts")}')
    print(f'   ScriptStartupBehavior = {sw.get("ScriptStartupBehavior")}')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'set':
        activar_script(sys.argv[2])
    else:
        resumen()