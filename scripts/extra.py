# Filtra as linhas uteis do events.ndjson (sem movimento/spam) -> extra.ndjson.gz
import sys, re, gzip
src=sys.argv[1]; dst=sys.argv[2]
DROP_HEAD=(b'ReplaysClientReceiveRemoteCharacterUpdates', b'TimedBomb.TimedBomb_C', b'FXC_Footstep', b'NetworkedRandomNumber')
PAWN=re.compile(rb'"export_group_path":"/Game/Characters/[A-Za-z]+/[A-Za-z]+_PC\.')
KEEP_PAWN=(b'CrouchHeld',b'"PlayerState"',b'"Controller"',b'FocusProjectiles',b'IsPlayerCharacter',b'"Owner"')
n=k=0
with open(src,'rb') as f, gzip.open(dst,'wb',compresslevel=3) as g:
    for line in f:
        n+=1
        h=line[:600]
        if any(d in h for d in DROP_HEAD): continue
        if b'"export_group_received"' in h[:40]:
            if b'BombGameState.BombGameState_C' in h:
                if not any(x in line for x in (b'RoundParticipantsInfos',b'"Phase"',b'BombState',b'MatchState')): continue
            elif PAWN.search(h):
                if not any(x in line for x in KEEP_PAWN): continue
            elif b'"decoded_field_count":1,' in h and b'"payload":{"ReplicatedMovement"' in line[:1200]:
                continue
        g.write(line); k+=1
print('linhas',n,'mantidas',k)
