import struct,datetime,re,sys,json
f,out=sys.argv[1],sys.argv[2]
MAPS={'Triad':'Haven','Ascent':'Ascent','Duality':'Bind','Bonsai':'Split','Port':'Icebox','Foxtrot':'Breeze','Canyon':'Fracture','Pitt':'Pearl','Jam':'Lotus','Juliett':'Sunset','Infinity':'Abyss','Rook':'Corrode','Plummet':'Summit'}
b=open(f,'rb').read(300000); base=datetime.datetime(1,1,1)
lo=(datetime.datetime(2025,1,1)-base).total_seconds()*1e7; hi=(datetime.datetime(2030,1,1)-base).total_seconds()*1e7
ts=None
for i in range(0,4000):
    v=struct.unpack_from('<q',b,i)[0]
    if lo<v<hi: ts=(base+datetime.timedelta(microseconds=v/10)-datetime.timedelta(hours=3)).strftime('%Y-%m-%d %H:%M'); break
m=re.search(rb'/Game/Maps/([A-Za-z0-9_]+)/',b); rel=re.search(rb'release-([0-9.]+)',b)
mp=m.group(1).decode() if m else '?'
h=dict(date=ts,map=MAPS.get(mp,mp),map_code=mp,patch=rel.group(1).decode() if rel else '?')
json.dump(h,open(out,'w'),ensure_ascii=False); print(h)
