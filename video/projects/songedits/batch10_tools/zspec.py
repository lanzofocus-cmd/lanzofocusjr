import sys, json, re; sys.path.insert(0,'/home/user/lanzofocusjr/video')
import songedit as se, numpy as np
from PIL import Image, ImageDraw, ImageFont
proj='/tmp/claude-0/x1/p'
y=se.load(proj+'/song.m4a',0,None)
NF,HP=1024,128
win=np.hanning(NF).astype(np.float32); n=1+(len(y)-NF)//HP
fr=np.lib.stride_tricks.as_strided(y,(n,NF),(y.strides[0]*HP,y.strides[0]))
X=np.abs(np.fft.rfft(fr*win,axis=1)).astype(np.float32); f=np.fft.rfftfreq(NF,1/se.SR); dt=HP/se.SR
lim=min(int(32/dt),len(X)); Xs=X[:lim]
F=Xs[:,f<5000]; F=F/(np.linalg.norm(F,axis=1,keepdims=True)+1e-9)
S=F@F.T; m=int(1.0/dt)
for i in range(lim): S[i,max(0,i-m):i+m]=-1
nn=np.argpartition(-S,24,axis=1)[:,:24]; del S
V=np.maximum(Xs-np.median(Xs[nn],axis=1),0)
band=(f>=150)&(f<=3500)
img=np.log1p(40*V[:,band]/(V[:,band].max()+1e-9))
# onset ticks: spectral flux
env=V[:,band].sum(axis=1)
src=open(proj+'/edit.py').read()
pins=[(float(a),w) for a,w in re.findall(r"\{=?([\d.]+)\}\*?([^\s*]+)",src.split("LYRICS")[1])]
def chunk(t0,t1,pxs=740,h=230):
    print("chunk",t0,t1,img.shape,dt,file=sys.stderr)
    a,b=int(t0/dt),int(t1/dt); im=img[a:b].T[::-1]
    im=(255*im/(np.percentile(img,99.7)+1e-9)).clip(0,255).astype(np.uint8)
    I=Image.fromarray(im).resize((int((t1-t0)*pxs),h)).convert("RGB"); d=ImageDraw.Draw(I)
    fnt=ImageFont.load_default(15)
    for tt,w in pins:
        if t0<=tt<t1:
            x=(tt-t0)*pxs; d.line([(x,0),(x,h)],fill=(255,60,60),width=2); d.text((x+3,3),w,fill=(255,255,0),font=fnt)
    for s in np.arange(np.ceil(t0*4)/4,t1,0.25):
        x=(s-t0)*pxs; d.text((x,h-16),f"{s:.2f}",fill=(120,200,255),font=ImageFont.load_default(13)); d.line([(x,h-24),(x,h-18)],fill=(120,200,255))
    return I
a,b=float(sys.argv[1]),float(sys.argv[2]); step=2.6
imgs=[]; t=a
while t<b-0.05: imgs.append(chunk(t,min(t+step,b))); t+=step
W=max(i.width for i in imgs); S_=Image.new("RGB",(W,sum(i.height+4 for i in imgs)))
yy=0
for i in imgs: S_.paste(i,(0,yy)); yy+=i.height+4
S_.save(sys.argv[3])
