import subprocess,sys,numpy as np
from PIL import Image, ImageDraw, ImageFont
src,out,a,b,step,crop,w,cols=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),sys.argv[6],int(sys.argv[7]),int(sys.argv[8])
raw=subprocess.run(["ffmpeg","-v","error","-ss",str(a),"-t",str(b-a),"-i",src,"-vf",f"fps={1/step},crop={crop},scale={w}:-2","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
# find h
import math
probe=subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height","-of","csv=p=0",src],capture_output=True,text=True).stdout.strip().split(",")
n=None
for h in range(10,2000):
    if len(raw)%(w*h*3)==0 and abs(len(raw)//(w*h*3)-(b-a)/step)<3: n=len(raw)//(w*h*3);break
tiles=[]
for i in range(n):
    im=Image.frombytes("RGB",(w,h),raw[i*w*h*3:(i+1)*w*h*3]); ImageDraw.Draw(im).text((3,2),f"{a+i*step:.2f}",fill=(255,0,0),font=ImageFont.load_default(16)); tiles.append(im)
S=Image.new("RGB",(cols*w,((n+cols-1)//cols)*h))
for k,im in enumerate(tiles): S.paste(im,((k%cols)*w,(k//cols)*h))
S.save(out,quality=85)
