"""anim_exporta.py - POSES Y SECUENCIAS DE ANIMACION DEL ROM, POR FRAME.

De la sonda anim_jug.lua (partido Com vs Com en testrunner) se tienen, por
CADA frame del partido:

    f<NNNNN>.png    captura 256x224 (fichero N)
    oam.bin         <u32 le frame><544 bytes>  por frame (registro N)
    cgram.bin       <u32 le frame><512 bytes>  por frame (registro N)
    vramobj.bin     <u32 le frame><4096 bytes de 0x8000> CADA frame: los
                    tiles 0-127 (cuerpos de jugadores) CHURREAN entre
                    checkpoints (medido: 535-950 bytes); sin este volcado
                    por frame los jugadores salian a ~35 %
    vram_f*.bin     65536 bytes (TIPO 17, el del render; HALLAZGOS 12.2),
                    checkpoints cada 3000 frames
    vram1_f*.bin    tipo 1 en el mismo frame (contraste, NO usar)
    diario.txt      navegacion + si la VRAM ha cambiado

LOS DOS STREAMS VAN A VELOCIDADES DISTINTAS (medido 2026-10-14)
==============================================================
Los PNG vienen en PARES IDENTICOS (f5000==f5001, f5002==f5003, ... 0 px de
diferencia) mientras la OAM cambia CADA registro (11-32 bytes): la captura
del testrunner avanza a ~30 Hz y la lectura de OAM a 60 Hz.  La OAM es la
verdad del juego: reconstruir los registros 4998..5002 muestra la pelota y
los jugadores moviendose EN CADA registro.  Y la paridad de los pares de
PNG DERIVA en el partido (regla F par -> registro F-1 vale hasta ~8001,
luego F-2 hasta ~24001, luego vuelve; medido en 16 frames repartidos).

Por eso la validacion es POR PNG con BUSQUEDA: para el fichero F se
reconstruyen los registros candidatos F-1 y F-2 y se queda el mejor
(la captura que muestra ese PNG es la de uno de los dos).  Las POSES salen
de TODOS los registros (linea de tiempo del juego a 60 Hz); los registros
cuya pantalla nunca aparece en ningun PNG (la mitad) quedan sin cotejo
directo pero entre dos validados al 100 % (continuidad, revisable en la
galeria).

FASE y VRAM: ver HALLAZGOS 15.2/15.3 (tipo 17 obligatorio; con tipo 1 la
reconstruccion es ruido 1,97 %).

Los frames se clasifican al validar (muestreo completo medido 2155-32149):
  * cotejable (>=50 %): 99,0 % de los frames, media 97,99 %.  Las caidas
    al 85-99 % son el HUD/escenarios tapando sprites con prioridad de BG
    (p. ej. el panel "TOTAL" tapa los linieres del borde x252): solo OBJ
    no puede reproducirlo sin decodificar BG.
  * descartado (<50 %): 1,0 % de los frames; pantallas del atract
    (CHANGE COURT, marcador, intros de lounge) con BG opaco que esconde
    todos los OBJ.  No cuentan en la media; si los cotejables bajan del
    70 % o la media baja de --minval, NO se exporta.
  * La puerta temprana (400 frames) solo aborta catástrofes (<60 %).

Este script:

   1. Reconstruye la capa OBJ de cada frame con la receta YA VERIFICADA
      (sprites_rom.py): tamano grande 16x16, base 0x8000, gap 0x4000, fila
      de abajo +16, paleta CGRAM 128+p*16, indice bajo encima.  La
      reconstruccion se COTEJA contra la captura: si la media de los
      frames cotejables es menor que --minval, NO se exporta nada (medir, no suponer).
   2. Agrupa los objetos en INSTANCIAS (union-find por proximidad de
      rectangulos) y clasifica: pelota, sombra, borde (linieres), y los dos
      jugadores con memoria temporal (en vista lateral nunca cruzan;
      cerca = y1 mayor; cerca = de espaldas, lejos = de cara).
   3. Extrae la POSE de cada jugador POR LADO por registro (reconstruccion
      aislada del grupo -> recorte ajustado al bbox -> hash) y las
      secuencias con su duracion en frames (RLE, se cortan en huecos).
   4. Detecta los GOLPES por inversion de vx de la pelota en pantalla
      (no hay paredes: vx solo se invierte al golpear) y los puntos por
      presencia/ausencia de la pelota.

Salida (romtools/salida/anim/):
    poses/p<hash>.png     cada pose unica, tal cual la pinto la SNES (RGBA)
    galeria.png           contacto con identificador + usos para revision
    anim.json             secuencias + golpes + pelota + validaciones
    valida.txt            % de cotejo por frame (resumen + fallos)

USO
===
    python -u anim_exporta.py                     # la carpeta por defecto
    python -u anim_exporta.py --probar            # cotejo contra Example
    python -u anim_exporta.py --desde=N --hasta=M  # trozo
    python -u anim_exporta.py --minval=97         % minima para exportar
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

AQUI = Path(__file__).resolve().parent
DATOS = Path(r"K:\Documents\Mesen2\LuaScriptData\anim_jug")
SALIDA = AQUI / "salida" / "anim"
EXAMPLE = Path(r"K:\Documents\Mesen2\LuaScriptData\Example")

ANCHO, ALTO = 256, 224

# receta de sprites_rom.py, MEDIDA (100,00 % contra Example/pantalla6_f1.png)
BASE_BUENA = 0x8000
GAP_BUENO = 0x4000
FILA_ENTRE_FILAS = 16


# ----------------------------------------------------------------- oam/tiles
def objetos(oam: bytes):
    """Los 128 objetos con la tabla alta aplicada (misma receta que sprites_rom)."""
    out = []
    for i in range(128):
        x, y, tile, attr = oam[i * 4:i * 4 + 4]
        alto = oam[512 + i // 4]
        x |= ((alto >> ((i % 4) * 2)) & 1) << 8
        grande = (alto >> ((i % 4) * 2 + 1)) & 1
        out.append(dict(
            idx=i, x=x, y=y, tile=tile | ((attr & 1) << 8),
            pal=(attr >> 1) & 7, pri=(attr >> 4) & 3,
            hflip=(attr >> 6) & 1, vflip=(attr >> 7) & 1,
            grande=grande, attr=attr, yb=alto))
    return out


def rect(o: dict) -> tuple[int, int, int, int]:
    """(x0, y0, x1, y1) INCLUSIVO del objeto; tamano 8 u 16 segun su bit."""
    lado = 16 if o["grande"] else 8
    return (o["x"], o["y"], o["x"] + lado - 1, o["y"] + lado - 1)


class Tiles:
    """Decodificador de tiles 4bpp con cache (la VRAM solo cambia de checkpoint)."""

    def __init__(self, vram: bytes):
        self.vram = vram
        self.cache: dict[int, np.ndarray | None] = {}

    def tile(self, addr: int) -> np.ndarray | None:
        if addr in self.cache:
            return self.cache[addr]
        px = None
        if 0 <= addr and addr + 32 <= len(self.vram):
            d = self.vram[addr:addr + 32]
            px = np.zeros((8, 8), dtype=np.uint8)
            for fila in range(8):
                b0, b1 = d[fila * 2], d[fila * 2 + 1]
                b2, b3 = d[fila * 2 + 16], d[fila * 2 + 17]
                for c in range(8):
                    bit = 7 - c
                    px[fila, c] = (((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1) |
                                   (((b2 >> bit) & 1) << 2) | (((b3 >> bit) & 1) << 3))
        self.cache[addr] = px
        return px

    def de_tile(self, tile: int) -> np.ndarray | None:
        return self.tile(BASE_BUENA + (tile & 0xFF) * 32 +
                         (tile >> 8) * GAP_BUENO)


def tiles_de(lado_x: int, lado_y: int, tile: int):
    """Indices de tile del objeto (fila de abajo a +16, receta medida)."""
    out = []
    for fy in range(lado_y // 8):
        for fx in range(lado_x // 8):
            out.append((fx, fy, tile + fy * FILA_ENTRE_FILAS + fx))
    return out


def pintar_con_dueno(objs, tiles: Tiles, cgram: bytes, solo_idx: set | None = None):
    """(rgb, mascara, dueno) de la capa RGBA 256x224 (SOLO objetos indicados).

    Pinta de 127 a 0 para que el indice bajo quede encima (hardware SNES);
    dueno[pixel] = idx del ultimo objeto que lo pinto (= el visible).
    """
    rgb = np.zeros((ALTO, ANCHO, 3), dtype=np.uint8)
    mask = np.zeros((ALTO, ANCHO), dtype=bool)
    dueno = np.full((ALTO, ANCHO), -1, dtype=np.int16)
    pals: dict[int, np.ndarray] = {}
    for o in reversed(objs):
        if solo_idx is not None and o["idx"] not in solo_idx:
            continue
        if not (o["tile"] or o["pal"] or (o["yb"] & 0xFC)):
            continue
        lado = 16 if o["grande"] else 8
        if o["pal"] not in pals:
            pals[o["pal"]] = paleta_rgba_local(cgram, o["pal"])
        col = pals[o["pal"]]
        rej = np.zeros((lado, lado), dtype=np.uint8)
        vacio = True
        for fx, fy, t in tiles_de(lado, lado, o["tile"]):
            pat = tiles.de_tile(t)
            if pat is None:
                continue
            rej[fy * 8:fy * 8 + 8, fx * 8:fx * 8 + 8] = pat
            vacio = False
        if vacio:
            continue
        if o["vflip"]:
            rej = rej[::-1, :]
        if o["hflip"]:
            rej = rej[:, ::-1]
        vy, vx = np.nonzero(rej)
        if vy.size == 0:
            continue
        sy = o["y"] + vy
        sx = o["x"] + vx
        ok = (sx >= 0) & (sx < ANCHO) & (sy >= 0) & (sy < ALTO)
        if not ok.any():
            continue
        sy, sx = sy[ok], sx[ok]
        vals = rej[vy[ok], vx[ok]]
        rgb[sy, sx] = col[vals]
        mask[sy, sx] = True
        dueno[sy, sx] = o["idx"]
    return rgb, mask, dueno


def pintar_entradas(objs, tiles: Tiles, cgram: bytes, solo_idx: set | None = None):
    """(rgb, mascara); envoltura de pintar_con_dueno para quien no necesita dueno."""
    rgb, mask, _ = pintar_con_dueno(objs, tiles, cgram, solo_idx)
    return rgb, mask


def paleta_rgba_local(cgram: bytes, p: int) -> np.ndarray:
    out = np.zeros((16, 3), dtype=np.uint8)
    base = 128 + p * 16
    for k in range(16):
        i = (base + k) * 2
        w = cgram[i] | (cgram[i + 1] << 8)
        r, g, b = w & 31, (w >> 5) & 31, (w >> 10) & 31
        out[k] = ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2))
    return out


# --------------------------------------------------------------- leer logs
def leer_registros(ruta: Path, tam_cuerpo: int) -> dict[int, bytes]:
    """<u32 le frame><cuerpo> repetido -> {frame: cuerpo}."""
    data = ruta.read_bytes()
    out = {}
    paso = 4 + tam_cuerpo
    for i in range(0, len(data) - paso + 1, paso):
        f = int.from_bytes(data[i:i + 4], "little")
        cuerpo = data[i + 4:i + 4 + tam_cuerpo]
        if len(cuerpo) == tam_cuerpo:
            out[f] = cuerpo
    return out


def checkpoints_vram(dir_: Path) -> list[tuple[int, bytes]]:
    """[(frame, vram)] de los vram_f*.bin, ordenados (el tipo 1 va aparte)."""
    out = []
    for p in sorted(dir_.glob("vram_f*.bin")):
        try:
            f = int(p.stem.split("_f")[1])
        except (IndexError, ValueError):
            continue
        b = p.read_bytes()
        if len(b) == 65536:
            out.append((f, b))
    out.sort()
    return out


def vram_para(frame: int, cks: list[tuple[int, bytes]]) -> bytes:
    """La VRAM del checkpoint mas cercano a ese frame."""
    return min(cks, key=lambda t: abs(t[0] - frame))[1]


# ------------------------------------------------------------ instancias
def agrupar(objs):
    """Union-find por proximidad de rectangulos (distancia <= 1 px).

    Los objetos de UN personaje forman un bloque continuo en pantalla; la
    pelota y su sombra, sueltas.  Devuelve listas de indices.
    """
    usados = [o for o in objs
              if (o["tile"] or o["pal"] or (o["yb"] & 0xFC))
              and not (o["x"] >= ANCHO or o["y"] >= ALTO)]
    n = len(usados)
    padre = list(range(n))

    def find(a):
        while padre[a] != a:
            padre[a] = padre[padre[a]]
            a = padre[a]
        return a

    def unir(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            padre[rb] = ra

    rects = [rect(o) for o in usados]
    for i in range(n):
        for j in range(i + 1, n):
            xi0, yi0, xi1, yi1 = rects[i]
            xj0, yj0, xj1, yj1 = rects[j]
            if (xi0 - 1 <= xj1 and xj0 - 1 <= xi1 and
                    yi0 - 1 <= yj1 and yj0 - 1 <= yi1):
                unir(i, j)
    grupos: dict[int, list[int]] = {}
    for i in range(n):
        grupos.setdefault(find(i), []).append(usados[i]["idx"])
    return list(grupos.values())


def instancias_frame(rgb, dueno, grupos):
    """Una instancia por grupo: mascara por dueno + caja ajustada + media."""
    out = []
    for g in grupos:
        sel = np.isin(dueno, np.asarray(g, dtype=np.int16))
        n = int(sel.sum())
        if not n:
            continue
        ys, xs = np.nonzero(sel)
        cols = rgb[sel]
        out.append(dict(
            idx=list(g), px=n,
            caja=(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())),
            media=tuple(int(v) for v in cols.mean(axis=0))))
    out.sort(key=lambda d: -d["px"])
    return out


def clasificar(info):
    """Etiqueta cada instancia: pelota / sombra / borde / cand (jugador) / otro."""
    for d in info:
        r, g, b = d["media"]
        x0, y0, x1, y1 = d["caja"]
        if d["px"] <= 110:
            if r > 150 and g > 130 and b < 90:
                d["tipo"] = "pelota"
            elif max(r, g, b) < 100 and (max(r, g, b) - min(r, g, b)) < 55:
                d["tipo"] = "sombra"
            else:
                d["tipo"] = "otro"
        elif x0 <= 3 or x1 >= 252:
            d["tipo"] = "borde"          # linier/jueces de linea fijos
        elif d["px"] >= 150:
            d["tipo"] = "cand"
        else:
            d["tipo"] = "otro"
    return info


def _centro(caja):
    return ((caja[0] + caja[2]) / 2.0, (caja[1] + caja[3]) / 2.0)


def asignar_lados(cands, estado):
    """Reparte los candidatos entre 'cerca' y 'lejos' con memoria temporal.

    estado = {'cerca': caja_previa|None, 'lejos': caja_previa|None}
    En vista lateral los jugadores NUNCA cruzan: cerca = y1 mayor.
    Devuelve (cerca_inst|None, lejos_inst|None, resto_libres).
    """
    libre = list(cands)
    res = {"cerca": None, "lejos": None}

    if estado["cerca"] is None and estado["lejos"] is None and libre:
        # arranque: los dos mas grandes; el de y1 mayor es el de cerca
        cs = sorted(libre, key=lambda d: -d["px"])[:2]
        for d in cs:
            libre.remove(d)
        if len(cs) == 1:
            lado = "cerca" if cs[0]["caja"][3] > 110 else "lejos"
            res[lado] = cs[0]
        else:
            cs.sort(key=lambda d: d["caja"][3])
            res["lejos"], res["cerca"] = cs[0], cs[1]
    else:
        for lado in ("cerca", "lejos"):
            prev = estado[lado]
            if prev is None or not libre:
                continue
            pc = _centro(prev)
            d = min(libre, key=lambda c: (_centro(c["caja"])[0] - pc[0]) ** 2 +
                                         (_centro(c["caja"])[1] - pc[1]) ** 2)
            dc = _centro(d["caja"])
            dist2 = (dc[0] - pc[0]) ** 2 + (dc[1] - pc[1]) ** 2
            if dist2 <= 70 ** 2:
                res[lado] = d
                libre.remove(d)
        # sin pareja cercana: PERDER la referencia (puede ser un corte de
        # escena: CHANGE COURT en medio del partido deja la referencia
        # lejisima y el lado se quedaria clavado) para que el rescate por
        # orden funcione
        for lado in ("cerca", "lejos"):
            if res[lado] is None and estado[lado] is not None:
                estado[lado] = None
        # si un lado se habia perdido, recolocarlo con lo que quede
        for lado in ("cerca", "lejos"):
            if res[lado] is None and estado[lado] is None and libre:
                # sin referencia: cerca = y1 mayor entre los libres
                if lado == "cerca":
                    d = max(libre, key=lambda c: c["caja"][3])
                else:
                    d = min((c for c in libre if c is not res["cerca"]),
                            key=lambda c: c["caja"][3], default=None)
                if d is not None:
                    res[lado] = d
                    libre.remove(d)
    # CONTROL DE INVARIANT (medido: swap real en f24980, 370 hashes en los
    # dos lados): en vista lateral los MEDIOS de la cancha no se solapan en
    # pantalla, asi que los pies de cerca (fondo) SIEMPRE tienen y1 mayor
    # que los de lejos; la camara panora mica mueve a los dos juntos.  Si el
    # emparejamiento temporal los cruzo (jugadores juntos en pantalla tras
    # un hueco), se intercambian aqui.
    if res["cerca"] is not None and res["lejos"] is not None:
        if res["cerca"]["caja"][3] < res["lejos"]["caja"][3]:
            res["cerca"], res["lejos"] = res["lejos"], res["cerca"]
    return res["cerca"], res["lejos"], libre


# ---------------------------------------------------------------- poses
def pose_de(rgb_g, mask_g):
    """Recorte ajustado al bbox + hash sha1 (12 hex) de la pose RGBA."""
    ys, xs = np.nonzero(mask_g)
    if ys.size == 0:
        return None, None
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    crop = rgb_g[y0:y1 + 1, x0:x1 + 1]
    alpha = (mask_g[y0:y1 + 1, x0:x1 + 1] * 255).astype(np.uint8)
    rgba = np.dstack([crop, alpha])
    h = hashlib.sha1(rgba.tobytes()).hexdigest()[:12]
    return h, rgba


def runs_rle(pares):
    """[(pose, f0, dur)] cortando en huecos (frame no presente) o cambio."""
    runs = []
    cur = None
    for f, ph in pares:
        if ph is None:
            if cur:
                runs.append(cur)
            cur = None
            continue
        if cur and cur[0] == ph and f == cur[1] + cur[2]:
            cur[2] += 1
        else:
            if cur:
                runs.append(cur)
            cur = [ph, f, 1]
    if cur:
        runs.append(cur)
    return runs


def golpes_de_pelota(track):
    """Inversiones de vx entre frames consecutivos (sin paredes -> golpe).

    track = [(f, cx, cy)] ordenado.  Salta huecos de <=3 frames.
    """
    golpes = []
    for i in range(1, len(track)):
        f0, x0, y0 = track[i - 1]
        f1, x1, y1 = track[i]
        if f1 - f0 > 3:
            continue
        vx = x1 - x0
        if i + 1 < len(track):
            f2, x2, _ = track[i + 1]
            if f2 - f1 > 3:
                continue
            vx2 = x2 - x1
            if vx * vx2 < 0 and abs(vx) >= 1.5 and abs(vx2) >= 1.5:
                golpes.append(dict(f=f1, x=x1, y=y1, vx_antes=vx, vx_despues=vx2))
    return golpes


def puntos_de_pelota(track, hueco=8):
    """Intervalos de presencia de la pelota (= puntos / saques)."""
    runs = []
    cur = None
    for f, x, y in track:
        if cur and f - cur[1] <= hueco:
            cur[1] = f
        else:
            if cur:
                runs.append(tuple(cur))
            cur = [f, f]
    if cur:
        runs.append(tuple(cur))
    return runs


# ----------------------------------------------------------------- main
def probar() -> int:
    """Cotejo rapido contra Example: oam6_f1 + pantalla6_f1 (receta)."""
    oam = (EXAMPLE / "oam6_f1.bin").read_bytes()
    cgram = (EXAMPLE / "cgram512.bin").read_bytes()
    vram = (EXAMPLE / "vram64k.bin").read_bytes()
    objs = objetos(oam)
    tiles = Tiles(vram)
    rgb, mask = pintar_entradas(objs, tiles, cgram)
    cap = np.asarray(Image.open(EXAMPLE / "pantalla6_f1.png").convert("RGB"))
    iguales = int((mask & (cap == rgb).all(axis=2)).sum())
    dentro = int(mask.sum())
    print(f"PROBA Example/oam6_f1: {iguales}/{dentro} = {100.0 * iguales / dentro:.3f} %")
    return 0 if dentro and iguales == dentro else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probar", action="store_true",
                    help="solo cotejar la receta contra Example")
    ap.add_argument("--datos", default=str(DATOS))
    ap.add_argument("--salida", default=str(SALIDA))
    ap.add_argument("--desde", type=int, default=0)
    ap.add_argument("--hasta", type=int, default=10 ** 9)
    ap.add_argument("--minval", type=float, default=97.0,
                    help="validacion media minima (%) para exportar poses")
    ap.add_argument("--galeria", type=int, default=8, help="columnas de la galeria")
    args = ap.parse_args()

    if args.probar:
        return probar()

    dir_ = Path(args.datos)
    sal = Path(args.salida)
    (sal / "poses").mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    oams = leer_registros(dir_ / "oam.bin", 544)
    cgrams = leer_registros(dir_ / "cgram.bin", 512)
    vramobj = leer_registros(dir_ / "vramobj.bin", 4096)
    cks = checkpoints_vram(dir_)
    recs = sorted(r for r in oams if r in cgrams and r in vramobj)
    pngs = sorted(f for f in recs if args.desde <= f <= args.hasta
                  and (dir_ / f"f{f:05d}.png").exists())
    print(f"registros: {len(recs)}  pngs: {len(pngs)}  "
          f"checkpoints VRAM: {len(cks)}  vramobj: {len(vramobj)}")
    if not recs or not cks or not vramobj:
        print("FALTAN DATOS (oam/cgram/vram/vramobj)")
        return 1

    diario = (dir_ / "diario.txt").read_text(encoding="utf-8", errors="replace")
    cambio = "VRAM CAMBIO" in diario
    print(f"diario: {'HAY CAMBIOS de VRAM' if cambio else 'VRAM estatica (o sin aviso)'} "
          f"({len(cks)} checkpoints)")

    reintentos = 0

    def vram_de(r: int, ck: bytes | None = None) -> bytes:
        """VRAM para el registro r: checkpoint mas cercano CON la region 8
        (tiles 0-127) sustituida por el volcado propio de ese registro."""
        if ck is None:
            ck = vram_para(r, cks)
        b = bytearray(ck)
        b[0x8000:0x9000] = vramobj[r]
        return bytes(b)

    # ---------------------------------------------------------- PASO 1
    # Validacion POR PNG: el fichero F muestra la pantalla de uno de sus
    # dos registros candidatos (F-1 o F-2; la captura va mas lenta que la
    # OAM y la paridad deriva).  Se reconstruyen los dos y gana el mejor;
    # si el primero da 100,00 % exactos no se molesta el segundo.
    # Clasificacion por frame (medida en el muestreo completo 2155-32149):
    #   >=50 %  cotejable: la capa OBJ se reproduce (las caidas al 85-99 %
    #           son el HUD/prioridad de BG tapando sprites: irreproducible
    #           sin decodificar BG)
    #   <50 %   descartado: pantalla del atract (CHANGE COURT, marcador,
    #           intros) con BG opaco que esconde TODOS los OBJ (~1 %)
    n_val = 0
    n_cot = 0
    n_desc = 0
    suma = 0.0
    peor = (1.0, -1)
    malos: list[tuple[float, int]] = []
    descartados: list[tuple[int, float]] = []
    marcados: set[int] = set()   # registros de escena: no extraer poses
    sin_cand = 0
    for k, F in enumerate(pngs):
        cands = [R for R in (F - 1, F - 2) if R in oams]
        if not cands:
            sin_cand += 1
            continue
        cap = Image.open(dir_ / f"f{F:05d}.png").convert("RGB")
        if cap.size != (ANCHO, ALTO):
            cap = cap.resize((ANCHO, ALTO), Image.NEAREST)
        cap = np.asarray(cap)
        mejor_f = -1.0
        for R in cands:
            ck0 = vram_para(R, cks)
            rgb, mask = pintar_entradas(objetos(oams[R]), Tiles(vram_de(R, ck0)),
                                        cgrams[R])
            dentro = int(mask.sum())
            frac = float((mask & (cap == rgb).all(axis=2)).sum()) / max(dentro, 1)
            # si el checkpoint mas cercano no cuadra, probar TODOS
            if dentro and frac < 0.90 and len(cks) > 1:
                for _cf, ck in cks:
                    if ck is ck0:
                        continue
                    rgb2, mask2 = pintar_entradas(objetos(oams[R]),
                                                  Tiles(vram_de(R, ck)), cgrams[R])
                    fr2 = float((mask2 & (cap == rgb2).all(axis=2)).sum()) / \
                        max(int(mask2.sum()), 1)
                    if fr2 > frac:
                        frac = fr2
                        reintentos += 1
            if frac > mejor_f:
                mejor_f = frac
            if mejor_f >= 1.0:
                break
        n_val += 1
        descartado = mejor_f < 0.50
        if descartado:
            n_desc += 1
            if len(descartados) < 500:
                descartados.append((F, mejor_f))
        else:
            n_cot += 1
            suma += mejor_f
            if mejor_f < peor[0]:
                peor = (mejor_f, F)
            if mejor_f < 0.999:
                malos.append((mejor_f, F))
        # frames de escena/no-Obj: sus registros se SALTAN en el PASO 2
        # (evita que sprites de paneles/atract cuelen poses y ensucien las
        # referencias temporales de lado)
        if mejor_f < 0.75:
            for R in cands:
                marcados.add(R)
        # puerta temprana: solo CATATROFE (pipeline roto ~2 %, las escenas
        # de atract dan ~90 % y no deben abortar)
        if n_val == 400 and n_cot and 100 * suma / n_cot < 60:
            print(f"\nVALIDACION CATASTROFICA tras {n_val} frames: "
                  f"{100 * suma / n_cot:.3f} % < 60 %")
            print("no se exporta nada (medir, no suponer).  Mirar cabecera.txt "
                  "(via=tabla/tamano), diario.txt y tipos_vram.lua.")
            return 3
        if k % 300 == 0:
            print(f"  PASO1 f{F} mejor={100 * mejor_f:6.2f}%  "
                  f"n_val={n_val}  desc={n_desc}  reintentos={reintentos}")

    media = 100 * suma / max(n_cot, 1)
    frac_cot = n_cot / max(n_val, 1)
    print(f"\nPASO1 validacion media = {media:.3f} % sobre {n_cot} cotejables "
          f"({100 * frac_cot:.2f} % de {n_val}; descartados de escena "
          f"= {n_desc})  (peor cotejable {100 * peor[0]:.2f} % en f{peor[1]})  "
          f"sin candidatos={sin_cand}  reintentos de checkpoint = {reintentos}")
    if n_cot == 0:
        print("SIN FRAMES COTEJABLES")
        return 1
    if media < args.minval or frac_cot < 0.70:
        print(f"VALIDACION {media:.3f} % < {args.minval} % "
              f"(o cotejables {100 * frac_cot:.1f} % < 70 %): "
              "no se exporta nada.")
        print("Mirar cabecera.txt (via=tabla/tamano), diario.txt y tipos_vram.lua.")
        return 3

    # ---------------------------------------------------------- PASO 2
    # Poses por REGISTRO (linea de tiempo del juego, 60 Hz), en orden.
    poses: dict[str, dict] = {}
    seq = {"cerca": [], "lejos": []}          # [(registro, pose|None)]
    estado = {"cerca": None, "lejos": None}
    track: list[tuple[int, float, float]] = []

    for k, R in enumerate(recs):
        if not (args.desde <= R <= args.hasta):
            continue
        if R in marcados:
            # frame de escena (atract/HUD sin OBJ reproducible): hueco limpio
            seq["cerca"].append((R, None))
            seq["lejos"].append((R, None))
            continue
        cgram = cgrams[R]
        tiles = Tiles(vram_de(R))
        objs = objetos(oams[R])
        rgb, mask, dueno = pintar_con_dueno(objs, tiles, cgram)

        info = clasificar(instancias_frame(rgb, dueno, agrupar(objs)))
        cands = [d for d in info if d["tipo"] == "cand"]
        cerca, lejos, libres = asignar_lados(cands, estado)
        for d in libres:
            d["tipo"] = "otro"

        # poses de los dos jugadores (reconstruccion AISLADA: inmune a
        # oclusiones, la pose sale limpia aunque otro sprite tape pixels)
        for lado, d in (("cerca", cerca), ("lejos", lejos)):
            if d is None:
                seq[lado].append((R, None))
                continue
            idx = set(d["idx"])
            g_rgb, g_mask = pintar_entradas(objs, tiles, cgram, solo_idx=idx)
            h, rgba = pose_de(g_rgb, g_mask)
            seq[lado].append((R, h))
            if h and h not in poses:
                poses[h] = dict(lado=lado, w=int(rgba.shape[1]),
                                h=int(rgba.shape[0]), frames=0, muestra=R,
                                rgba=rgba)
            if h:
                poses[h]["frames"] += 1
            estado[lado] = d["caja"]

        pel = next((d for d in info if d["tipo"] == "pelota"), None)
        if pel:
            x0, y0, x1, y1 = pel["caja"]
            track.append((R, (x0 + x1) / 2.0, (y0 + y1) / 2.0))

        if k % 300 == 0:
            print(f"  PASO2 r{R} instancias="
                  f"{[(d['tipo'], d['px'], d['caja'][1]) for d in info[:6]]}  "
                  f"poses={len(poses)}")

    # ------------------------------------------------------------- salidas
    with open(sal / "valida.txt", "w", encoding="utf-8") as h:
        h.write(f"validacion media (cotejables) = {media:.3f} %  "
                f"peor = {100 * peor[0]:.2f} % en f{peor[1]}\n")
        h.write(f"cotejados = {n_val}  cotejables = {n_cot} "
                f"({100 * frac_cot:.2f} %)  descartados de escena = {n_desc}\n")
        h.write(f"registros = {len(recs)} (linea de tiempo 60 Hz; los registros "
                f"cuya pantalla no aparece en ningun PNG no se cotejan)\n")
        h.write(f"reintentos de checkpoint = {reintentos}  "
                f"pngs sin candidatos = {sin_cand}\n")
        h.write(f"cotejables con <99,9 % (BG tapa OBJ: HUD/prioridad) = "
                f"{len(malos)}\n")
        for fr, ff in sorted(malos)[:400]:
            h.write(f"  f{ff}: {100 * fr:.2f} %\n")
        h.write(f"descartados (<50 %, pantallas de atract) = {n_desc}\n")
        for ff, fr in descartados[:400]:
            h.write(f"  f{ff}: {100 * fr:.2f} %\n")

    # poses PNG
    orden = sorted((h for h in poses if poses[h]["lado"] == "cerca"),
                   key=lambda h: -poses[h]["frames"])
    orden2 = sorted((h for h in poses if poses[h]["lado"] == "lejos"),
                    key=lambda h: -poses[h]["frames"])
    for h, p in poses.items():
        Image.fromarray(p["rgba"], "RGBA").save(sal / "poses" / f"p{h}.png")

    # galeria de contacto
    def hoja(lados, nom):
        celdas = []
        for lado in lados:
            for h in (orden if lado == "cerca" else orden2):
                p = poses[h]
                esc = 3 if max(p["w"], p["h"]) <= 40 else 2
                celdas.append((h, p, esc))
        if not celdas:
            return
        cols = max(args.galeria, 1)
        cw = max(p["w"] * esc for _, p, esc in celdas) + 8
        ch = max(p["h"] * esc for _, p, esc in celdas) + 22
        filas = (len(celdas) + cols - 1) // cols
        lienzo = Image.new("RGB", (cols * cw, filas * ch), (24, 24, 32))
        dr = ImageDraw.Draw(lienzo)
        for i, (h, p, esc) in enumerate(celdas):
            cx, cy = (i % cols) * cw, (i // cols) * ch
            img = Image.fromarray(p["rgba"], "RGBA").resize(
                (p["w"] * esc, p["h"] * esc), Image.NEAREST)
            lienzo.paste(img, (cx + 4, cy + 16), img)
            dr.text((cx + 4, cy + 2),
                    f"{p['lado'][:1]}{h[:7]} x{p['frames']} {p['w']}x{p['h']}",
                    fill=(230, 230, 230))
        lienzo.save(sal / nom)
        print(f"{nom}: {len(celdas)} poses -> {sal / nom}")

    hoja(["cerca", "lejos"], "galeria.png")

    # secuencias + golpes + pelota
    runs = {lado: runs_rle(seq[lado]) for lado in ("cerca", "lejos")}
    golpes = golpes_de_pelota(track)
    puntos = puntos_de_pelota(track)
    resumen = {lado: len(runs[lado]) for lado in runs}
    print(f"secuencias: {resumen}  golpes(vx) = {len(golpes)}  "
          f"puntos(presencia pelota) = {len(puntos)}")

    anim = {
        "validacion": {"media_pct": round(media, 3),
                       "peor_pct": round(100 * peor[0], 2), "peor_frame": peor[1],
                       "cotejados": n_val, "cotejables": n_cot,
                       "descartados_escena": n_desc,
                       "reintentos_ck": reintentos,
                       "registros": len(recs)},
        "frames": [recs[0], recs[-1]],
        "poses": {h: {"png": f"poses/p{h}.png", "lado": p["lado"],
                      "w": p["w"], "h": p["h"], "frames": p["frames"],
                      "muestra": p["muestra"]}
                  for h, p in poses.items()},
        "cerca": runs["cerca"],
        "lejos": runs["lejos"],
        "golpes": golpes,
        "puntos": [list(p) for p in puntos],
        "pelota": [[f, x, y] for f, x, y in track],
    }
    (sal / "anim.json").write_text(json.dumps(anim, indent=1, ensure_ascii=False),
                                   encoding="utf-8")
    print(f"anim.json: {len(poses)} poses, {sum(resumen.values())} corridas")
    print(f"tiempo {time.time() - t0:.1f} s  ->  {sal}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
