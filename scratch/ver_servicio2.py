import csv
p=r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv"
rows={}
with open(p,newline="",encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows[int(r["frame"])]=r
for fr in range(2638,2716):
    r=rows.get(fr)
    if not r: continue
    bx=int(r["bx_px"])+int(r["bx_sub"])/256
    by=int(r["by_px"])+int(r["by_sub"])/256
    bz=int(r["bz_px"])+int(r["bz_sub"])/256
    print(f'{fr:5d} b=({bx:7.2f},{by:7.2f},{bz:7.2f}) v=({int(r["vx"]):+6d},{int(r["vy"]):+6d},{int(r["vz"]):+6d}) p1=({r["p1_x"]:>3},{r["p1_y"]:>3}) p2=({r["p2_x"]:>3},{r["p2_y"]:>3}) oam=({r["oam_bx"]},{r["oam_by"]},{r["oam_btile"]})')
