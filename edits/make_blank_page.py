"""Paint the highlighted quote out of one of the user's book-page photos -> square blank page for make_paper_quote.py.
Usage: python3 -I edits/make_blank_page.py PHOTO.jpg OUT.png"""
import sys, numpy as np
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
a=np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
h,w=a.shape[:2]
yel=(a[...,1]-a[...,2]>70)
ys,xs=np.where(yel); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
# ink outside the bars on the same lines (e.g. text running past a bar)
ink=(a.mean(2)<110); band=ink[y0-20:y1+20]; cx=np.where(band.any(0))[0]
x0=min(x0,cx.min()); x1=max(x1,cx.max())
pad=22; x0,x1,y0,y1=max(0,x0-pad),min(w,x1+pad),y0-pad,y1+pad
hgt=y1-y0; dy=hgt+40 if y1+hgt+80<h else -(hgt+40)
m=np.zeros((h,w),np.uint8); m[y0:y1,x0:x1]=255
m=np.asarray(Image.fromarray(m).filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32)[...,None]/255
patch=a.copy(); patch[y0-25:y1+25]=a[y0-25+dy:y1+25+dy]
from scipy.ndimage import gaussian_filter1d
Y0,Y1=y0-25,y1+25
def band(img,ya,yb): return gaussian_filter1d(img[ya:yb].mean(0),25,axis=0)  # per-column colour, smoothed in x
top=band(a,Y0-14,Y0)/band(a,Y0-14+dy,Y0+dy); bot=band(a,Y1,Y1+14)/band(a,Y1+dy,Y1+14+dy)
t=np.linspace(0,1,Y1-Y0)[:,None,None]
patch[Y0:Y1]*=top[None]*(1-t)+bot[None]*t
o=a*(1-m)+patch*m
s=min(w,h); cy=(y0+y1)//2; t=int(np.clip(cy-s//2,0,h-s)); l=(w-s)//2
Image.fromarray(o[t:t+s,l:l+s].clip(0,255).astype(np.uint8)).save(out)
print(out,(w,h),'box',(x0,x1,y0,y1),'dy',dy)
