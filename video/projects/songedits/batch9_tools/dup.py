import sys,subprocess,glob,numpy as np
SR=8000
def load(f):
    return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,stdin=subprocess.DEVNULL).stdout,np.float32)
def env(y):
    h=80;n=len(y)//h;e=np.abs(y[:n*h]).reshape(n,h).mean(1);d=np.maximum(0,np.diff(e,prepend=e[0]));return (d-d.mean())/(d.std()+1e-9)
U="/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
songs={f:env(load(f)) for f in sorted(set(glob.glob("/tmp/claude-0/batch*/*/song.m4a")+glob.glob("/tmp/claude-0/batch*/p/*/song.m4a")+glob.glob("/tmp/claude-0/hm*/song.m4a")+glob.glob("/tmp/claude-0/imp*/song.m4a")))}
print(len(songs),"songs",flush=True)
for l in open("map.txt"):
    n,i=l.split()[:2]; f=glob.glob(f"{U}/{i}*")[0]
    y=load(f); r=env(y[int(2*SR):int(10*SR)]); best=(0,None,0)
    for s,E in songs.items():
        if len(E)<len(r): continue
        c=np.correlate(E,r,'valid')/len(r); k=c.argmax()
        if c[k]>best[0]: best=(c[k],s,k*80/SR-0)
    print(n,f"{best[0]:.2f}",best[1],f"{best[2]:.1f}s",flush=True)
print("DUPDONE")
