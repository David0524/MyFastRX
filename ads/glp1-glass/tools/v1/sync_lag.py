"""Measure lip-sync error of a retime map: warp the source video's own audio
through the map, then cross-correlate its loudness envelope against our voice
in 1 s windows. Positive lag = mouth late. Usage: sync_lag.py ours.wav src.wav map.json"""
import sys,json,numpy as np,librosa
ours,_=librosa.load(sys.argv[1],sr=16000); src,_=librosa.load(sys.argv[2],sr=16000)
m=json.load(open(sys.argv[3])); m=m['anchors'] if isinstance(m,dict) else m
ot=np.array([a for a,b in m]); vt=np.array([b for a,b in m])
t=np.arange(len(ours))/16000
w=np.interp(np.interp(t,ot,vt),np.arange(len(src))/16000,src)
hop=160
def env(x):
    e=np.log(librosa.feature.rms(y=x,frame_length=400,hop_length=hop)[0]+1e-4)
    return e
a=env(ours); b=env(w); n=min(len(a),len(b)); a,b=a[:n],b[:n]
L=30; rows=[]
for s in range(0,int(n/100)):
    i0,i1=s*100,(s+1)*100
    if i1+L>n or i0-L<0: continue
    x=a[i0:i1]-a[i0:i1].mean()
    best=max(((np.corrcoef(x,b[i0+k:i1+k])[0,1]),k) for k in range(-L,L+1))
    rows.append((s,best[1]*10,best[0]))
    print(f'{s:2d}-{s+1:2d}s  lag {best[1]*10:+4d} ms  corr {best[0]:.2f}')
