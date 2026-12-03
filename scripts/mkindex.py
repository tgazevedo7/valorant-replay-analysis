# gera replay2d/index.json a partir dos data/*.json (mais recente primeiro)
import json,glob,os,datetime
OUT=os.path.join(os.path.expanduser(os.environ.get('VRA_OUT','~/vod-export')),'replay2d'); L=[]
for f in glob.glob(f'{OUT}/data/*.json'):
    with open(f) as fh: d=json.load(fh)
    sc=d['score']; iso=d['date'][:16]; L.append(dict(iso=iso,id=d['id'],map=d['map'],date=iso[8:10]+'/'+iso[5:7]+' '+iso[11:16],agent=d['agent'],score=f"{sc[0]}–{sc[1]}",w=sc[0]>sc[1]))
L.sort(key=lambda m:m['iso'],reverse=True)
for m in L: m.pop('iso')
json.dump(L,open(f'{OUT}/index.json','w'),ensure_ascii=False,indent=0); print(L)
