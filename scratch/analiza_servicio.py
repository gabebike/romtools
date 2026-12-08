import csv, collections
p=r"C:\Users\gab3\AppData\Local\Temp\opencode\servicio_humano.csv"
rows=[]
with open(p,newline="",encoding="utf-8") as f:
    for r in csv.DictReader(f):
        try: rows.append({k:int(v) for k,v in r.items()})
        except ValueError: pass
print("filas",len(rows))
# resumen de estados
print("primeras 40")
for r in rows[:40]:
    print(r["frame"],"p1=%d p2=%d ball=%d g=%d u10=%d b8=%d t10d0=%d b=(%d,%d,%d) v=(%d,%d,%d) p1=(%d,%d) 1094=%04X 1096=%04X press=%d"%(
        r["p1"],r["p2"],r["ball"],r["g0126"],r["u10"],r["b8"],r["t10d0"],r["bx"],r["by"],r["bz"],r["vx"],r["vy"],r["vz"],r["p1x"],r["p1z"],r["1094"],r["1096"],r["pulsa"]))
print("...")
# pulsos
print("pulsos:",[ (r["frame"],r["p1"],r["ball"],r["g0126"]) for r in rows if r["pulsa"]][:30])
# transiciones de ball y p1
prev=None
cambios=[]
for r in rows:
    key=(r["p1"],r["p2"],r["ball"], 1 if r["g0126"] else 0)
    if prev is not None and key!=prev:
        cambios.append((r["frame"],prev,key))
    prev=key
print("cambios de estado:",len(cambios))
for c in cambios[:60]: print(c)
