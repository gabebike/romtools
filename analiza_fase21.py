"""analiza_fase21.py - FASE 2.1: balistica subpixel del ROM.

Lee traza_rally_determinista.csv (traza_paridad_rally.lua, frames 2350-15000)
y certifica contra el ROM:

  1. Integracion bit a bit: vz[t+1] == vz[t] - g1[t]  (§26.3: $1426 -= $0126)
  2. Sin drag ni Magnus (K_mag=0, C_D=0): vx, vy constantes en vuelo
  3. Conmutacion G1/G2 por golpe y momento de la conmutacion (regla D2/apex)
  4. t_vuelo = vy0/G1 + sqrt(2*hmax/G2)  (cerrada vs discreta)
  5. Recorte de potencia: ningun tiro de FONDO valido se va largo
     (filas de pista: fondo lejano y=47, fondo cercano y=205, camera.py)

Unidades ROM: px enteros en $142B/$142F/$1433, subpx (1/256) en $142A/$142E/
$1432; vx,vy,vz en 1/256 px/frame; g1,g2 ($0126,$012A) en 1/256 px/frame^2.

Timeline de un golpe (pipeline §26.1: gravedad(paso1) ... impacto(paso5)):
  frame H = i0+1 es en el que el impacto escribe V0 y los g nuevos,
  asi que (G1,G2,V0) se leen en filas[H], no en filas[i0].
"""

import csv
import math
from pathlib import Path

TRAZA = Path(r"R:\Documents\Mesen2\LuaScriptData\traza_paridad_rally\traza_rally_determinista.csv")
SALIDA = Path(r"R:\Documents\Proyecto predeterminado\romtools\fase21_vuelos.csv")

# Filas de pista (camera.py, calibradas contra el ROM):
#   z = -11.885 m (fondo lejano) -> y = 47 ; z = +11.885 (fondo cercano) -> y = 205
FONDO_LEJANO = 47.0
FONDO_CERCANO = 205.0
RED_FILA = 117.5  # z = 0

# Tabla de los 24 golpes (§26.5): (G1, G2) crudos del ROM
TABLA24 = {
    0: (52, 20), 1: (25, 28), 2: (25, 25), 3: (27, 28),
    4: (21, 43), 5: (64, 64), 6: (45, 40), 7: (56, 56),
    8: (22, 32), 9: (3, 56), 10: (2, 52), 11: (1, 24),
    12: (25, 25), 13: (22, 30), 14: (5, 21), 15: (5, 52),
    16: (14, 14), 17: (14, 31), 18: (20, 31), 19: (17, 32),
    20: (34, 34), 21: (54, 54), 22: (61, 61), 23: (75, 75),
}


def cargar():
    filas = []
    with TRAZA.open(newline="") as f:
        for d in csv.DictReader(f):
            filas.append({k: int(v) for k, v in d.items()})
    return filas


def clasificar(filas):
    """Etiqueta cada transicion t -> t+1: vuelo | bote | golpe | suelo.

    'suelo' = los dos frames con z_entero==0 (rodadura/descanso): no es
    balistica ni un golpe, aunque cambie vx/vy (reset de punto).
    """
    etq = []
    for i in range(len(filas) - 1):
        a, b = filas[i], filas[i + 1]
        if a["vz"] < 0 <= b["vz"] and b["ball_z_int"] <= 1:
            etq.append("bote")
        elif a["ball_z_int"] == 0 and b["ball_z_int"] == 0:
            etq.append("suelo")
        elif a["vx"] != b["vx"] or a["vy"] != b["vy"]:
            etq.append("golpe")
        else:
            etq.append("vuelo")
    return etq


def main():
    filas = cargar()
    etq = clasificar(filas)
    from collections import Counter
    cnt = Counter(etq)
    print(f"filas: {len(filas)}  frames {filas[0]['frame']}..{filas[-1]['frame']}")
    print(f"transiciones: {dict(cnt)}")

    # ---- 1+2: integracion y ausencia de drag/Magnus --------------------
    mal_int = []
    drag = 0
    n_chk = 0
    for i in range(len(filas) - 1):
        if etq[i] != "vuelo":
            continue
        a, b = filas[i], filas[i + 1]
        # descartar frames sin balistica: reposo vertical o en el suelo
        if a["vz"] == 0 and b["vz"] == 0:
            continue
        if a["ball_z_int"] == 0 and b["ball_z_int"] == 0:
            continue
        n_chk += 1
        if b["vz"] != a["vz"] - a["g1"]:
            mal_int.append((a["frame"], a["vz"], b["vz"], a["vz"] - a["g1"], a["g1"],
                            a["ball_z_int"], a["ball_z_sub"]))
        if a["vx"] != b["vx"] or a["vy"] != b["vy"]:
            drag += 1
            if drag <= 5:
                print(f"  DRAG/MAGNUS fr {a['frame']}: vx {a['vx']}->{b['vx']}, "
                      f"vy {a['vy']}->{b['vy']}")
    print(f"[1] integracion vz: {n_chk - len(mal_int)}/{n_chk} frames OK")
    for m in mal_int[:8]:
        print(f"    mal fr {m[0]}: vz {m[1]}->{m[2]} (esp {m[3]}), g1={m[4]}, "
              f"z={m[5]}.{m[6]}")
    print(f"[2] vx,vy constantes en vuelo: {n_chk - drag}/{n_chk}"
          f"  (K_mag=0, C_D=0 -> 0 excepciones)")

    # ---- segmentos golpe -> vuelo* -> bote -----------------------------
    segs = []
    for i0, e in enumerate(etq):
        if e != "golpe":
            continue
        j = i0 + 1
        while j < len(etq) and etq[j] in ("vuelo", "suelo"):
            j += 1
        if j < len(etq) and etq[j] == "bote":
            segs.append((i0, j))
    print(f"[3] segmentos golpe->bote: {len(segs)}")

    # ---- 3+4: conmutacion y t_vuelo ------------------------------------
    conmut_antes_apex = 0
    pares_vistos = {}
    sin_conmuta = 0
    v0_neg = 0
    deltas = []
    largos = []
    conmutas = []
    with SALIDA.open("w", newline="") as sf:
        w = csv.writer(sf)
        w.writerow(["fr_golpe", "fr_bote", "fila_lanz", "fila_aterr", "vy0",
                    "G1", "G2", "conmuta_fr", "vz_conmuta", "apex_fr",
                    "hmax_px", "t_med", "t_cerr", "delta", "g_ultimo",
                    "largo"])
        for nseg, (i0, ib) in enumerate(segs):
            H = i0 + 1          # frame del impacto
            B = ib              # frame del bote
            aH = filas[H]
            G1, G2, V0 = aH["g1"], aH["g2"], aH["vz"]
            pares_vistos[(G1, G2)] = pares_vistos.get((G1, G2), 0) + 1
            conmuta, vz_conmuta, apex = None, None, None
            hmax = 0
            for t in range(H, B + 1):
                ft = filas[t]
                hmax = max(hmax, ft["ball_z_int"] * 256 + ft["ball_z_sub"])
                if apex is None and ft["vz"] <= 0 and t > H:
                    apex = t
                if G1 != G2 and conmuta is None and t > H and ft["g1"] != G1:
                    conmuta = t
                    vz_conmuta = ft["vz"]
            g_ultimo = filas[B - 1]["g1"] if B > H else G1
            if conmuta is None:
                sin_conmuta += 1
            else:
                conmutas.append((H, G1, G2, conmuta - H,
                                 vz_conmuta,
                                 (apex - H) if apex else None))
                if vz_conmuta > 0:
                    conmut_antes_apex += 1
            fila_lanz = aH["ball_y_int"]
            fila_aterr = filas[B]["ball_y_int"]
            t_med = B - H
            if V0 > 0 and G1 > 0:
                g_fall = g_ultimo if g_ultimo > 0 else G2
                t_cerr = V0 / G1 + math.sqrt(2.0 * hmax / g_fall)
                delta = t_med - t_cerr
                deltas.append(delta)
            else:
                if V0 <= 0:
                    v0_neg += 1
                t_cerr = float("nan")
                delta = float("nan")
            largo = False
            if fila_lanz >= FONDO_CERCANO - 20 and fila_aterr < RED_FILA:
                largo = fila_aterr < FONDO_LEJANO
            elif fila_lanz <= FONDO_LEJANO + 20 and fila_aterr > RED_FILA:
                largo = fila_aterr > FONDO_CERCANO
            if largo:
                largos.append((aH["frame"], fila_lanz, fila_aterr, V0, G1, G2,
                               math.hypot(aH["vx"], aH["vy"])))
            w.writerow([aH["frame"], filas[B]["frame"], fila_lanz, fila_aterr,
                        V0, G1, G2,
                        conmuta if conmuta is not None else "",
                        vz_conmuta if vz_conmuta is not None else "",
                        apex if apex is not None else "",
                        hmax, t_med,
                        round(t_cerr, 2) if t_cerr == t_cerr else "",
                        round(delta, 2) if delta == delta else "",
                        g_ultimo, int(largo)])

    # muestras de secuencia g1 para ver conmutacion real vs rampa
    print("    muestra secuencia g1 (5 primeros segmentos con G1!=G2):")
    ns = 0
    for i0, ib in segs:
        H = i0 + 1
        if filas[H]["g1"] == filas[H]["g2"]:
            continue
        seq = [filas[t]["g1"] for t in range(H, min(ib + 1, H + 40))]
        vzseq = [filas[t]["vz"] for t in range(H, min(ib + 1, H + 40))]
        print(f"      fr {filas[H]['frame']}: g1={seq}")
        print(f"                 vz={vzseq}")
        ns += 1
        if ns >= 5:
            break

    if deltas:
        ds = sorted(deltas)
        med = ds[len(ds) // 2]
        print(f"[4] t_vuelo (V0>0): n={len(deltas)}  mediana delta="
              f"{med:+.2f} f  min={ds[0]:+.2f}  max={ds[-1]:+.2f}  "
              f"|delta|<=2: {sum(1 for d in ds if abs(d) <= 2)}/{len(ds)}")
    print(f"    V0<=0 (saque/remate picado, formula no aplica): {v0_neg}")
    print(f"[3] conmutacion: {len(conmutas)} observadas, "
          f"{sin_conmuta} segmentos sin conmutar (G1==G2 o D2!=0), "
          f"{conmut_antes_apex} con vz>0 en la conmuta")
    for c in conmutas[:10]:
        print(f"      fr {c[0]}: G1={c[1]} G2={c[2]} conmuta en +{c[3]} f, "
              f"vz_conmuta={c[4]}, apex en +{c[5]}")
    print(f"[5] tiros de FONDO que aterrizan largos: {len(largos)}")
    for L in largos:
        print(f"      fr {L[0]}: lanz fila {L[1]:.0f} -> aterr fila {L[2]:.0f}, "
              f"V0={L[3]}, G1={L[4]}, G2={L[5]}, |vh|={L[6]:.0f} subpx/f")
    print(f"    pares (G1,G2) vistos: {len(pares_vistos)}")
    fuera = 0
    for par, n in sorted(pares_vistos.items()):
        ids = [k for k, v in TABLA24.items() if v == par]
        if not ids:
            fuera += 1
        print(f"      G1={par[0]:3d} G2={par[1]:3d}  x{n:3d}  "
              f"ids_tabla={ids if ids else '?? FUERA DE TABLA'}")
    print(f"    pares fuera de la tabla de 24: {fuera}")
    print(f"vuelos detallados -> {SALIDA}")


if __name__ == "__main__":
    main()
