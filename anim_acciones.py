# -*- coding: utf-8 -*-
"""Biblioteca de acciones de jugador extraida de la captura Com vs Com.

Etiquetado a mano contra tiras de poses (HALLAZGOS 15.8):

  saque    21 inicios de punto (la pelota aparece en la raqueta del sacador:
           prep ~51 frames con la pelota en la mano -> lanzamiento ->
           contacto medido a s+33 (cerca) / s+38-41 (lejos) -> follow-through
           por encima -> recuperacion; ventana hasta s+100 para no cortarla).
  derecha  golpes con vx de signo cambiante; la raqueta se detras a la
           derecha (cerca, de espaldas) o a la izquierda del dibujo (lejos,
           de cara = su derecha, dibujo espejado).  f8497 es un SMASH por
           arriba (raqueta sobre la cabeza antes del golpe).
  buceo    corridas de poses tumbadas (cerca 41x22/34x21, lejos 37x18/39x18)
           con salto previo y levantamiento posterior.
  espera   ciclo de 4 poses x 8 frames medido en las dos vistas.
  pasos    ciclos cortos de zancada (2-4 frames) alternando con el neutro.
  alcance  zancada estirada (cerca 35x27, lejos 35x26).

ANCLAJE (medido en R=8570-8602, jugador parado): las teselas de las
PIERNAS del OAM tienen x constante entre poses (107 y 115) mientras el
brazo y la raqueta se mueven 20 px.  dx por pose = mediana(x0_recorte -
x_piernas) sobre sus usos; dy = 0 porque el borde inferior del recorte es
el suelo (no hay saltos en este juego: el buceo queda tumbado en el suelo).

Salida: salida/anim/anim_acciones.json + salida/anim/acciones_png/*.png
"""

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import anim_exporta as AE  # noqa: E402
import ancla_static as AN  # noqa: E402

CAP = Path(r"R:\Documents\Mesen2\LuaScriptData\anim_jug")
SAL = Path(__file__).parent / "salida" / "anim"

# El juez de silla contamina un lado cuando el jugador real se sale de
# pantalla (tres hashes verificados a 8x: cuerpo y silla completa).
JUNK = ("89ec490d", "952072bf", "16bb09b8")
POSES_TUMBADO = {"cerca": ("791182e2", "3607b784"),
                 "lejos": ("77717824", "60cdc2f3")}
POSES_ALCANCE = {"cerca": ("02cdfaac",), "lejos": ("2ab840c8",)}
CICLO_ESPERA = {"cerca": ("079446f5", "7e09ce42", "4ce8354f", "7e09ce42"),
                "lejos": ("7b4bec33", "31028afa", "7b4bec33", "2acc9615")}
POSES_PASOS = {"cerca": ("8cde04bd", "227cdaa9", "8750db39", "6c5b435b"),
               "lejos": ("9558934a", "d6f4f68c", "b24bf5b8", "0f5d8640")}
SMASH = {8497}          # verificado en la tira: raqueta por encima de la cabeza
VENTANAS_RALLY = ((5250, 5560), (8450, 8760), (15250, 15560), (22900, 23210))
F_MIN, F_MAX = 2150, 32149


def empieza_con(h, prefijos):
    return any(h.startswith(p) for p in prefijos)


def hash_completo(a, pref):
    """Prefijo de 8 hex (anotado a mano en las notas viejas) -> hash de 12.

    Los 'poses' del JSON son de 12 caracteres y el juego indexa el atlas
    por esa clave larga: si un clip lleva el prefijo corto, el lookup
    del rect FALLA SIEMPRE y el jugador entero cae al sprite estatico
    (pasaba con todo el ciclo de espera).
    """
    cands = [k for k in a["poses"] if k.startswith(pref)]
    if len(cands) != 1:
        raise SystemExit("prefijo %s no unico en poses: %s" % (pref, cands))
    return cands[0]


def cargar():
    a = json.loads((SAL / "anim.json").read_text(encoding="utf-8"))
    oams = AE.leer_registros(CAP / "oam.bin", 544)
    cgrams = AE.leer_registros(CAP / "cgram.bin", 512)
    vramobj = AE.leer_registros(CAP / "vramobj.bin", 4096)
    cks = AE.checkpoints_vram(CAP)
    return a, oams, cgrams, vramobj, cks


def vram_de(vramobj, cks, R):
    ck = min(cks, key=lambda t: abs(t[0] - R))[1]
    b = bytearray(ck)
    b[0x8000:0x9000] = vramobj[R]
    return bytes(b)


def procesar_ventana(f0, f1, oams, cgrams, vramobj, cks):
    """Devuelve {R: {'cerca': (caja, x_piernas)|None, 'lejos': ...}}."""
    res = {}
    estado = {"cerca": None, "lejos": None}
    for R in range(max(f0, F_MIN), min(f1, F_MAX) + 1):
        tiles = AE.Tiles(vram_de(vramobj, cks, R))
        objs = AE.objetos(oams[R])
        rgb, mask, dueno = AE.pintar_con_dueno(objs, tiles, cgrams[R])
        info = AE.clasificar(AE.instancias_frame(rgb, dueno, AE.agrupar(objs)))
        cands = [d for d in info if d["tipo"] == "cand"]
        cerca, lejos, _ = AE.asignar_lados(cands, estado)
        marcas = {}
        for lado, d in (("cerca", cerca), ("lejos", lejos)):
            if d is None:
                marcas[lado] = None
                continue
            estado[lado] = d["caja"]
            partes = [objs[i] for i in d["idx"]]
            y1 = d["caja"][3]
            bajos = [o["x"] for o in partes if o["y"] >= y1 - 8] or \
                    [o["x"] for o in partes]
            marcas[lado] = (d["caja"], float(np.median(bajos)))
        res[R] = marcas
    return res


def pose_en(a, lado, R):
    for h, r0, d in a[lado]:
        if r0 <= R < r0 + d:
            return h
    return None


def hashes_ventana(a, lado, f0, f1, quitar_junk=True):
    out = []
    for R in range(max(f0, F_MIN), min(f1, F_MAX) + 1):
        h = pose_en(a, lado, R)
        if quitar_junk and h and empieza_con(h, JUNK):
            h = None
        out.append(h)
    return out


def rle(frames):
    out = []
    for h in frames:
        if out and out[-1][0] == h:
            out[-1][1] += 1
        else:
            out.append([h, 1])
    return out


def main():
    t0 = time.time()
    a, oams, cgrams, vramobj, cks = cargar()
    print("cargado (%.1f s)" % (time.time() - t0))

    # ------------------------------------------------------------ eventos
    track = a["pelota"]
    inicios = []
    for i in range(1, len(track)):
        if track[i][0] - track[i - 1][0] > 60:
            f, x, y = track[i]
            inicios.append((f, "cerca" if y > 112 else "lejos"))
    golpes = [(g["f"], "cerca" if g["y"] > 112 else "lejos") for g in a["golpes"]]

    bloques_buceo = []
    for lado in ("cerca", "lejos"):
        pref = POSES_TUMBADO[lado]
        R = F_MIN
        for h, d in rle(hashes_ventana(a, lado, F_MIN, F_MAX, False)):
            if h and empieza_con(h, pref):
                if bloques_buceo and bloques_buceo[-1][2] == lado and \
                        R - bloques_buceo[-1][1] <= 40:
                    bloques_buceo[-1][1] = R + d
                else:
                    bloques_buceo.append([R, R + d, lado])
            R += d

    # contacto del saque: tras el techo del lanzamiento, el primer salto
    # |dy| >= 5 px/frame entre muestras casi continuas (hueco <= 3) es la
    # pelota saliendo de la raqueta. Medido: cerca s+33, lejos s+39-45; se
    # busca solo hasta s+65 para no confundirlo con el rebote (s+70 en
    # adelante) ni con el segundo golpe.
    tr = {f: (x, y) for f, x, y in track}
    contactos = {}
    for f, _lado in inicios:
        m = [(k, tr[k][1]) for k in range(f, min(f + 66, F_MAX + 1))
             if k in tr]
        apex = None
        for i in range(1, len(m)):
            if m[i][1] > m[i - 1][1]:
                apex = i - 1
                break
        if apex is None:
            continue
        for i in range(apex + 1, len(m)):
            (k0, y0), (k1, y1) = m[i - 1], m[i]
            if k1 - k0 <= 3 and abs(y1 - y0) >= 5:
                contactos[f] = k1
                break

    ventanas = []   # (f0, f1, lado, accion, marca)
    for f, lado in inicios:
        # la marca es el lanzamiento; el contacto cae en s+33..41, y el
        # follow-through con la recuperacion pasan s+45: la ventana llega
        # hasta s+100 para no cortar la secuencia a mitad.
        ventanas.append((f - 60, f + 100, lado, "saque", f))
    for f, lado in golpes:
        ventanas.append((f - 32, f + 16, lado,
                         "smash" if f in SMASH else "derecha", f))
    for b0, b1, lado in bloques_buceo:
        ventanas.append((b0 - 16, b1 + 34, lado, "buceo", b0))
    for lado in ("cerca", "lejos"):
        pref = POSES_ALCANCE[lado]
        R = F_MIN
        for h, d in rle(hashes_ventana(a, lado, F_MIN, F_MAX, False)):
            if h and empieza_con(h, pref) and d >= 8:
                ventanas.append((R - 8, R + d + 8, lado, "alcance", None))
            R += d
    for f0, f1 in VENTANAS_RALLY:
        ventanas.append((f0, f1, None, "rally", None))

    # ------------------------------------------------- cajas y anclaje
    usos_dx = {}
    procesadas = []
    for i, (f0, f1, _, accion, _) in enumerate(ventanas):
        datos = procesar_ventana(f0, f1, oams, cgrams, vramobj, cks)
        procesadas.append(datos)
        print("  ventana %3d [%5d,%5d] %-8s (%.1f s)" %
              (i, f0, f1, accion, time.time() - t0))
        for R, marcas in datos.items():
            for lado in ("cerca", "lejos"):
                m = marcas[lado]
                if m is None:
                    continue
                caja, xp = m
                h = pose_en(a, lado, R)
                if h is None or empieza_con(h, JUNK):
                    continue
                usos_dx.setdefault(h, []).append(caja[0] - xp)

    dx = {h: float(np.median(v)) for h, v in usos_dx.items()}
    print("poses con dx medido: %d (%.1f s)" % (len(dx), time.time() - t0))

    # ------------------------------------------------------------ clips
    lados = {"cerca": {"clips": {}}, "lejos": {"clips": {}}}
    eventos = {"serves": [], "golpes": [], "buceos": []}
    for (f0, f1, lado, accion, marca), datos in zip(ventanas, procesadas):
        if accion == "rally":
            continue
        frames = hashes_ventana(a, lado, f0, f1)
        # Un hueco JUNK (o un frame sin jugador) no comprime el tiempo: se
        # SOSTIENE la pose anterior. Si la ventana arranca en hueco, se
        # adelanta a la primera pose conocida.
        r = rle(frames)
        primero = next((h for h, _ in r if h is not None), None)
        seq = []
        for h, d in r:
            if h is None:
                h = seq[-1][0] if seq else primero
                if h is None:
                    continue
            if seq and seq[-1][0] == h:
                seq[-1][1] += d
            else:
                seq.append([h, d])
        if len(seq) < 3:
            continue
        clipe = {"fotogramas": [[h, d, round(dx.get(h, 0.0), 1)]
                                for h, d in seq],
                 "f0": f0, "f1": f1}
        if marca is not None:
            clipe["marca"] = marca - f0
            if accion == "saque" and marca in contactos:
                clipe["contacto"] = contactos[marca] - f0
        lados[lado]["clips"].setdefault(accion, []).append(clipe)
        if accion == "saque":
            ev = {"f": marca, "lado": lado}
            if marca in contactos:
                ev["contacto"] = contactos[marca]
            eventos["serves"].append(ev)
        elif accion in ("derecha", "smash"):
            eventos["golpes"].append({"f": marca, "lado": lado,
                                      "accion": accion})
        elif accion == "buceo":
            eventos["buceos"].append({"f": marca, "lado": lado})

    # espera y pasos: la espera es el ciclo medido (4 poses x 8 frames,
    # verificado en el RLE del intro y de los rallies); los pasos, la racha
    # mas larga de las ventanas rally.
    for lado in ("cerca", "lejos"):
        espera_h = tuple(hash_completo(a, h) for h in CICLO_ESPERA[lado])
        lados[lado]["clips"]["espera"] = {
            "fotogramas": [[h, 8, round(dx.get(h, 0.0), 1)]
                           for h in espera_h],
            "bucle": True}
        pasos_h = set(POSES_PASOS[lado]) | set(espera_h)
        mejor_p = None
        for (f0, f1, _, accion, _), _datos in zip(ventanas, procesadas):
            if accion != "rally":
                continue
            frames = hashes_ventana(a, lado, f0, f1)
            pos, ini = 0, 0
            for h, d in rle(frames):
                ok = h is not None and d <= 4 and empieza_con(h, pasos_h)
                if ok:
                    if pos == ini:
                        ini = pos
                    pos += d
                else:
                    if pos - ini >= 16 and (mejor_p is None or
                                            pos - ini > mejor_p[0]):
                        mejor_p = (pos - ini, frames[ini:pos], f0 + ini)
                    pos, ini = pos + d, pos + d
        if mejor_p:
            d, seqf, f0p = mejor_p
            lados[lado]["clips"]["pasos"] = {
                "fotogramas": [[h, 1, round(dx.get(h, 0.0), 1)] for h in seqf],
                "f0": f0p}
            print("  %s pasos: %d frames en f%d" % (lado, d, f0p))

    # ------------------------------------------------------------ salida
    referencias = set()
    for lado in ("cerca", "lejos"):
        lados[lado]["espera_ciclo"] = [hash_completo(a, h)
                                       for h in CICLO_ESPERA[lado]]
        for accion, clipes in lados[lado]["clips"].items():
            for clipe in (clipes if isinstance(clipes, list) else [clipes]):
                for h, _, _ in clipe["fotogramas"]:
                    referencias.add(h)

    png_dir = SAL / "acciones_png"
    if png_dir.exists():
        shutil.rmtree(png_dir)
    png_dir.mkdir(parents=True)
    poses_json = {}
    for h in sorted(referencias):
        src = SAL / "poses" / ("p%s.png" % h)
        if not src.exists():
            print("  AVISO: falta el PNG de %s" % h)
            continue
        shutil.copy(src, png_dir / ("p%s.png" % h))
        p = a["poses"][h]
        poses_json[h] = {"png": "acciones_png/p%s.png" % h,
                         "w": p["w"], "h": p["h"], "lado": p["lado"]}

    # atlas: TODOS los recortes en UNA imagen, para cargar desde Godot con
    # una sola textura en vez de 579. Estanteria (shelf) simple, en orden
    # fijo de hash -> salida determinista; 1 px de margen entre recortes
    # para que el filtrado mas cercano no se coma bordes.
    tams = {}
    for h in sorted(poses_json):
        with Image.open(SAL / "poses" / ("p%s.png" % h)) as im:
            tams[h] = (int(im.size[0]), int(im.size[1]))
    items = [(h, tams[h][0], tams[h][1]) for h in sorted(tams)]
    pos = None
    for lado_atlas in (1024, 2048):
        pos = {}
        x = y = fila = 0
        for h, w, hh in items:
            if x + w > lado_atlas:
                x = 0
                y += fila
                fila = 0
            if y + hh > lado_atlas:
                pos = None
                break
            pos[h] = (x, y)
            x += w + 1
            fila = max(fila, hh + 1)
        if pos:
            ancho_atlas = lado_atlas
            alto_atlas = y + fila
            break
    if pos:
        atlas = Image.new("RGBA", (ancho_atlas, alto_atlas), (0, 0, 0, 0))
        for h in sorted(pos):
            with Image.open(SAL / "poses" / ("p%s.png" % h)) as im:
                atlas.paste(im.convert("RGBA"), pos[h])
        atlas.save(SAL / "anim_atlas.png")
        for h, (x, y) in pos.items():
            w, hh = tams[h]
            poses_json[h]["rect"] = [x, y, w, hh]
        print("atlas: %dx%d, %d poses" % (ancho_atlas, alto_atlas, len(pos)))
    else:
        print("  AVISO: las poses no caben en un atlas de 2048; se usan "
              "PNG sueltos")

    doc = {
        "version": 1,
        "atlas": {"png": "anim_atlas.png"} if pos else None,
        "fuente": "captura Com vs Com 2150-32149 (registros 60 Hz); "
                  "validacion PASO1 97,983 % sobre 29694 cotejables",
        "lado_significado": {"cerca": "jugador de fondo, DE ESPALDAS",
                             "lejos": "jugador de arriba, DE CARA"},
        "anclaje": "dx = mediana(x0_recorte - x_piernas_OAM) por pose; "
                   "dy = 0 (borde inferior del recorte = suelo)",
        "anclaje_k": AN.anclas(),
        "marcas": "saque: marca = lanzamiento (aparicion de la pelota), "
                  "contacto = frame medido del golpe (s+33 cerca / s+38-41 "
                  "lejos); golpes: marca = frame del golpe; buceo: marca = "
                  "inicio del bloque tumbado",
        "lados": lados,
        "poses": poses_json,
        "eventos": eventos,
    }
    with open(SAL / "anim_acciones.json", "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)

    resumen = {}
    for lado in ("cerca", "lejos"):
        for accion, clipes in lados[lado]["clips"].items():
            cl = clipes if isinstance(clipes, list) else [clipes]
            resumen["%s/%s" % (lado, accion)] = [
                sum(d for _, d, _ in c["fotogramas"]) for c in cl]
    print(json.dumps(resumen, indent=1))
    print("anim_acciones.json: %d poses referenciadas, %.1f s" %
          (len(poses_json), time.time() - t0))


if __name__ == "__main__":
    main()
