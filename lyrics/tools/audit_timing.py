import sys, importlib.util, numpy as np, librosa, torch
import torchaudio.functional as F
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
from transformers.utils import logging; logging.set_verbosity_error()
sp=importlib.util.spec_from_file_location("s",sys.argv[1]); S=importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
voc=sys.argv[2]
# word list: (t, text) flattened
words=[]
for sc in S.SCREENS:
    if sc["kind"]=="big":
        w=sc["word"]; words.append((sc["t"], w if isinstance(w,str) else w[-1][1]))
    else:
        for t,w in sc["words"]: words.append((t, w if isinstance(w,str) else w[-1][1]))
clean=lambda s: ''.join(c for c in s.upper() if c.isalpha())
canon={"SMIIILEEE":"SMILE","BAAACK":"BACK","HEAART":"HEART","SWEEET":"SWEET"}
# backtracked onsets
y,sr=librosa.load(voc,sr=22050)
on=librosa.onset.onset_detect(y=y,sr=sr,hop_length=128,backtrack=True,units='time',delta=0.04)
# aligner in windows of ~4 s around groups
name="facebook/wav2vec2-large-960h-lv60-self"
p=Wav2Vec2Processor.from_pretrained(name); m=Wav2Vec2ForCTC.from_pretrained(name).eval(); vocab=p.tokenizer.get_vocab()
y16,_=librosa.load(voc,sr=16000)
def align(a,b,ws):
    wav=y16[int(a*16000):int(b*16000)]
    with torch.inference_mode(): lp=torch.log_softmax(m(torch.tensor(wav)[None]).logits,-1)
    seq=[];idx=[]
    for i,w in enumerate(ws):
        if i: seq.append(vocab['|']); idx.append(-1)
        for c in w: seq.append(vocab[c]); idx.append(i)
    al,sc=F.forced_align(lp,torch.tensor([seq]),blank=vocab['<pad>'])
    r=len(wav)/16000/lp.shape[1]; st={}
    for s_,ii in zip(F.merge_tokens(al[0],sc[0].exp()),idx):
        if ii>=0: st.setdefault(ii,a+s_.start*r)
    return [st[i] for i in range(len(ws))]
res=[None]*len(words)
# groups: split where my times gap; windows of consecutive words spanning <=4.5s
i=0
while i<len(words):
    j=i
    while j+1<len(words) and words[j+1][0]-words[i][0]<3.6: j+=1
    a=max(0,words[i][0]-0.35); b=min(len(y16)/16000, words[j][0]+0.7)
    ws=[canon.get(clean(w),clean(w)) for _,w in words[i:j+1]]
    for k,v in enumerate(align(a,b,ws)): res[i+k]=v
    i=j+1
for (t,w),al in zip(words,res):
    near=[o for o in on if t-0.20<=o<=t+0.10]
    o=min(near,key=lambda x:abs(x-t)) if near else None
    flag=''
    if al is not None and t-al>0.06: flag+=' ALIGN-EARLIER'
    if o is not None and t-o>0.06: flag+=' ONSET-EARLIER'
    print(f"{w:10s} mine {t:6.2f}  align {al:6.2f} ({al-t:+.2f})  onset {o if o is None else round(o,2)}{'' if o is None else f' ({o-t:+.2f})'}{flag}")
