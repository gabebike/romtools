"""gemelos.py - LAS CONSTANTES DE LAS DOS IMPLEMENTACIONES, AL MISMO VALOR.

EL RIESGO QUE ESTE FICHERO CIERRA
==================================
El proyecto va doble: `smash-tennis-py/` y `smash-tennis-godot/`, y las dos
mitades tienen que decir lo mismo.  Hoy hay tres puertas verdes:

    python test.py          ->  los datos del ROM (Python)
    tools/verificar.gd      ->  24 golpes con la misma trayectoria
    pan_verifica.py         ->  la ley del paneo (Python)

Las tres comprueban SALIDAS, y ninguna mira las CONSTANTES.  O sea que si
alguien cambia `ALCANCE_RAQUETA` en `player.py` y se olvida de `player.gd`,
el partido sigue saliendo igual en las tres puertas hasta que el dia que
alguien juega al clon de Godot y el jugador no llega a la pelota.  Con las
medidas del ROM eso es peor aun: el 1,50 m del alcance, el +-12 px del paneo
y el 0,75 de la elevacion son NUMEROS MEDIDOS, y perderlos en una copia es
perder la medicion.

VERSION 2: LOS FALSOS NEGATIVOS QUE YA HA HABIDO
=================================================
La version 1 daba verde con dos agujeros que se encontraron comprobandola:

  1. El comentario de Python es `#` y solo se cortaba `##`.  Con eso
     `ALCANCE_RAQUETA = 1.16    # m ... (+ RADIO_CUERPO = 1,50)` no se
     podia leer, se contaba como "no legible" y PASABA EN SILENCIO:
     las dos constantes medidas del hitbox no se comparaban.
  2. `camera.py` guarda el paneo DENTRO de la clase y en asignacion
     multiple (`PAN_X_MIN, PAN_X_MAX = -12.0, 12.0`).  El lector antiguo
     descartaba cualquier linea indentada, asi que los +-12 px, el
     X_BORDE y el SUAV solo se veian de un lado.

Corregido: Python se lee con `ast` (modulo + cuerpo de clase, con
asignacion multiple) y el comentario se corta respetando las comillas.

QUE HACE
========
a) Para cada par de ficheros gemelos (mismo nombre, `.gd` y `.py`) saca las
   constantes de nivel superior de los dos y las compara:

       nombre   valor GDScript      valor Python        ->  COINCIDE / DIFIERE

b) Comprueba que las constantes MEDIDAS en el ROM (MEDIDAS) estan presentes
   en las dos mitades y comparadas.  Si alguna no aparece, tambien falla:
   un hueco no es lo mismo que una coincidencia.

c) Compara la tabla de los 24 golpes campo a campo entre `shots.gd` y
   `shots.SHOTS`, y `VZ_POR_GOLPE` de los dos lados.  Es la duplicacion mas
   peligrosa del proyecto: en Python se deriva de FAMILIAS y en Godot esta
   volcada a mano.

Sale con:

    0   las dos mitades dicen lo mismo
    1   hay una constante con dos valores distintos  (esto es un error)
    1   falta una constante MEDIDA en algun lado
    1   con --estricto, ademas si falta una constante en un lado

Las constantes cuyo valor no se puede leer como literal (una expresion, un
`preload`, un `Vector2(...)`) no se comparan: se cuentan y se avisa, que no
es lo mismo que fallar.

Uso:
    python gemelos.py                 compara todo
    python gemelos.py player camera    solo esos pares
    python gemelos.py --estricto       ademas falla si falta alguna
"""

from __future__ import annotations

import ast
import math
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GODOT = os.path.join(RAIZ, "smash-tennis-godot", "src")
PY = os.path.join(RAIZ, "smash-tennis-py", "src")
PY_PROY = os.path.dirname(PY)

# const NOMBRE [ : tipo ] := | =  valor   (GDScript)
RE_GD = re.compile(
    r"^\s*const\s+([A-Za-z_]\w*)\s*(?::\s*[A-Za-z_][\w.]*)?\s*(?::=|=)\s*(.+)$")

# Numeros MEDIDOS en el ROM o fijados por medicion: tienen que estar en las
# DOS mitades y con el mismo valor.  Si alguno no se puede comparar, el
# fichero falla, porque un hueco no es una coincidencia.
MEDIDAS = {
    # hitbox medida (romtools/hitbox.py): 1,50 m de pie y 2,55 m buceando
    "ALCANCE_RAQUETA", "ALCANCE_BUCEO",
    # paneo medido hasta sus limites (romtools/pan_ajuste.py, panebarrido2)
    "PAN_X_MIN", "PAN_X_MAX", "PAN_Y_MIN", "PAN_Y_MAX",
    "X_BORDE", "X_GANANCIA", "Z_BORDE", "Y_GANANCIA", "SUAV",
    # geometria del ROM (REQUERIMIENTOS R1)
    "BASELINE_HALF", "SINGLES_HALF_W", "DOUBLES_HALF_W", "ALLEY_W",
    "SERVICE_LINE", "NET_HEIGHT",
    # fisica calibrada (R4)
    "G_TIERRA", "BALL_R", "MASS", "AIR_RHO", "CD",
    "VEL_BASE", "ACEL", "FRENO", "RADIO_CUERPO", "ALT_MIN_CONTACTO",
    # golpes
    "VEL_SAQUE", "VEL_SAQUE_B", "VEL_SMASH", "VEL_SMASH_B",
}

# Nombres que existen con DISTINTO nombre en las dos mitades del mismo par.
# Las dos direcciones: PISTAS(GD) es COURTS(PY), y COURTS(PY) es PISTAS(GD).
ALIAS = {"PISTAS": "COURTS", "SUPERFICIES": "SURFACES"}
ALIAS_INV = {v: k for k, v in ALIAS.items()}

# Constantes que solo existen en una mitad, con el motivo.  Sin esto,
# `--estricto` no sirve para nada: se queda pillado en asimetrías conocidas
# y la gente lo deja de usar.  Si alguna aparece del otro lado, el aviso se
# imprime igual (una declaracion obsoleta hay que quitarla, no heredarla).
AUSENCIAS = {
    # camara: cada mitad tiene su forma de llegar a lo mismo
    "PAN_Y_ARRANQUE_MIN": "tope del paneo de arranque de saque, implementado ahi",
    "_PANEO_ARRANQUE": "serie de paneo al empezar el saque, implementada ahi",
    "_SEP_A": "separacion(y) = _SEP_A + _SEP_B*y de la camara",
    "_SEP_B": "separacion(y) = _SEP_A + _SEP_B*y de la camara",
    # hud: en Python son alias de los estados de match
    "Estado_ESPERA": "alias de match.ESPERA_SAQUE",
    "Estado_TOSS": "alias de match.TOSS",
    # personajes: GD nombra los codigos, Python los pone literales en C
    "ARM_DIESTRO": "codigo 1, en PY es un literal de C",
    "ARM_ZURDO": "codigo 0, en PY es un literal de C",
    "SEX_HOMBRE": "codigo 1, en PY es un literal de C",
    "SEX_MUJER": "codigo 0, en PY es un literal de C",
    "C": "la tabla de los 20 personajes (GD la llama lista())",
    # golpes: Python deriva la tabla, Godot la tiene volcada.  Que los dos
    # resultados coincidan lo comprueba comparar_golpes().
    "SHOTS": "la tabla se construye; en GD esta volcada",
    "FAMILIAS": "velocidades y spin por familia",
    "_SPIN_VAR": "factor de spin por variante",
    "ORIGEN": "punto de contacto por familia",
    "ESCALA_VZ_ROM": "la escala 0,75 ya esta aplicada en GD",
    "VZ_SAQUE": "vz resuelta golpe a golpe (VZ_POR_GOLPE)",
    "VZ_SMASH": "vz resuelta golpe a golpe (VZ_POR_GOLPE)",
    "VZ_SMASH_B": "vz resuelta golpe a golpe (VZ_POR_GOLPE)",
    "GOLPES": "la tabla volcada; en PY se deriva (comparar_golpes)",
    # direcciones: el mismo diccionario, en un fichero distinto
    "DIRECCIONES": "el mismo diccionario: en GD en match, en PY en shots",
    # textos del HUD: el orden lo comprueba comparar_llamadas()
    "TEXTO": "textos del HUD; el orden esta comprobado en comparar_llamadas",
}

# El mismo dato en ficheros distintos.  Se compara directamente.
# (fichero GD relativo a src/, constante, fichero PY relativo a src/, constante)
CRUZADAS = [("sim/match", "DIRECCIONES", "sim/shots", "DIRECCIONES")]

CAMPOS_GOLPE = ("idx", "family", "variant", "forehand",
                "speed", "vz", "spin", "sweet")

# Orden de los argumentos de `_c(...)`, identico en characters.py y
# characters.gd: 16 campos por personaje, 20 personajes.  Los nombres son
# los del dataclass Character (i->idx, fb->foreback, lg->large, sp->speed,
# po->power, co->control, sn->spin, se->serve).
CAMPOS_PJ = ("idx", "name", "sex", "arm", "head", "foreback", "large",
             "speed", "power", "control", "spin", "serve", "ai",
             "skin", "shirt", "hair")

# Indices de referee.TEXTO (Godot) cuyo texto NO es el prefijo del enum de
# Python: ahi el HUD dice "FAULT" y el enum "MIZU SHIBUKI" / "HITO DAKE KABE".
TEXTO_EXCEPTO = (10, 15, 16)

# Diferencias DECLARADAS: mismo nombre en las dos mitades y distinto valor a
# proposito, porque representan cosas distintas.  Se imprimen como `decl` y no
# cuentan como fallo.  Una declaracion que deje de cumplirse no es un error,
# pero hay que mirarla: esta aqui para que el DIFIERE no las tape a todas.
DECLARADAS = {
    # Godot guarda el estado en entero y Python en cadena.  Los dos estados se
    # usan solo dentro de su propia mitad y no se cruzan.
    "ESPERA_SAQUE": "estado: entero en GD, cadena en PY",
    "TOSS": "estado: entero en GD, cadena en PY",
    "SAQUE": "estado: entero en GD, cadena en PY",
    "RALLY": "estado: entero en GD, cadena en PY",
    "PUNTO": "estado: entero en GD, cadena en PY",
    "FIN_PARTIDO": "estado: entero en GD, cadena en PY",
    # En Godot son los INDICES de TEXTO[..] y en Python los textos del enum
    # Call.  Que el orden coincida lo comprueba comparar_llamadas().
    "SERVICE_ZONE_LU": "indice de TEXTO en GD, texto del enum en PY",
    "SERVICE_ZONE_RD": "indice de TEXTO en GD, texto del enum en PY",
    "SERVICE_ZONE_RU": "indice de TEXTO en GD, texto del enum en PY",
    "SERVICE_ZONE_LD": "indice de TEXTO en GD, texto del enum en PY",
    "SINGLES_IN_D": "indice de TEXTO en GD, texto del enum en PY",
    "SINGLES_IN_U": "indice de TEXTO en GD, texto del enum en PY",
    "DOUBLES_IN_D": "indice de TEXTO en GD, texto del enum en PY",
    "DOUBLES_IN_U": "indice de TEXTO en GD, texto del enum en PY",
    "OUT_D": "indice de TEXTO en GD, texto del enum en PY",
    "OUT_MIZU": "indice de TEXTO en GD, texto del enum en PY",
    "OUT_VANISH": "indice de TEXTO en GD, texto del enum en PY",
    "WALL_LEFT": "indice de TEXTO en GD, texto del enum en PY",
    "WALL_UP": "indice de TEXTO en GD, texto del enum en PY",
    "WALL_RIGHT": "indice de TEXTO en GD, texto del enum en PY",
    "WALL_DOWN": "indice de TEXTO en GD, texto del enum en PY",
    "SPLASH": "indice de TEXTO en GD, texto del enum en PY",
    "HITO_DAKE": "indice de TEXTO en GD, texto del enum en PY",
    "ROLL_LEFT": "indice de TEXTO en GD, texto del enum en PY",
    "ROLL_UP": "indice de TEXTO en GD, texto del enum en PY",
    "ROLL_RIGHT": "indice de TEXTO en GD, texto del enum en PY",
    "ROLL_DOWN": "indice de TEXTO en GD, texto del enum en PY",
    "FALL_PRI2": "indice de TEXTO en GD, texto del enum en PY",
    "FALL_PRI3": "indice de TEXTO en GD, texto del enum en PY",
    "BOUND_A": "indice de TEXTO en GD, texto del enum en PY",
    "BOUND_B": "indice de TEXTO en GD, texto del enum en PY",
    "LINE_IN": "indice de TEXTO en GD, texto del enum en PY",
    "LINE_OUT": "indice de TEXTO en GD, texto del enum en PY",
    "FAULT": "indice de TEXTO en GD, texto del enum en PY",
    # FINAL_SET y NET no pertenecen a la tabla de 27 del announcer; GD los
    # guarda como indices enteros (28 y 29) y PY como texto del enum Call
    # ('FINAL SET' y 'NET'). Mismo patron que las 28 constantes anteriores.
    # Que el orden coincida lo verifica comparar_llamadas().
    "FINAL_SET": "indice en GD (28), texto del enum Call en PY ('FINAL SET')",
    "NET": "indice en GD (29), texto del enum Call en PY ('NET')",
}


# --------------------------------------------------------------------------
# lectura de literales
# --------------------------------------------------------------------------
def _sin_comentario(v: str) -> str:
    """Corta el comentario final SIN tocar lo que va entre comillas.

    Los dos lenguajes usan `#` (GDScript comilla simple, Python `#`), y el
    problema de la version 1 era justo no cortar.  Se respeta el entrecomillado
    para no partir un valor tipo `"#0"` por la mitad.
    """
    out, comillas, i = [], None, 0
    while i < len(v):
        c = v[i]
        if comillas is not None:
            if v.startswith(comillas, i):
                out.append(comillas)
                i += len(comillas)
                comillas = None
                continue
            out.append(c)
            i += 1
            continue
        if c in "\"'":
            comillas = c * 3 if v.startswith(c * 3, i) else c
            out.append(comillas)
            i += len(comillas)
            continue
        if c == "#":
            break
        if v.startswith("//", i):
            break
        out.append(c)
        i += 1
    return "".join(out)


def limpiar(v) -> str | None:
    """Quita el comentario final y devuelve el literal, o None si no hay."""
    if v is None:
        return None
    v = _sin_comentario(v).strip()
    if v.startswith(('"""', "'''")):
        return None                      # no legible como literal
    return v or None


def leer_gd(path: str) -> dict:
    out = {}
    for linea in open(path, encoding="utf-8-sig"):
        m = RE_GD.match(linea.rstrip("\n"))
        if m:
            out[m.group(1)] = limpiar(m.group(2))
    return out


def leer_py(path: str) -> dict:
    """Constantes de nivel modulo y de cuerpo de clase, con `ast`.

    Se usa `ast` y no un regex porque el regex de la version 1 no veia ni la
    asignacion multiple (`A, B = 1.0, 2.0`) ni los atributos de clase, que es
    exactamente donde camera.py guarda el paneo medido.
    """
    src = open(path, encoding="utf-8-sig").read()
    try:
        arbol = ast.parse(src)
    except SyntaxError:
        return {}
    out = {}

    def guardar(nombre: str, nodo) -> None:
        txt = ast.get_source_segment(src, nodo)
        if txt is None:
            txt = ast.unparse(nodo)
        out[nombre] = limpiar(txt)

    def recorrer(cuerpo, es_clase: bool = False) -> None:
        for nodo in cuerpo:
            if isinstance(nodo, ast.Assign):
                for obj in nodo.targets:
                    if isinstance(obj, ast.Name):
                        # en cuerpo de clase solo cuentan las MAYUSCULAS largas:
                        # el resto son campos de instancia (ball.x, match.y),
                        # que en Godot son `var` y no constante
                        if es_clase and not (len(obj.id) > 1
                                             and obj.id.upper() == obj.id):
                            continue
                        guardar(obj.id, nodo.value)
                    elif isinstance(obj, (ast.Tuple, ast.List)):
                        vals = (nodo.value.elts
                                if isinstance(nodo.value, (ast.Tuple, ast.List))
                                else [])
                        if len(vals) == len(obj.elts):
                            for t, v in zip(obj.elts, vals):
                                if isinstance(t, ast.Name):
                                    guardar(t.id, v)
            elif (not es_clase and isinstance(nodo, ast.AnnAssign)
                    and isinstance(nodo.target, ast.Name) and nodo.value):
                # `x: float = 0.0` en una clase es un campo, no una constante
                guardar(nodo.target.id, nodo.value)
            elif isinstance(nodo, ast.ClassDef):
                recorrer(nodo.body, es_clase=True)   # atributos de clase

    recorrer(arbol.body)
    return out


def valor(txt):
    """El valor comparable, o None si no es un literal."""
    if txt is None:
        return None
    t = txt.strip()
    if not t:
        return None
    if t.endswith(")"):                     # Vector2(...), Color(...), tuple
        return None
    if " + " in t or " - " in t or " * " in t or " / " in t:
        return None                         # expresion
    t = re.sub(r"\btrue\b", "True", t)
    t = re.sub(r"\bfalse\b", "False", t)
    t = re.sub(r"\bnull\b", "None", t)
    if t.endswith(","):
        t = t[:-1]
    try:
        v = ast.literal_eval(t)
    except Exception:
        return None
    if isinstance(v, bool):
        return ("bool", v)
    if isinstance(v, (int, float)):
        return ("num", float(v))
    if isinstance(v, str):
        return ("str", v)
    if isinstance(v, (list, tuple)):
        try:
            return ("num", float(sum(v)))   # sumas de vectores, raro
        except Exception:
            return ("otro", tuple(v))
    return ("otro", v)


# --------------------------------------------------------------------------
# pares y comparacion
# --------------------------------------------------------------------------
def pares() -> list:
    """Todos los gemelos: mismo nombre relativo con .gd y .py."""
    gd, py = {}, {}
    for base, destino in ((GODOT, gd), (PY, py)):
        for raiz, _dirs, ficheros in os.walk(base):
            for f in ficheros:
                if f.endswith((".gd", ".py")):
                    rel = os.path.relpath(os.path.join(raiz, f), base)
                    rel = os.path.splitext(rel)[0].replace("\\", "/")
                    destino[rel] = os.path.join(raiz, f)
    out = []
    for rel in sorted(set(gd) & set(py)):
        out.append((rel, gd[rel], py[rel]))
    return out


def comparar(rel: str, p_gd: str, p_py: str, estricto: bool):
    """Devuelve (fallo, medidas_comparadas_ok, medidas_falladas)."""
    a, b = leer_gd(p_gd), leer_py(p_py)
    comunes = sorted(set(a) & set(b))

    def clasificar(faltan: set, otro: dict, lado: str):
        """Reparte las que faltan: declaradas, alias o de verdad."""
        solo, decl = [], []
        for n in sorted(faltan):
            if n in AUSENCIAS:
                decl.append(f"{n} (solo {lado}: {AUSENCIAS[n]})")
            else:
                par = (ALIAS.get(n) if ALIAS.get(n) in otro
                       else ALIAS_INV.get(n))
                if par in otro:
                    decl.append(f"{n} (alias: {n} <-> {par})")
                else:
                    solo.append(n)
        return solo, decl

    solo_gd, decl_gd = clasificar(set(a) - set(b), b, "GD")
    solo_py, decl_py = clasificar(set(b) - set(a), a, "PY")
    declaradas = decl_gd + decl_py
    malas, sin_leer = [], 0
    ok_med, mal_med = [], []
    print(f"\n{rel}.gd  vs  {rel}.py   "
          f"({len(comunes)} comunes, {len(solo_gd)} solo GD, "
          f"{len(solo_py)} solo PY)")
    for n in comunes:
        va, vb = valor(a[n]), valor(b[n])
        if va is None or vb is None:
            sin_leer += 1
            if n in MEDIDAS:
                mal_med.append(f"{n} (no legible: {a[n]!r} / {b[n]!r})")
            continue
        if n in DECLARADAS:
            print(f"    decl  {n:26s} {a[n]} / {b[n]}")
            continue
        if va[0] != vb[0]:
            igual = False
        elif va[0] == "num":
            igual = abs(va[1] - vb[1]) <= 1e-9   # 1,16 vs 1.1600000000000001
        else:
            igual = va[1] == vb[1]
        if igual:
            print(f"    OK    {n:26s} {a[n]}")
            if n in MEDIDAS:
                ok_med.append(n)
            continue
        malas.append((n, a[n], b[n]))
        if n in MEDIDAS:
            mal_med.append(f"{n} (gd {a[n]} != py {b[n]})")
    for n, x, y in malas:
        print(f"  DIFIERE {n:26s} gd = {x}   py = {y}")
    if sin_leer:
        print(f"    --    {sin_leer} constantes con valor no legible "
              f"(expresion), no comparadas")
    for d in declaradas:
        print(f"    decl  {d}")
    for n in sorted((set(solo_gd) | set(solo_py)) & MEDIDAS):
        mal_med.append(f"{n} (solo existe en un lado)")
    if solo_gd:
        print(f"    --    solo en GD: {', '.join(solo_gd)}")
    if solo_py:
        print(f"    --    solo en PY: {', '.join(solo_py)}")
    fallo = len(malas)
    if estricto:
        fallo += len(solo_gd) + len(solo_py)
    return fallo, ok_med, mal_med


# --------------------------------------------------------------------------
# la tabla de los 24 golpes, campo a campo
# --------------------------------------------------------------------------
def _literal_gd(path: str, nombre: str) -> str | None:
    """El literal completo de `const nombre := [...]`, aunque ocupe lineas.

    Vale para listas y para diccionarios: los dos casos son los que se
    vuelcan a mano en Godot (GOLPES, VZ_POR_GOLPE, TEXTO, CUENTA).
    """
    lineas = open(path, encoding="utf-8").read().split("\n")
    for i, l in enumerate(lineas):
        if not re.match(rf"^\s*const\s+{nombre}\b", l):
            continue
        j = min([p for p in (l.find("["), l.find("{")) if p >= 0],
                default=-1)
        if j < 0:
            return None
        trozo, k = l[j:], i
        while True:
            nivel, dentro = 0, False        # se recuenta TODO cada vuelta
            for c in trozo:
                if c in "[{":
                    nivel += 1
                    dentro = True
                elif c in "]}":
                    nivel -= 1
            if dentro and nivel <= 0:
                return trozo
            k += 1
            if k >= len(lineas):
                return None
            trozo += "\n" + lineas[k]
    return None


def _gd_a_py(txt: str) -> str:
    txt = re.sub(r"\btrue\b", "True", txt)
    txt = re.sub(r"\bfalse\b", "False", txt)
    return re.sub(r"\bnull\b", "None", txt)


def comparar_golpes() -> int:
    """24 golpes y VZ_POR_GOLPE: la tabla esta volcada a mano en Godot."""
    print("\n" + "=" * 70)
    print("  TABLA DE GOLPES: shots.gd contra shots.SHOTS")
    print("=" * 70)
    sys.path.insert(0, PY_PROY)
    try:
        from src.sim import shots
    except Exception as e:                       # pragma: no cover
        print(f"  FALLA no se puede importar shots.py: {e}")
        return 1
    fallos = 0

    txt = _literal_gd(os.path.join(GODOT, "sim", "shots.gd"), "GOLPES")
    if txt is None:
        print("  FALLA no se encuentra la constante GOLPES en shots.gd")
        return 1
    try:
        gd = ast.literal_eval(_gd_a_py(txt))
    except Exception as e:
        print(f"  FALLA el literal de GOLPES no se puede leer: {e}")
        return 1

    if len(gd) != len(shots.SHOTS):
        print(f"  FALLA nº de golpes: gd {len(gd)}  py {len(shots.SHOTS)}")
        fallos += 1

    campos = 0
    for g, p in zip(gd, shots.SHOTS):
        for campo in CAMPOS_GOLPE:
            if campo not in g:
                print(f"  FALLA golpe {g.get('idx')}: falta el campo {campo}")
                fallos += 1
                continue
            vg, vp = g[campo], getattr(p, campo, None)
            if isinstance(vg, float) or isinstance(vp, float):
                igual = (isinstance(vg, (int, float))
                         and isinstance(vp, (int, float))
                         and abs(float(vg) - float(vp)) <= 1e-6)
            else:
                igual = vg == vp
            campos += 1
            if not igual:
                print(f"  DIFIERE golpe {g.get('idx'):>2} {campo:8s} "
                      f"gd = {vg}   py = {vp}")
                fallos += 1
    if not fallos:
        print(f"    OK    {len(gd)} golpes x {len(CAMPOS_GOLPE)} campos = "
              f"{campos} valores identicos")

    # VZ_POR_GOLPE, que en Godot es una lista literal y en Python una
    # comprensension por ESCALA_VZ_ROM: se comparan los RESULTADOS.
    txt = _literal_gd(os.path.join(GODOT, "sim", "shots.gd"), "VZ_POR_GOLPE")
    if txt is None:
        print("  FALLA no se encuentra VZ_POR_GOLPE en shots.gd")
        return fallos + 1
    try:
        gv = ast.literal_eval(_gd_a_py(txt))
    except Exception as e:
        print(f"  FALLA el literal de VZ_POR_GOLPE no se puede leer: {e}")
        return fallos + 1
    pv = tuple(shots.VZ_POR_GOLPE)
    if len(gv) != len(pv):
        print(f"  FALLA VZ_POR_GOLPE: gd {len(gv)} valores, py {len(pv)}")
        fallos += 1
    else:
        malos = [(i, a, b) for i, (a, b) in enumerate(zip(gv, pv))
                 if abs(float(a) - float(b)) > 1e-6]
        for i, a, b in malos:
            print(f"  DIFIERE VZ_POR_GOLPE[{i}]  gd = {a}   py = {b}")
        fallos += len(malos)
        if not malos:
            print(f"    OK    VZ_POR_GOLPE: {len(gv)} valores identicos "
                  f"(la escala 0,75 del ROM esta en los dos)")
    return fallos


def comparar_llamadas() -> int:
    """Las 27 llamadas del arbitro: el ORDEN de la tabla del ROM.

    En Godot son indices (`const LINE_IN := 25`) y en Python los textos del
    enum `Call`.  El valor no se puede comparar, pero si el orden: si alguien
    reordena la lista de un lado, las llamadas se empiezan a mostrar con el
    texto equivocado.  Ademas se comparan `CUENTA`, que si es igual en los dos,
    y el texto del HUD contra el del enum.

    TEXTO_EXCEPTO: tres indices donde el HUD de Godot dice "FAULT" y el enum
    dice MIZU SHIBUKI / HITO DAKE KABE.  Esta declarado, no ocultado: si el
    ROM dice otra cosa, hay que corregirlo en los dos lados.
    """
    print("\n" + "=" * 70)
    print("  TABLA DE LLAMADAS: referee.gd contra referee.Call")
    print("=" * 70)
    sys.path.insert(0, PY_PROY)
    try:
        from src.sim import referee
    except Exception as e:                       # pragma: no cover
        print(f"  FALLA no se puede importar referee.py: {e}")
        return 1
    fallos = 0
    gd_path = os.path.join(GODOT, "sim", "referee.gd")
    a = leer_gd(gd_path)
    miembros = list(referee.Call.__members__.items())
    for pos, (nombre, _m) in enumerate(miembros):
        if nombre not in a:
            print(f"  FALLA {nombre}: no existe en referee.gd")
            fallos += 1
            continue
        v = valor(a[nombre])
        if v is None or v[0] != "num":
            print(f"  FALLA {nombre}: en GD no es un indice ({a[nombre]})")
            fallos += 1
        elif int(v[1]) != pos:
            print(f"  DIFIERE {nombre:20s} gd = {int(v[1]):>2}   "
                  f"py = {pos:>2} (posicion en el enum)")
            fallos += 1
    if not fallos:
        print(f"    OK    {len(miembros)} llamadas, el orden coincide")

    txt = _literal_gd(gd_path, "TEXTO")
    if txt is None:
        print("  FALLA no se encuentra la constante TEXTO en referee.gd")
        fallos += 1
    else:
        try:
            textos = ast.literal_eval(_gd_a_py(txt))
        except Exception as e:
            print(f"  FALLA el literal de TEXTO no se puede leer: {e}")
            fallos += 1
        else:
            if len(textos) != len(miembros):
                print(f"  FALLA TEXTO tiene {len(textos)} entradas y hay "
                      f"{len(miembros)} llamadas")
                fallos += 1
            else:
                # Cada texto del HUD debe ser el prefijo del texto del enum:
                # "SERVICE ZONE" delante de "SERVICE ZONE (LU)".  Si alguien
                # cambia dos entradas de sitio, aqui salta.
                malos = []
                for i, (nombre, m) in enumerate(miembros):
                    if i in TEXTO_EXCEPTO:
                        continue
                    if not str(m.value).startswith(str(textos[i])):
                        malos.append((i, nombre, textos[i], m.value))
                for i, nombre, t_gd, t_py in malos:
                    print(f"  DIFIERE TEXTO[{i}] {nombre:20s} "
                          f"gd = {t_gd!r}   py = {t_py!r}")
                    fallos += 1
                if not malos:
                    print(f"    OK    TEXTO: {len(textos)} entradas y todas "
                          f"son el prefijo de su llamada")

    c_gd = _literal_gd(gd_path, "CUENTA")
    if c_gd is None:
        print("  FALLA no se encuentra la constante CUENTA en referee.gd")
        fallos += 1
    else:
        try:
            cuenta_gd = ast.literal_eval(_gd_a_py(c_gd))
        except Exception as e:
            print(f"  FALLA el literal de CUENTA no se puede leer: {e}")
            fallos += 1
        else:
            cuenta_py = dict(referee.CUENTA)
            if cuenta_gd == cuenta_py:
                print(f"    OK    CUENTA: {cuenta_gd}")
            else:
                for k in sorted(set(cuenta_gd) | set(cuenta_py)):
                    if cuenta_gd.get(k) != cuenta_py.get(k):
                        print(f"  DIFIERE CUENTA[{k}]  "
                              f"gd = {cuenta_gd.get(k)}   "
                              f"py = {cuenta_py.get(k)}")
                fallos += 1
    return fallos


def comparar_cruzadas() -> int:
    """El mismo dato en un fichero distinto de cada mitad.

    `DIRECCIONES` vive en match.gd y en shots.py: los pares por nombre no lo
    ven, y si alguien cambia un angulo de un lado el golpe se va de
    direccion sin que salte ninguna puerta.
    """
    print("\n" + "=" * 70)
    print("  DATOS EN FICHEROS DISTINTOS")
    print("=" * 70)
    sys.path.insert(0, PY_PROY)
    fallos = 0
    for f_gd, n_gd, f_py, n_py in CRUZADAS:
        ruta_gd = os.path.join(GODOT, f_gd.replace("/", os.sep) + ".gd")
        txt = _literal_gd(ruta_gd, n_gd)
        if txt is None:
            print(f"  FALLA {n_gd} no se encuentra en {f_gd}.gd")
            fallos += 1
            continue
        try:
            # PI es de GDScript; aqui esta fuera de comillas siempre
            gd = ast.literal_eval(_gd_a_py(re.sub(r"\bPI\b", repr(math.pi),
                                                  txt)))
        except Exception as e:
            print(f"  FALLA {n_gd} de {f_gd}.gd no se puede leer: {e}")
            fallos += 1
            continue
        try:
            mod = __import__("src." + f_py.replace("/", "."),
                             fromlist=[n_py])
            py = getattr(mod, n_py)
        except Exception as e:
            print(f"  FALLA no se puede importar {f_py}.{n_py}: {e}")
            fallos += 1
            continue
        if not isinstance(gd, dict) or not isinstance(py, dict):
            print(f"  FALLA {n_gd}: gd={type(gd).__name__} "
                  f"py={type(py).__name__}")
            fallos += 1
            continue
        malos = 0
        for k in sorted(set(gd) | set(py)):
            if k not in gd or k not in py:
                print(f"  FALLA {n_gd}: la clave {k!r} solo esta en un lado")
                malos += 1
                continue
            vg, vp = gd[k], py[k]
            if isinstance(vg, (int, float)) and isinstance(vp, (int, float)):
                igual = abs(float(vg) - float(vp)) <= 1e-9
            else:
                igual = vg == vp
            if not igual:
                print(f"  DIFIERE {n_gd}[{k!r}]  gd = {vg}   py = {vp}")
                malos += 1
        if not malos:
            print(f"    OK    {f_gd}.{n_gd} == {f_py}.{n_py} "
                  f"({len(gd)} claves)")
        fallos += malos
    return fallos


def comparar_personajes() -> int:
    """Los 20 personajes, 16 campos cada uno: paletas incluidas.

    La tabla esta escrita a mano en las dos mitades (`_c(...)`), y es uno de
    los pocos datos del ROM que todavia no se han verificado contra el
    emulador.  Aqui lo que se comprueba es que las dos copias siguen siendo
    la misma, para que una edicion en un lado no se pierda en silencio.
    """
    print("\n" + "=" * 70)
    print("  PERSONAJES: characters.gd  contra  characters.C")
    print("=" * 70)
    sys.path.insert(0, PY_PROY)
    try:
        from src.sim import characters as ch
    except Exception as e:                            # pragma: no cover
        print(f"  FALLA no se puede importar characters.py: {e}")
        return 1
    gd_path = os.path.join(GODOT, "sim", "characters.gd")
    lineas = open(gd_path, encoding="utf-8").read().split("\n")
    trozo, dentro = None, False
    for i, l in enumerate(lineas):
        if not re.match(r"^\s*(static\s+)?func\s+lista\s*\(", l):
            continue
        j = next((k for k in range(i, len(lineas))
                  if "return [" in lineas[k]), None)
        if j is None:
            break
        trozo = lineas[j][lineas[j].find("["):]
        for k in range(j + 1, len(lineas)):
            if "]" in lineas[k]:
                trozo += "\n" + lineas[k][:lineas[k].find("]") + 1]
                dentro = True
                break
            trozo += "\n" + lineas[k]
        break
    if trozo is None or not dentro:
        print("  FALLA no se encuentra la funcion lista() en characters.gd")
        return 1
    # `_c(0, "AMY", ...)` y `Color8(250, 214, 176)`  ->  literales de Python
    txt = trozo.replace("_c(", "(").replace("Color8(", "(")
    try:
        gd = ast.literal_eval(txt)
    except Exception as e:
        print(f"  FALLA la tabla de characters.gd no se puede leer: {e}")
        return 1
    py = list(ch.C)
    if len(gd) != len(py):
        print(f"  FALLA personajes: gd {len(gd)}  py {len(py)}")
        return 1
    fallos = campos = 0
    for g, p in zip(gd, py):
        if len(g) != len(CAMPOS_PJ):
            print(f"  FALLA personaje {g[0] if g else '?'}: {len(g)} campos "
                  f"y se esperaban {len(CAMPOS_PJ)}")
            fallos += 1
            continue
        for nombre, vg in zip(CAMPOS_PJ, g):
            try:
                vp = getattr(p, nombre)
            except AttributeError:
                print(f"  FALLA el personaje no tiene el campo {nombre}")
                fallos += 1
                continue
            if isinstance(vg, float) or isinstance(vp, float):
                igual = (isinstance(vg, (int, float))
                         and isinstance(vp, (int, float))
                         and abs(float(vg) - float(vp)) <= 1e-6)
            elif isinstance(vg, (list, tuple)) and isinstance(vp, (list, tuple)):
                igual = tuple(vg) == tuple(vp)
            else:
                igual = vg == vp
            campos += 1
            if not igual:
                print(f"  DIFIERE personaje {g[0]:>2} {nombre:6s} "
                      f"gd = {vg}   py = {vp}")
                fallos += 1
    if not fallos:
        print(f"    OK    {len(gd)} personajes x {len(CAMPOS_PJ)} campos = "
              f"{campos} valores identicos")
    return fallos


def main(argv) -> int:
    estricto = "--estricto" in argv
    nombres = [a for a in argv if not a.startswith("--")]
    todo = pares()
    if not todo:
        print("no se ha encontrado ningun par de gemelos")
        return 1
    if nombres:
        todo = [p for p in todo if any(n in p[0] for n in nombres)]
        if not todo:
            print(f"nada que comparar con: {', '.join(nombres)}")
            return 1
    print("=" * 70)
    print("  CONSTANTES DE LOS GEMELOS: GDScript contra Python")
    print("=" * 70)
    fallos = 0
    vistas: set = set()
    falladas: list = []
    for rel, p_gd, p_py in todo:
        f, ok, mal = comparar(rel, p_gd, p_py, estricto)
        fallos += f
        vistas.update(ok)
        falladas.extend(mal)

    # Con filtro por nombre solo se mira ese trozo: no tiene sentido pedirle
    # al script que encuentre las 31 medidas si solo ha mirado `camera`.
    if not nombres:
        print("\n" + "=" * 70)
        print("  NUMEROS MEDIDOS EN EL ROM")
        print("=" * 70)
        pendientes = sorted(MEDIDAS - vistas
                            - {m.split(" ")[0] for m in falladas})
        for m in falladas:
            print(f"  FALLA {m}")
            fallos += 1
        for m in pendientes:
            print(f"  FALLA {m}: la constante medida no aparece en ningun par")
            fallos += 1
        if not fallos:
            print(f"    OK    {len(vistas)}/{len(MEDIDAS)} medidas presentes y "
                  f"iguales en las dos mitades")

    # Las tablas se comprueban siempre, tambien con filtro: son baratas y el
    # nombre del par no tiene por que ser "shots" para que interese GOLPES.
    fallos += comparar_golpes()
    fallos += comparar_llamadas()
    fallos += comparar_personajes()
    fallos += comparar_cruzadas()

    print("\n" + "=" * 70)
    if fallos:
        print(f"  {fallos} discrepancias entre las dos implementaciones")
        return 1
    print("  TODO IGUAL: las dos mitades usan los mismos numeros")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
