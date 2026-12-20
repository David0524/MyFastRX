# Dense audio-to-audio alignment: our final voice -> the lip-sync video's own audio (which matches its mouth exactly).
# Writes anchors [[t_out, t_src], ...] every 10 ms for retime.py (ANCHORS_FILE).
import sys, json, numpy as np, librosa
from scipy.ndimage import gaussian_filter1d
ours_f, src_f, out_f, lead = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv)>4 else 0.0
sr=16000; hop=160
def feats(f):
    x,_=librosa.load(f,sr=sr)
    m=librosa.feature.mfcc(y=x,sr=sr,n_mfcc=20,hop_length=hop,n_fft=512)[1:]          # drop c0 (loudness)
    m=(m-m.mean(1,keepdims=True))/(m.std(1,keepdims=True)+1e-9)
    e=librosa.feature.rms(y=x,frame_length=400,hop_length=hop)[0]; e=np.log(e+1e-4)
    d=np.vstack([m, librosa.feature.delta(m), 2.0*(e-e.mean())/e.std()])
    return d, len(x)/sr
A,la=feats(ours_f); B,lb=feats(src_f)
D,wp=librosa.sequence.dtw(X=A,Y=B,metric='cosine',step_sizes_sigma=np.array([[1,1],[1,2],[2,1]]),weights_mul=np.array([1,1,1]))
wp=wp[::-1]
n=A.shape[1]; m=np.zeros(n); c=np.zeros(n)
for i,j in wp: m[i]+=j; c[i]+=1
have=c>0; m=np.interp(np.arange(n),np.where(have)[0],m[have]/c[have])
m=gaussian_filter1d(m,sigma=5)                       # 50 ms smoothing
m=np.maximum.accumulate(m)
idx=np.arange(0,n,5)
t=idx*hop/sr; s=m[idx]*hop/sr
A_=[[float(a),float(b)] for a,b in zip(t,s)]
json.dump(A_,open(out_f,'w'))
sp=np.diff(s)/np.diff(t)
print('frames',n,'src span %.2f-%.2f'%(s[0],s[-1]),'speed min %.2f max %.2f'%(sp.min(),sp.max()))
for w in range(0,int(t[-1])):
    k=(t>=w)&(t<w+1); kk=k[:-1]; print(' %2d-%2d s  speed mean %.2f min %.2f max %.2f'%(w,w+1,np.mean(sp[kk]),sp[kk].min(),sp[kk].max()))
