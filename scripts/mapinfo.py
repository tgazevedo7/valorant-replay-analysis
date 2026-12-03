import json,os,base64
MD=os.path.join(os.path.expanduser(os.environ.get('VRA_OUT','~/vod-export')),'replay2d','maps')
def load_maps():
    raw=open(f'{MD}/maps.json','rb').read()
    for enc in ('utf-8-sig','utf-16'):
        try: return json.loads(raw.decode(enc))['data']
        except Exception: pass
def get(code):
    for x in load_maps():
        if x.get('mapUrl','').split('/')[-1]==code and x.get('xMultiplier'):
            img=f"{MD}/{x['uuid']}.png"
            return dict(xm=x['xMultiplier'],ym=x['yMultiplier'],xa=x['xScalarToAdd'],ya=x['yScalarToAdd'],
              img='data:image/png;base64,'+base64.b64encode(open(img,'rb').read()).decode() if os.path.exists(img) else None,
              callouts=[[(c.get('superRegionName') or '')+' '+(c.get('regionName') or ''),c['location']['x'],c['location']['y']] for c in x.get('callouts') or []])
