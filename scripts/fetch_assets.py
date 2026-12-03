# Baixa minimapas e ícones da valorant-api.com (arte da Riot; não vai no repositório).
# Saída: $VRA_OUT/replay2d/maps/ (maps.json + <uuid>.png) e $VRA_OUT/replay2d/icons.json
import os, json, io, base64, urllib.request
OUT = os.path.join(os.path.expanduser(os.environ.get('VRA_OUT', '~/vod-export')), 'replay2d')
MD = os.path.join(OUT, 'maps'); os.makedirs(MD, exist_ok=True)
API = 'https://valorant-api.com/v1'

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'valorant-replay-analysis'}), timeout=60) as r:
        return r.read()

def small(png, size=56):
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(png)).convert('RGBA'); im.thumbnail((size, size))
        b = io.BytesIO(); im.save(b, 'PNG'); png = b.getvalue()
    except ImportError:
        pass
    return 'data:image/png;base64,' + base64.b64encode(png).decode()

maps = json.loads(get(f'{API}/maps'))
open(f'{MD}/maps.json', 'w', encoding='utf-8').write(json.dumps(maps))
for m in maps['data']:
    if m.get('displayIcon') and m.get('xMultiplier'):
        open(f"{MD}/{m['uuid']}.png", 'wb').write(get(m['displayIcon']))
print('minimapas ok')

agents = json.loads(get(f'{API}/agents?isPlayableCharacter=true'))['data']
icons, names = {}, {}
for a in agents:
    dev = a['developerName']
    if a.get('displayIcon'):
        icons[dev] = small(get(a['displayIcon'])); names[dev] = a['displayName']
    for ab in a.get('abilities') or []:
        if ab.get('displayIcon') and ab.get('slot'):
            k = f"{dev}_{ab['slot']}"; icons[k] = small(get(ab['displayIcon'])); names[k] = ab['displayName']
icons['_names'] = names
json.dump(icons, open(f'{OUT}/icons.json', 'w'))
print('ícones ok:', len(names))
