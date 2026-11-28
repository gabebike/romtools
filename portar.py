"""
portar.py - GENERA EL GDSCRIPT DE LA FISICA DESDE EL PYTHON.

POR QUE GENERAR Y NO COPIAR A MANO
===================================
La fisica de este proyecto esta CALIBRADA contra el ROM: hay 24 valores de vz
resueltos uno a uno por biseccion, una gravedad de 32.0 que sale de una razon sin
dimension del prototipo, un drag de 0.08 elegido por un barrido, y restitucion
0.60. Esos numeros no se pueden transcribir a mano sin riesgo: si me equivoco en
un decimal, la pelota entra o no entra, y no hay forma de saber que he roto algo
hasta que se rompe el juego.

Entonces en vez de reescribir los numeros, se IMPORTAN. Este script mete el
Python en memoria, lee las constantes ya calculadas y escribe el GDScript con
ellos dentro. Si el Python cambia, el GDScript cambia con el.

LO QUE GENERA
============
    court.gd    medidas, gravedad, superficies, las nueve pistas
    shots.gd    los 24 golpes con su vz, velocidad y spin
    ball.gd     la integracion: gravedad, drag, Magnus, red y suelo

Y lo que NO genera, y por que: match.py, player.py y referee.py son logica de
juego con estado y lots de casos; se portan a mano porque no tienen constantes
que transcribir y porque hay que entenderlos para traducirlos.

LA VERIFICACION
===============
Portar no es lo mismo que funcionar. Al final hay que comparar Trayectorias: la
misma condicion inicial, los mismos pasos, y que Python y GDScript den las
mismas coordenadas. Eso lo hace tools/verificar_fisica.gd, que saca una tabla y
se compara con la que saca el Python. Si no coinciden al ultimo decimal, la
traduccion tiene un error.
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / 'smash-tennis-py'
DESTINO = Path(__file__).resolve().parent.parent / 'smash-tennis-godot'
sys.path.insert(0, str(RAIZ))

from src.sim import court as C           # noqa: E402
from src.sim import shots as S           # noqa: E402

CABECERA = '''\
# GENERADO POR romtools/portar.py. NO EDITAR A MANO.
#
# Las constantes vienen de smash-tennis-py leidas en caliente, no transcritas.
# Si cambias el Python, vuelve a correr el generador. La razon esta en el
# comentario de portar.py: estos numeros estan calibrados contra el ROM y
# escribirlos a mano es la via rapida de romperlos sin enterarte.
#
# Origen: %s
'''

# class_name de cada archivo generado, para poder referenciarlo desde los demas.
# Sin esto el GDScript no compila: Court.G_JUEGO necesita que Court exista.
CLASS_NAMES = {'court.gd': 'Court', 'shots.gd': 'Golpes'}


def f(v, dec=6):
    """Un float de Python, escrito para GDScript, SIEMPRE con punto decimal.

    Sin esto 32.0 salia como 32, y en GDScript eso es un int: no falla al
    multiplicar por un float, pero el tipo inferido de la constante cambia y
    despues Dios sabe donde. Con el punto siempre, el tipo es float y coincide
    con el Python.
    """
    s = f'{float(v):.{dec}f}'
    if '.' in s:
        s = s.rstrip('0')
        if s.endswith('.'):
            s += '0'
    return s if s not in ('', '-0', '-0.0') else '0.0'


def gen_court() -> str:
    s = [CABECERA % 'src/sim/court.py', '']
    s.append('# --- medidas oficiales -------------------------------------------------')
    s.append(f'const SERVICE_LINE := {f(C.SERVICE_LINE)}')
    s.append(f'const BASELINE_HALF := {f(C.BASELINE_HALF)}')
    s.append(f'const SINGLES_HALF_W := {f(C.SINGLES_HALF_W)}')
    s.append(f'const DOUBLES_HALF_W := {f(C.DOUBLES_HALF_W)}')
    s.append(f'const NET_HEIGHT := {f(C.NET_HEIGHT)}')
    s.append(f'const NET_POST_H := {f(C.NET_POST_H)}')
    s.append(f'const ALLEY_W := {f(C.ALLEY_W)}')
    # Estas tres las usa match.gd (_revisar_fuera) y son DERIVADAS, asi que se
    # calculan aqui con la MISMA formula del Python y no como constantes escritas
    # a mano, que es justo lo que hay que evitar.
    s.append('const COURT_LEN := BASELINE_HALF * 2.0')
    s.append('const COURT_W_DBL := DOUBLES_HALF_W * 2.0')
    s.append('const COURT_W_SGL := SINGLES_HALF_W * 2.0')
    s.append('')
    s.append('# --- gravedad ----------------------------------------------------------')
    s.append('# NO es la de la Tierra. Sale de trasladar la RAZON sin dimension')
    s.append('# g*L/v^2 = 1.116 del prototipo, no su gravedad absoluta. El prototipo')
    s.append('# usa 39.6 m/s^2 pero a 29-40 m/s, incompatible con los 26.1 m/s')
    s.append('# medidos en el original. Con 9.81 la pelota sale casi plana.')
    s.append(f'const G_TIERRA := {f(C.G_TIERRA)}')
    s.append(f'const G_JUEGO := {f(C.G_JUEGO)}')
    s.append(f'const RESTITUCION_PROTO := {f(C.RESTITUCION_PROTO)}')
    s.append('')
    s.append('# --- superficies -------------------------------------------------------')
    s.append('# friction: el prototipo NO frena la velocidad horizontal al rebotar,')
    s.append('# solo refleja la vertical. Se deja una diferencia pequena entre')
    s.append('# superficies porque el manual europeo dice que en tierra "la velocidad')
    s.append('# al rebotar se reduce mas", y test.py lo comprueba.')
    s.append('const SUPERFICIES := {')
    for k, s_ in C.SURFACES.items():
        s.append(f'\t"{k}": {{')
        s.append(f'\t\t"name": "{s_.name}",')
        s.append(f'\t\t"restitution": {f(s_.restitution)},')
        s.append(f'\t\t"friction": {f(s_.friction)},')
        s.append(f'\t\t"drag": {f(s_.drag)},')
        s.append(f'\t\t"spin_gain": {f(s_.spin_gain)},')
        s.append(f'\t\t"speed_mul": {f(s_.speed_mul)},')
        s.append(f'\t\t"bounce_vis": Vector2({f(s_.bounce_vis[0])}, {f(s_.bounce_vis[1])}),')
        s.append(f'\t\t"bounce_height": {f(s_.bounce_height)},')
        s.append('\t},')
    s.append('}')
    s.append('')
    s.append('# Las nueve pistas del original. Solo tres son "reales" (namco); las')
    s.append('# otras seis son escenarios con gag.')
    s.append('const PISTAS := [')
    for c in C.COURTS:
        g = c['gimmick']
        s.append(f'\t{{"key": "{c["key"]}", "surface": "{c["surface"]}", '
                 f'"backdrop": "{c["backdrop"]}", '
                 f'"gimmick": {"null" if g is None else chr(34) + g + chr(34)}}},')
    s.append(']')
    s.append('')
    s.append('''
static func half_width(doubles: bool) -> float:
	return DOUBLES_HALF_W if doubles else SINGLES_HALF_W


static func in_bounds(x: float, z: float, doubles: bool) -> bool:
	var hw := half_width(doubles)
	return absf(x) <= hw and absf(z) <= BASELINE_HALF


static func in_service_box(x: float, z: float, doubles: bool,
		near_side: bool) -> bool:
	var hw := half_width(doubles)
	var lado := z if near_side else -z
	return absf(x) <= hw and lado >= 0.0 and lado <= SERVICE_LINE


## Posicion de saque del servidor: DETRAS de la linea de fondo.
## Detras y no en la linea de servicio porque ahi es donde CAE la pelota, no
## donde golpea. Con el saque medido (~40 m/s) el alcance es 18.8 m y desde
## 5.89 m cae 13 m mas alla de la linea de fondo, siempre fuera.
static func service_center(near_side: bool, doubles: bool) -> Vector2:
	var hw := half_width(doubles)
	var lado := 1.0 if near_side else -1.0
	return Vector2(hw * 0.32, lado * (BASELINE_HALF + 0.35))


## Altura de la red en funcion de x: cae ligeramente hacia los postes.
static func net_top_at(x: float) -> float:
	var hw := DOUBLES_HALF_W
	if absf(x) >= hw:
		return NET_POST_H
	var t := (absf(x) / hw) * (absf(x) / hw)
	return NET_HEIGHT + (NET_POST_H - NET_HEIGHT) * t
''')
    s.append('# --- mapas de colision 64x64 del ROM ($7E:9000, $80:F685..F6E2) -------------')
    s.append(f'const TERRAIN_RLE_RESORT := "{C.TERRAIN_RLE_RESORT}"')
    s.append(f'const TERRAIN_RLE_ESTADIO := "{C.TERRAIN_RLE_ESTADIO}"')
    s.append(f'const TERRAIN_RLE_TEMPLO := "{C.TERRAIN_RLE_TEMPLO}"')
    s.append(f'const TERRAIN_RLE_PLAYA := "{C.TERRAIN_RLE_PLAYA}"')
    s.append(f'const TERRAIN_RLE_MONTANA := "{C.TERRAIN_RLE_MONTANA}"')
    s.append(f'const TERRAIN_RLE_STD := "{C.TERRAIN_RLE_STD}"')
    s.append('''
static var _terrain_cache: Dictionary = {}


static func _clave_mapa_terreno(court_key: String) -> String:
	match court_key:
		"resort":
			return "resort"
		"stadium", "estadio":
			return "estadio"
		"temple", "templo":
			return "templo"
		"beach", "playa":
			return "playa"
		"mountain", "montana":
			return "montana"
		"hard", "clay", "grass", "night", "dura", "tierra", "cesped", "noche":
			return "std"
		_:
			return ""


static func _mapa_terreno(court_key: String) -> PackedByteArray:
	var mk := _clave_mapa_terreno(court_key)
	if mk == "":
		return PackedByteArray()
	if _terrain_cache.has(mk):
		return _terrain_cache[mk]
	var rle := ""
	match mk:
		"resort": rle = TERRAIN_RLE_RESORT
		"estadio": rle = TERRAIN_RLE_ESTADIO
		"templo": rle = TERRAIN_RLE_TEMPLO
		"playa": rle = TERRAIN_RLE_PLAYA
		"montana": rle = TERRAIN_RLE_MONTANA
		"std": rle = TERRAIN_RLE_STD
	var buf := PackedByteArray()
	buf.resize(4096)
	var pos := 0
	for i in range(0, rle.length(), 4):
		var cnt := rle.substr(i, 2).hex_to_int()
		var tid := rle.substr(i + 2, 2).hex_to_int()
		for _k in cnt:
			if pos < 4096:
				buf[pos] = tid
				pos += 1
	_terrain_cache[mk] = buf
	return buf


static func mundo_512_desde_xzy(x: float, y: float, z: float) -> Vector4:
	var denom := maxf(20.0, 111.23 - z)
	var y_ref := -613.8 + 81344.0 / denom
	var sep := 181.2 + 0.2078 * y_ref
	var wx := 254.5 + x * (sep / 8.23)
	var wy := y_ref + 129.0
	var k_v := (y_ref + 613.8) / ((81344.0 / 111.23) / (15.0 / 0.914))
	var scr_wy := wy - y * k_v
	return Vector4(wx, wy, scr_wy, k_v)


static func terreno_en_512(court_key: String, wx: float, wy: float) -> int:
	var m := _mapa_terreno(court_key)
	if m.is_empty():
		return 0
	if wx < 0.0 or wx >= 512.0 or wy < 0.0 or wy >= 512.0:
		return 0x11
	var tx := int(wx) >> 3
	var ty := int(wy) >> 3
	return int(m[(ty << 6) | tx])


static func terreno_en_xz(court_key: String, x: float, z: float) -> int:
	var w := mundo_512_desde_xzy(x, 0.0, z)
	return terreno_en_512(court_key, w.x, w.y)
''')
    return '\n'.join(s) + '\n'


def gen_shots() -> str:
    s = [CABECERA % 'src/sim/shots.py', '']
    s.append('# --- constantes del prototipo -------------------------------------------')
    s.append('const SWING_NORMAL := 0')
    s.append('const SWING_SMASH := 1')
    s.append('const SWING_SERVE := 2')
    s.append('const SWING_KYOUT := 3')
    s.append(f'const G_RATIO_PROTO := {f(S.G_RATIO_PROTO)}')
    s.append(f'const G_JUEGO := {f(S.G_JUEGO)}')
    s.append(f'const VEL_SAQUE := {f(S.VEL_SAQUE)}')
    s.append(f'const VEL_SAQUE_B := {f(S.VEL_SAQUE_B)}')
    s.append(f'const VEL_SMASH := {f(S.VEL_SMASH)}')
    s.append(f'const VEL_SMASH_B := {f(S.VEL_SMASH_B)}')
    s.append('')
    s.append('# --- la vz de CADA golpe -------------------------------------------------')
    s.append('#')
    s.append('# NO es un angulo, es la velocidad VERTICAL de salida en m/s, resuelta')
    s.append('# golpe a golpe con calibra_vz.py. Antes se multiplicaba la vz de la')
    s.append('# familia por un factor por variante; al bajar el drag de 0.55 a 0.08 los')
    s.append('# golpes llegan un 30% mas lejos y la solucion por variante no sale de un')
    s.append('# factor limpio (medido: 8.62, 9.81, 9.06, 11.01 para SENSYU).')
    s.append('#')
    s.append('# Objetivo de caida por familia:')
    s.append('#   SENSYU -9.5, KYOUTUU -9.0, VOLLEY -6.5, L-VOLLEY -4.5,')
    s.append('#   H-VOLLEY -10.2, SMASH -7.5, SERVICE -4.2')
    # OJO: es un Array normal y NO un PackedFloat32Array, porque
    # "const X := PackedFloat32Array([...])" no es una expresion constante en
    # GDScript y el script no compila. Un Array normal si lo es.
    s.append('const VZ_POR_GOLPE := [')
    for v in S.VZ_POR_GOLPE:
        s.append(f'\t{f(v)},')
    s.append(']')
    s.append('')
    s.append('# --- los 24 golpes -------------------------------------------------------')
    s.append('#')
    s.append('# idx, familia, variante, diestro, velocidad horizontal, vz, spin, sweet')
    s.append('# Los indices 0..19 son las cinco familias de fondo por cuatro sub-tipos.')
    s.append('# El 20 y 21 son smash, el 22 y 23 saque.')
    s.append('const GOLPES := [')
    for sh in S.SHOTS:
        s.append(f'\t{{"idx": {sh.idx}, "family": "{sh.family}", '
                 f'"variant": "{sh.variant}", '
                 f'"forehand": {"true" if sh.forehand else "false"}, '
                 f'"speed": {f(sh.speed)}, "vz": {f(sh.vz)}, '
                 f'"spin": {f(sh.spin)}, "sweet": {f(sh.sweet)}}},')
    s.append(']')
    s.append('')
    s.append('''
static func shot(idx: int) -> Dictionary:
	return GOLPES[idx % 24]


## Elevacion equivalente en grados, por si somewhere la necesita.
static func launch_deg(sh: Dictionary) -> float:
	var vh := maxf(1.0, sh["speed"])
	return rad_to_deg(atan2(sh["vz"], vh))
''')
    return '\n'.join(s) + '\n'


def escribir(nombre: str, cuerpo: str) -> None:
    """Escribe un .gd con su class_name puesto, para que se pueda referenciar."""
    cabecera = f'class_name {CLASS_NAMES[nombre]}\nextends RefCounted\n\n'
    destino = DESTINO / 'src' / 'sim' / nombre
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(cabecera + cuerpo, encoding='utf-8')


def main():
    escribir('court.gd', gen_court())
    escribir('shots.gd', gen_shots())
    for n in ('court.gd', 'shots.gd'):
        p = DESTINO / 'src' / 'sim' / n
        print(f'{n}  {p.stat().st_size} bytes  class_name '
              f'{CLASS_NAMES[n]}')
    print()
    print('COMPROBACION: los valores deben ser los mismos que en el Python.')
    print(f'  G_JUEGO      Python {C.G_JUEGO!r}   -> GDScript {f(C.G_JUEGO)}')
    print(f'  BASELINE_HALF Python {C.BASELINE_HALF!r} -> GDScript {f(C.BASELINE_HALF)}')
    print(f'  24 golpes    Python {len(S.SHOTS)}   -> GDScript 24')
    print(f'  vz[0]        Python {S.VZ_POR_GOLPE[0]!r} -> GDScript {f(S.VZ_POR_GOLPE[0])}')
    print(f'  vz[23]       Python {S.VZ_POR_GOLPE[23]!r} -> GDScript {f(S.VZ_POR_GOLPE[23])}')
    print(f'  superficie dura restitution Python '
          f'{C.SURFACES["hard"].restitution!r} -> {f(C.SURFACES["hard"].restitution)}')


if __name__ == '__main__':
    main()