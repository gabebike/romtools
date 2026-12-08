import csv
p=r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv"
rows={}
with open(p,newline="",encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows[int(r["frame"])]=r
print("cols:", list(next(iter(rows.values())).keys()))
for fr in range(2590,2725):
    r=rows.get(fr)
    if not r: continue
    bx=int(r["bx_px"])+int(r["bx_sub"])/256
    by=int(r["by_px"])+int(r["by_sub"])/256
    bz=int(r["bz_px"])+int(r["bz_sub"])/256
    print(f'{fr:5d} b=({bx:7.2f},{by:7.2f},{bz:6.2f}) v=({int(r["vx"]):+5d},{int(r["vy"]):+5d},{int(r["vz"]):+5d}) p1=({r["p1_x"]},{r["p1_y"]}) p2=({r["p2_x"]},{r["p2_y"]})')
