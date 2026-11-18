# ident_filas.py - Identifica los glifos de las filas 1-3 y 14-16 del mapa
# 0xD000 comparando los indices de tile con las firmas conocidas de
# "FINAL SET" (F,I,N,A,L,S,E,T). Los tiles desconocidos = glifos nuevos
# (digitos, letras faltantes) con sus indices para extraccion posterior.
from pathlib import Path
import numpy as np

d = Path(r"R:\Documents\Mesen2\LuaScriptData\fl13_cosecha")

# firmas: letra -> (tiles fila_superior, tiles fila_inferior)
FIRMAS = {
    "F": ((124, 125), (159, 246)),
    "I": ((174,), (247,)),
    "N": ((242, 243), (248, 249)),
    "A": ((244, 245), (250, 251)),
    "L": ((122,), (189,)),
    "S": ((221, 222), (227, 228)),
    "E": ((176, 194), (204, 205)),
    "T": ((195, 196), (206, 207)),
}
INV = {v: k for k, v in FIRMAS.items()}


def filas(V, fila):
    off = 0xD000 + fila * 64
    out = []
    for c in range(32):
        t, a = int(V[off + c * 2]), int(V[off + c * 2 + 1])
        tile = t | ((a & 3) << 8)
        pal = (a >> 2) & 7
        out.append((tile, pal, a & 0xC0))
    return out


def identifica(V, f0, etiqueta):
    """f0 = fila superior de la terna. Devuelve cadena + glifos desconocidos."""
    sup = filas(V, f0)
    inf = filas(V, f0 + 1)
    cadena = []
    desconocidos = []
    c = 0
    while c < 32:
        ts, _, _ = sup[c]
        ti, _, _ = inf[c]
        if ts == 0 and ti == 0:
            cadena.append(" ")
            c += 1
            continue
        # 2 tiles de ancho?
        match2 = None
        for (ts2, ti2), letra in INV.items():
            if len(ts2) == 2 and ts == ts2[0] and sup[c + 1][0] == ts2[1] \
               and ti == ti2[0] and inf[c + 1][0] == ti2[1]:
                match2 = letra
                break
        if match2:
            cadena.append(match2)
            c += 2
            continue
        match1 = None
        for (ts1, ti1), letra in INV.items():
            if len(ts1) == 1 and ts == ts1[0] and ti == ti1[0]:
                match1 = letra
                break
        if match1:
            cadena.append(match1)
            c += 1
            continue
        cadena.append(f"[{ts}/{ti}]")
        desconocidos.append((c, ts, ti))
        c += 1
    print(f"{etiqueta}: {''.join(cadena)}")
    return "".join(cadena), desconocidos


frames = sorted(int(p.stem.split("_")[1]) for p in d.glob("vram_*.bin"))
vistos = set()
todos_descon = {}
for f in frames:
    V = np.frombuffer((d / f"vram_{f:04d}.bin").read_bytes(), dtype=np.uint8)
    for f0, nom in ((1, "top"), (14, "mid"), (22, "call")):
        s = filas(V, f0)
        s2 = filas(V, f0 + 1)
        estado = tuple((a[0], b[0]) for a, b in zip(s, s2))
        if estado in vistos:
            continue
        if not any(t for t, _, _ in s) and not any(t for t, _, _ in s2):
            vistos.add(estado)
            continue
        vistos.add(estado)
        cadena, descon = identifica(V, f0, f"f{f} {nom}")
        for (c, ts, ti) in descon:
            todos_descon.setdefault((ts, ti), []).append(f"f{f} {nom} c{c}")

print("\n== tiles desconocidos (glifos nuevos) ==")
for (ts, ti), usos in sorted(todos_descon.items()):
    print(f"  sup={ts:3d} inf={ti:3d}: {len(usos)} usos, p.ej. {usos[0]}")
