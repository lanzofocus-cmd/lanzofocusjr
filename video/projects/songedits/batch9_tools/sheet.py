import subprocess,sys
from PIL import Image, ImageDraw, ImageFont
v,out=sys.argv[1],sys.argv[2]; step=float(sys.argv[3]) if len(sys.argv)>3 else 0.5
d=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",v],capture_output=True,text=True).stdout)
w,h=240,135; raw=subprocess.run(["ffmpeg","-v","error","-i",v,"-vf",f"fps={1/step},scale={w}:{h}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
n=len(raw)//(w*h*3); cols=10
S=Image.new("RGB",(cols*w,((n+cols-1)//cols)*h))
for i in range(n):
    im=Image.frombytes("RGB",(w,h),raw[i*w*h*3:(i+1)*w*h*3]); ImageDraw.Draw(im).text((3,2),f"{i*step:.1f}",fill=(255,0,0),font=ImageFont.load_default(14)); S.paste(im,((i%cols)*w,(i//cols)*h))
S.save(out,quality=85)
