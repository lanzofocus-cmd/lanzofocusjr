import sys,subprocess,numpy as np,glob
U="/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
def outro(ref):
    d=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",ref],capture_output=True,text=True).stdout)
    t0=max(0,d-8)
    w,h=120,214
    raw=subprocess.run(["ffmpeg","-v","error","-ss",str(t0),"-i",ref,"-vf",f"fps=30,scale={w}:{h}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3).astype(int)
    for i,f in enumerate(a):
        red=((f[...,0]>220)&(f[...,1]<90)&(f[...,2]>40)&(f[...,2]<140)).sum()
        cy=((f[...,0]<90)&(f[...,1]>200)&(f[...,2]>200)).sum()
        dark=(f.mean()<40)
        if red>25 and cy>25 or (dark and red+cy>40):
            return t0+i/30
    return d
if __name__=="__main__":
    for pid in sys.argv[1:]:
        ref=glob.glob(f"{U}/{pid}-*.mp4")[0]; print(pid,round(outro(ref),2))
