import sys,subprocess,numpy as np
sys.path.insert(0,'.')
SR=8000
def load(f,a=0,d=None):
    c=["ffmpeg","-v","error","-ss",str(a)]+(["-t",str(d)] if d else [])+["-i",f,"-ac","1","-ar",str(SR),"-f","f32le","-"]
    return np.frombuffer(subprocess.run(c,capture_output=True).stdout,np.float32)
def env(y):
    h=80;n=len(y)//h;e=np.abs(y[:n*h]).reshape(n,h).mean(1);d=np.maximum(0,np.diff(e,prepend=e[0]));return (d-d.mean())/(d.std()+1e-9)
proj,vid=sys.argv[1],sys.argv[2]
ns={};exec(open(proj+'/edit.py').read().split("LYRICS")[0],ns)
pre=(ns["PREROLL"][1]-ns["PREROLL"][0]) if "PREROLL" in ns else 0
c0=ns["CLIP"][0]
v=env(load(vid,pre+2,8)); s=env(load(proj+'/'+ns["SONG"]))
c=np.correlate(s,v,'valid'); k=c.argmax()*80/SR
print(proj.split('/')[-1], f"video {pre+2:.2f}s = song {k:.3f}s, expected {c0+2:.3f}, diff {k-(c0+2):+.3f}")
