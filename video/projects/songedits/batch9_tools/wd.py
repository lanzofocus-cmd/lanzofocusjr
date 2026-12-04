import subprocess, numpy as np, glob
from faster_whisper import WhisperModel
SR=16000
m=WhisperModel("small.en",device="cpu",compute_type="int8",download_root="/home/user/lanzofocusjr/video/tts/whisper")
U="/root/.claude/uploads/f6d978c0-380d-5f3b-8900-b29136dfebd4"
for l in open("/tmp/claude-0/b9/map.txt"):
    n,i=l.split()[:2]; f=glob.glob(f"{U}/{i}*")[0]
    y=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout,np.float32)
    seg,_=m.transcribe(y,word_timestamps=True,beam_size=5,temperature=0,condition_on_previous_text=False)
    print("==",n,flush=True)
    for s in seg: print("  "+" ".join(f"{{{w.start:.2f}}}{w.word.strip()}" for w in s.words),flush=True)
print("DONE")
