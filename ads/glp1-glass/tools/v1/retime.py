import os
import numpy as np, subprocess, wave, json, sys
from faster_whisper import WhisperModel
src, audio, out, W, H = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
m=WhisperModel('small.en',device='cpu',compute_type='int8')
def rd16(f):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',f,'-ar','16000','-ac','1','/tmp/_retime_tmp.wav'],check=True)
    w=wave.open('/tmp/_retime_tmp.wav'); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
import re, difflib
P='Wait... GLP-1s starting at just fifty-eight dollars a month? That\'s for Semaglutide. And Tirzepatide starts at just seventy-nine dollars.'
def words(f):
    segs,_=m.transcribe(rd16(f),beam_size=5,word_timestamps=True,initial_prompt=P)
    return [(re.sub(r'[^a-z0-9]','',w.word.lower()),w.start,w.end) for s in segs for w in s.words]
ow=[(w,a+float(os.environ.get('AUDIO_SHIFT','0')),b+float(os.environ.get('AUDIO_SHIFT','0'))) for w,a,b in words(os.environ.get('TRANSCRIBE_AUDIO',audio))]; vw=words(src)
print('AUD',' '.join(w[0] for w in ow)); print('VID',' '.join(w[0] for w in vw))
sm=difflib.SequenceMatcher(None,[w[0] for w in ow],[w[0] for w in vw],autojunk=False)
o=[];v=[]
for tag,a1,a2,b1,b2 in sm.get_opcodes():
    if tag=='equal' or (tag=='replace' and a2-a1==b2-b1):
        for k in range(a2-a1): o.append(ow[a1+k][1:]); v.append(vw[b1+k][1:])
print('matched',len(o),'of',len(ow),len(vw))
A=[(0.0,0.0)]
for i,((os_,oe),(vs,ve)) in enumerate(zip(o,v)):
    A.append(((os_+oe)/2,(vs+ve)/2))
    if i==0 or os_-o[i-1][1]>0.25: A.insert(len(A)-1,(os_,vs))
    if i==len(o)-1 or o[i+1][0]-oe>0.25: A.append((oe,ve))
import os
if os.environ.get('OVERRIDE'):
    ov=[tuple(map(float,p.split(':'))) for p in os.environ['OVERRIDE'].split(',')]
    lim=max(a for a,_ in ov); A=[p for p in A if p[0]>lim]+[(0.0,0.0)]+ov
A.sort()
while True:
    sl=[(A[i+1][1]-A[i][1])/max(A[i+1][0]-A[i][0],1e-3) for i in range(len(A)-1)]
    bad=[i for i,x in enumerate(sl) if (x<0.55 or x>float(os.environ.get('MAXS','1.8'))) and i+1<len(A)-1]
    if not bad: break
    A.pop(bad[0]+1)
if os.environ.get('ANCHORS_FILE'):
    # dense alignment (e.g. DTW of our voice vs the source video's own audio) replaces word anchors
    A=[tuple(p) for p in json.load(open(os.environ['ANCHORS_FILE']))]
alen=len(rd16(audio))/16000
fps=24.0
vd=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src],capture_output=True,text=True).stdout)
tail=0.6
A.append((alen+tail, A[-1][1]+(alen+tail-A[-1][0])))
A=sorted(set(A)); ot=np.array([a for a,b in A]); vt=np.array([b for a,b in A])
vt=np.maximum.accumulate(vt)
json.dump({'anchors':A},open(out+'.map.json','w'))
raw=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',src,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
fr=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
nout=int((alen+tail)*fps)
p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-i',audio,'-map','0:v','-map','1:a','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-af','apad','-c:a','aac','-b:a','256k','-shortest',out],stdin=subprocess.PIPE)
# Optical-flow frame interpolation (replaces crossfade blending): DIS flow both ways at half res,
# linear-motion intermediate flows (Super SloMo approximation), backward warps of both neighbours,
# occlusion-aware blend (where the two warps disagree, trust the temporally nearer frame).
import cv2
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST if os.environ.get('FASTFLOW') else 2)
gy,gx=np.mgrid[0:H,0:W].astype(np.float32)
_fc={}
def flows(i,j):
    if (i,j) in _fc: return _fc[(i,j)]
    g0=cv2.cvtColor(cv2.resize(fr[i],(W//2,H//2),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2GRAY)
    g1=cv2.cvtColor(cv2.resize(fr[j],(W//2,H//2),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2GRAY)
    f01=cv2.resize(dis.calc(g0,g1,None),(W,H))*2; f10=cv2.resize(dis.calc(g1,g0,None),(W,H))*2
    _fc.clear(); _fc[(i,j)]=(f01,f10); return f01,f10
def warp(img,F): return cv2.remap(img,gx+F[...,0],gy+F[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def interp(i,j,a):
    if i==j or a<0.03: return fr[i]
    if a>0.97: return fr[j]
    f01,f10=flows(i,j)
    ft0=-(1-a)*a*f01+a*a*f10; ft1=(1-a)*(1-a)*f01-a*(1-a)*f10
    w0=warp(fr[i],ft0).astype(np.float32); w1=warp(fr[j],ft1).astype(np.float32)
    d=np.abs(w0-w1).mean(2,keepdims=True)
    occ=np.clip((d-12)/30,0,1)                       # 0 = agree, 1 = strong disagreement
    near=w0 if a<0.5 else w1
    out=(w0*(1-a)+w1*a)*(1-occ)+near*occ
    return np.clip(out+0.5,0,255).astype(np.uint8)
for k in range(nout):
    t=k/fps; s=float(np.interp(t,ot,vt))*fps; i=int(np.floor(s)); a=s-i
    i=min(i,len(fr)-1); j=min(i+1,len(fr)-1)
    p.stdin.write(np.ascontiguousarray(interp(i,j,a)).tobytes())
p.stdin.close(); p.wait()
seg=np.diff(vt)/np.maximum(np.diff(ot),1e-6)
print('speed factors (video/audio) min %.2f max %.2f'%(seg.min(),seg.max()))
for k in np.argsort(np.abs(np.log(seg+1e-6)))[::-1][:6]: print(f'  orig {ot[k]:.2f}-{ot[k+1]:.2f}s speed x{seg[k]:.2f}')
