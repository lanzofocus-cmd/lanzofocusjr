import sys, subprocess, numpy as np
from PIL import Image, ImageFilter
W,H=1920,1080
src,dst=sys.argv[1],sys.argv[2]
def box(a,r):
    p=np.pad(a,((r+1,r),(r+1,r))+((0,0),)*(a.ndim-2)); c=p.cumsum(0).cumsum(1)
    return c[2*r+1:,2*r+1:]-c[:-2*r-1,2*r+1:]-c[2*r+1:,:-2*r-1]+c[:-2*r-1,:-2*r-1]
def dil(m,k): return np.asarray(Image.fromarray(m.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(k)))>0
def inpaint(reg,m):
    w=(~m).astype(np.float32); out=reg.copy()
    for r in (4,10,25,60):
        num=box(reg*w[...,None],r); den=box(w,r)[...,None]
        e=num/np.maximum(den,1e-6); fill=m&(den[...,0]>1)
        out[fill]=e[fill]; w=np.where(fill,1.0,w); reg=out.copy(); m=m&~fill
        if not m.any(): break
    return out
lm=np.asarray(Image.open('/home/user/lanzofocusjr/lyrics/assets/astre_mask.png'),np.float32)/255
lm=lm[140:368,117:718]                       # content bbox (+8 px)
def logo(wc):
    w=int(wc*lm.shape[1]/(lm.shape[1]-16)); h=int(w*lm.shape[0]/lm.shape[1])
    return np.asarray(Image.fromarray((lm*255).astype(np.uint8)).resize((w,h),Image.LANCZOS),np.float32)/255
def grab(n):
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',src,'-vf',f'select=eq(n\\,{n})','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(H,W,3).astype(np.float32)
def devmask(reg,thr):
    bg=np.median(np.concatenate([reg[:6].reshape(-1,3),reg[-6:].reshape(-1,3)]),0)
    return np.abs(reg-bg).max(-1)>thr, bg
# bottom watermark: fixed mask from a clean frame
BY0,BY1,BX0,BX1=950,1078,700,1220
ref=grab(150)[BY0:BY1,BX0:BX1]
core,_=devmask(ref,40); bm=dil(devmask(ref,8)[0],11)
ys,xs=np.where(core); bcx,bcy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2
L_small=logo((xs.max()-xs.min())*0.55)
# end card: measure big logo width on a late frame
EY0,EY1,EX0,EX1=600,830,380,1540
n_tot=int(float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src]))*30)
m_end,_=devmask(grab(n_tot-5)[EY0:EY1,EX0:EX1],30)
ys2,xs2=np.where(m_end); L_big=logo((xs2.max()-xs2.min())*0.55)
def paste(img,L,cx,cy,col):
    h,w=L.shape; x0,y0=int(cx-w/2),int(cy-h/2); sub=img[y0:y0+h,x0:x0+w]
    a=L[...,None]; sub[:]=sub*(1-a)+col*a
dec=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-i',src,
    '-map','0:v','-map','1:a?','-c:a','copy','-c:v','libx264','-crf','18','-preset','slow','-tune','animation','-maxrate','7M','-bufsize','14M',
    '-pix_fmt','yuv420p','-movflags','+faststart',dst],stdin=subprocess.PIPE)
end_on=False; n=0
while True:
    b=dec.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    img=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)
    reg=img[BY0:BY1,BX0:BX1]
    bg=inpaint(reg,bm); tint=np.median(reg[core],0)
    present=np.abs(tint-np.median(bg[core],0)).max()>25
    if present:
        img[BY0:BY1,BX0:BX1]=bg
        paste(img,L_small,BX0+bcx,BY0+bcy,tint)
    elif n>60: end_on=True
    if end_on:
        reg=img[EY0:EY1,EX0:EX1]; m,bgc=devmask(reg,18)
        if m.sum()>300:
            ys,xs=np.where(m); w8=np.abs(reg-bgc).max(-1)[m]
            tint=np.median(reg[m&(np.abs(reg-bgc).max(-1)>np.percentile(w8,70))],0)
            cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2
            img[EY0:EY1,EX0:EX1]=inpaint(reg,dil(m,9))
            paste(img,L_big,EX0+cx,EY0+cy,tint)
    enc.stdin.write(np.clip(img,0,255).astype(np.uint8).tobytes()); n+=1
enc.stdin.close(); enc.wait(); print(dst,n)
