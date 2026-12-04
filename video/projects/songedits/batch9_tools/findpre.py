import sys; sys.path.insert(0,'/home/user/lanzofocusjr/video')
import songedit as se, numpy as np
proj=sys.argv[1]; lo=float(sys.argv[2]) if len(sys.argv)>2 else 0; hi=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
ns={}; exec(open(proj+'/edit.py').read().split("LYRICS")[0],ns)
y=se.load(proj+'/song.m4a',0,None); se.vocal_env(y); e=se.VOICE['e']; full=se.onset_env(y,30,8000)
beats,bpm=se.beat_grid(full,len(y)/se.SR); per=60/bpm; ph=beats[0]
t=np.arange(len(e))*se.DT; end=ns['CLIP'][1]; res=[]
c0=ns['CLIP'][0]
for k in range(-int(c0/per)-1,int(end/per)):
    b=c0+k*per; a=b-1.5
    if a<0.3 or b>end-0.5 or b<lo or b>hi: continue
    m=(t>=a)&(t<b); res.append((round(float(e[m].mean()),2),round(float(e[m].max()),2),round(a,2),round(b,2)))
print("bpm %.1f"%bpm, sorted(res)[:5])
