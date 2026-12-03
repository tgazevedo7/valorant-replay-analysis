import sys,os,json,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib2 import *
B=json.load(open(f'{D}/blinds.json')); inst={int(k):v for k,v in B['inst'].items()}
mypawn=ps_pawn[ME]; pawn2ps={v:k for k,v in ps_pawn.items()}
myproj={a for a,i in inst.items() if i==mypawn}
mine=[b for b in B['blinds'] if b['cause'] in myproj and 'Paprika_Q' in b['cfg']]
kl=sorted(kills)
out=dict(proj=len(myproj),proj_popped=len({b['cause'] for b in mine}),enemy=0,enemy_real=0,ally_real=0,self_real=0,kills_on_blinded=0,events=[])
for b in mine:
    v=pawn2ps.get(b['victim'])
    if v is None: continue   # pets etc
    real=b['dur']>=0.5
    if v==ME: out['self_real']+=real; who='você'
    elif team.get(v)==team.get(ME): out['ally_real']+=real; who='aliado'
    else:
        out['enemy']+=1; out['enemy_real']+=real; who='inimigo'
        if real:
            k=[x for x in kl if x[2]==v and b['t']<=x[0]<=b['t']+b['dur']*1000+1000 and team.get(x[1])==team.get(ME)]
            out['kills_on_blinded']+=bool(k)
    out['events'].append(dict(r=(rnd(b['t']) or -1)+1,who=who,victim=LABEL.get(v),dur=round(b['dur'],2)))
json.dump(out,open(f'{D}/blindstats.json','w'),ensure_ascii=False)
print(D[-8:],{k:v for k,v in out.items() if k!='events'})
for e in out['events']: print('   ',e)
