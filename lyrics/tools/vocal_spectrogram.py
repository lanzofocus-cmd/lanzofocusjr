import sys,librosa,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
f,t0,t1,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
marks=[]  # optional label@time pairs
for a in sys.argv[5:]:
  l,t=a.rsplit('@',1); marks.append((l,float(t)))
y,sr=librosa.load(f,sr=22050,offset=t0,duration=t1-t0)
S=librosa.amplitude_to_db(np.abs(librosa.stft(y,n_fft=2048,hop_length=128)),ref=np.max)
fig,ax=plt.subplots(2,1,figsize=(22,7),sharex=True,gridspec_kw=dict(height_ratios=[3,1]))
ax[0].imshow(S[:300],origin='lower',aspect='auto',extent=[t0,t1,0,300*sr/2048],vmin=-70,cmap='magma')
o=librosa.onset.onset_strength(y=y,sr=sr,hop_length=128)
ax[1].plot(t0+np.arange(len(o))*128/sr,o)
for l,t in marks:
  for a_ in ax: a_.axvline(t,color='cyan',lw=1)
  ax[0].text(t,3000,l,color='cyan',fontsize=12,rotation=90)
ax[1].set_xticks(np.arange(np.ceil(t0*10)/10,t1,0.1),minor=True); ax[1].set_xticks(np.arange(np.ceil(t0*2)/2,t1,0.5)); ax[1].grid(which='both',alpha=.4)
plt.tight_layout(); plt.savefig(out,dpi=60)
