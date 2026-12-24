# Counts the characters that change color from one pose to the next while the game plays by itself.
# Every character goes through routine $100E (E = pose, B and C = position, A = flags). A character is followed from one
# frame to the next by the place that draws it (return address) and its position; its color is the palettes of the pieces
# of its pose in the cartridge. The hit flash (bit 4 of the flags) is a wanted color change: those frames are left out.
# Needs: pyboy.   usage: pose_colors.py batman-dx.gbc stage frames series [--mortal]
#   Batman is kept alive, unless --mortal is given (needed to see his death).
import sys,random,collections
from pyboy import PyBoy
ROM=sys.argv[1]; stage,N,seed=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); mortal='--mortal' in sys.argv
D=open(ROM,'rb').read(); BASE=0x512A
def colors(pose):                          # palettes of the pieces of a pose, read in the table (bank 1)
    p=D[BASE+2*pose]|D[BASE+2*pose+1]<<8; h=D[p]
    return tuple(sorted({D[p+4+4*i]&7 for i in range((h&15)*(2 if h&16 else 1))}))
PAL=[colors(k) for k in range(119)]
pb=PyBoy(ROM,window='null',cgb=True,sound_emulated=False); m=pb.memory; r=pb.register_file
S=dict(reads=0,started=False); drawn=[]
def st(c): r.A=stage; S['started']=True    # force the starting stage ($C0C2)
pb.hook_register(0,0x0477,st,None)
rnd=random.Random(stage*100+seed); plan=[0]*200
while len(plan)<N*3:
    plan+=[rnd.choice([0x10,0x10,0x10,0x11,0x12,0x10|0x40,0x20,0x02,0x01])]*rnd.choice([4,8,20])+[0]*2
def joy(c):
    if S['started']: r.C=plan[S['reads']] if S['reads']<len(plan) else 0; S['reads']+=1
for a in (0x0D1F,0x0E85): pb.hook_register(0,a,joy,None)
def draw(c):
    if S['started'] and r.E<119: drawn.append((m[r.SP]|m[r.SP+1]<<8,r.E,r.B,r.C,r.A))
pb.hook_register(0,0x100E,draw,None)
f=0
while not S['started'] and f<5000:
    if f%300==200: pb.button_press('start')
    if f%300==210: pb.button_release('start')
    pb.tick(1,False); f+=1
assert S['started'],"the game did not start"
near=lambda a,b: min((a-b)&255,(b-a)&255)
last=[]; count=collections.Counter(); seen=collections.Counter()
for f in range(N):
    if not mortal and f%2==0: m[0xC0C8]=4; m[0xC0C7]=3
    del drawn[:]; pb.tick(1,False)
    if not drawn: last=[l for l in last if f-l[4]<8]; continue
    now=[]
    for who,pose,y,x,flags in drawn:
        if flags&0x10: continue
        seen[pose]+=1
        old=[l for l in last if l[0]==who and near(l[2],y)<=12 and near(l[3],x)<=12]
        if old:
            l=min(old,key=lambda l: near(l[2],y)+near(l[3],x)); last.remove(l)
            if PAL[l[1]]!=PAL[pose]: count[tuple(sorted((l[1],pose)))]+=1
        now.append((who,pose,y,x,f))
    last=now+[l for l in last if f-l[4]<8]
pb.stop(save=False)
print("stage %d, series %d, %d frames: %d color changes"%(stage,seed,N,sum(count.values())))
for (a,b),n in count.most_common(): print("  poses %3d and %3d, palettes %s and %s: %d"%(a,b,PAL[a],PAL[b],n))
mixed=[k for k in sorted(seen) if len(PAL[k])>1]
if mixed: print("  poses seen with several palettes at once:",', '.join(map(str,mixed)))
print("  poses seen:",' '.join(map(str,sorted(seen))))
