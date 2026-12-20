# Make a dry TTS voice sound recorded by a phone in a real room.
import sys, numpy as np, soundfile as sf, scipy.signal as ss
SR=48000
def load(f):
    import subprocess; subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',f,'-ac','1','-ar',str(SR),'/tmp/_retime_tmp.wav'],check=True)
    return sf.read('/tmp/_retime_tmp.wav')[0]
def speech_spec(x,gate=-40):
    fr=2048; f,t,Z=ss.stft(x,SR,nperseg=fr); P=np.abs(Z)**2
    e=10*np.log10(P.sum(0)+1e-12); keep=e>e.max()+gate
    return f,P[:,keep].mean(1)
def smooth_oct(f,P,frac=3):
    out=np.empty_like(P)
    for i,fc in enumerate(f):
        lo,hi=fc*2**(-1/(2*frac)),fc*2**(1/(2*frac)); m=(f>=lo)&(f<=hi)
        out[i]=P[m].mean() if m.any() else P[i]
    return out
def shaped_noise(spec_f,spec_P,n,rng):
    N=np.fft.rfftfreq(n,1/SR); mag=np.sqrt(np.interp(N,spec_f,spec_P))
    X=mag*np.exp(2j*np.pi*rng.random(len(N))); y=np.fft.irfft(X,n); return y/np.sqrt(np.mean(y**2))
def room_ir(rt60,rng,bright=5500):
    n=int(rt60*1.2*SR); t=np.arange(n)/SR
    tail=rng.standard_normal(n)*np.exp(-6.91*t/rt60)
    tail=ss.sosfilt(ss.butter(2,bright,'low',fs=SR,output='sos'),tail)
    tail[:int(.012*SR)]*=np.linspace(0,1,int(.012*SR))
    ir=np.zeros(n); ir[0]=1.0
    for d,g in [(3.1,.45),(5.7,.35),(8.9,.3),(11.8,.25),(16.4,.2),(21.3,.16)]:
        ir[int(d/1000*SR)]+=g*rng.choice([-1,1])
    return ir, tail/np.sqrt(np.sum(tail**2))
def main(dry_f,ref_f,out_f,wet_db,rt60,tone_db,eq_amt):
    rng=np.random.default_rng(7)
    x=load(dry_f); ref=load(ref_f)
    f,Ps=speech_spec(x); _,Pr=speech_spec(ref)
    Ps,Pr=smooth_oct(f,Ps),smooth_oct(f,Pr)
    g=10*np.log10(Pr/Ps); band=(f>300)&(f<800); g-=g[band].mean()
    g=np.clip(g,-14,4)*eq_amt; g[f<60]=g[(f>=60)][0]
    fir=ss.firwin2(4095,f/(SR/2),10**(g/20)); y=ss.fftconvolve(x,fir)[2047:2047+len(x)]
    ir,tail=room_ir(rt60,rng)
    early=ss.fftconvolve(y,ir)[:len(y)]
    late=ss.fftconvolve(y,tail)[:len(y)]*np.sqrt(np.sum(y**2))/max(np.sqrt(np.sum(ss.fftconvolve(y,tail)[:len(y)]**2)),1e-9)
    z=early/np.sqrt(np.mean(early**2))*np.sqrt(np.mean(y**2))+late*10**(wet_db/20)
    # room tone: spectrum of the quiet gaps in reference
    fr=int(.05*SR); segs=[ref[i:i+fr] for i in range(0,len(ref)-fr,fr) if 20*np.log10(np.sqrt(np.mean(ref[i:i+fr]**2))+1e-9)<-52]
    q=np.concatenate(segs); qf,qP=ss.welch(q,SR,nperseg=4096)
    tone=shaped_noise(qf,qP,len(z)+SR,rng)[:len(z)]
    # match level to dry speech
    z*=np.sqrt(np.mean(x[np.abs(x)>1e-3]**2))/np.sqrt(np.mean(z[np.abs(z)>1e-3]**2))
    z+=tone*10**(tone_db/20)
    z*=10**(-1.5/20)/max(np.abs(z).max(),1e-9) if np.abs(z).max()>10**(-1.5/20) else 1
    sf.write(out_f,z,SR)
if __name__=='__main__':
    a=sys.argv; main(a[1],a[2],a[3],float(a[4]),float(a[5]),float(a[6]),float(a[7]))
