import csv
p=r"R:\Documents\Proyecto predeterminado\romtools\salida\traza_rally_1200.csv"
rows={}
with open(p,newline="",encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows[int(r["frame"])]=r
cols=list(next(iter(rows.values())).keys())
print(cols)
for fr in (2685,2700,2707,2708,2709,2714,2715,2720):
    r=rows.get(fr)
    if not r: continue
    bx=int(r["bx_px"])+int(r["bx_sub"])/256
    by=int(r["by_px"])+int(r["by_sub"])/256
    bz=int(r["bz_px"])+int(r["bz_sub"])/256
    print(fr, (bx,by,bz), (r["vx"],r["vy"],r["vz"]))
