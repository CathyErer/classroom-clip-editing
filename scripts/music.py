"""轻快配乐（尼龙弦拨奏 + 铃音，C 大调 100bpm）和转场提示音。
用法: python3 music.py [时长秒=51]   输出 music.wav、chime.wav 到当前目录。
用户另外给了曲子就用用户的。"""
import sys
import numpy as np, wave
sr=48000; bpm=100; beat=60/bpm; total=float(sys.argv[1]) if len(sys.argv)>1 else 51.0
N=int(total*sr); L=np.zeros(N); R=np.zeros(N)
rng=np.random.default_rng(7)
def f(m): return 440*2**((m-69)/12)
def pluck(m,dur,vel=1.0):
    # Karplus-Strong nylon-ish pluck
    n=int(sr*dur); p=int(sr/f(m)); buf=rng.uniform(-1,1,p)
    # soften excitation
    buf=np.convolve(buf,np.ones(6)/6,mode='same')
    out=np.zeros(n)
    for i in range(n):
        out[i]=buf[i%p]
        buf[i%p]=0.996*0.5*(buf[i%p]+buf[(i+1)%p])
    env=np.minimum(1,np.arange(n)/(0.003*sr))
    return out*env*vel
def bell(m,dur,vel=1.0):
    t=np.arange(int(sr*dur))/sr
    return vel*(np.sin(2*np.pi*f(m)*t)+0.35*np.sin(2*np.pi*f(m)*3.0*t)*np.exp(-t*9)+0.2*np.sin(2*np.pi*f(m)*2*t))*np.exp(-t*4.5)*np.minimum(1,t/0.004)
def bass(m,dur,vel=1.0):
    t=np.arange(int(sr*dur))/sr
    return vel*(np.sin(2*np.pi*f(m)*t)+0.3*np.sin(4*np.pi*f(m)*t))*np.exp(-t*2.2)*np.minimum(1,t/0.01)
def add(x,t,pan=0.0,g=1.0):
    i=int(t*sr); j=min(N,i+len(x))
    if i>=N: return
    L[i:j]+=x[:j-i]*g*(1-pan)/1.0; R[i:j]+=x[:j-i]*g*(1+pan)/1.0
# progression (2 bars each): C  Am  F  G ; variation: C  Em  F  G
chords=[[60,64,67,72],[57,60,64,69],[53,57,60,65],[55,59,62,67]]
chords2=[[60,64,67,72],[52,55,59,64],[53,57,60,65],[55,59,62,67]]
roots=[36,33,29,31]; roots2=[36,28,29,31]
arp=[0,2,1,3,2,1,3,2]   # eighth-note pattern
mel_a=[(0,76,1),(1,79,1),(2,84,1.5),(3.5,83,.5),(4,81,1),(5,79,1),(6,76,2),
       (8,77,1),(9,81,1),(10,84,1.5),(11.5,81,.5),(12,79,1),(13,74,1),(14,79,2)]
mel_b=[(0,79,1),(1,76,1),(2,79,.5),(2.5,81,.5),(3,84,1),(4,83,1),(5,79,1),(6,76,2),
       (8,81,1),(9,84,1),(10,86,1),(11,84,1),(12,83,1.5),(13.5,81,.5),(14,79,2)]
cache={}
def P(m,d,v):
    k=(m,round(d,3))
    if k not in cache: cache[k]=pluck(m,d)
    return cache[k]*v
bar=4*beat; t=0.0; sec=0
while t<total:
    ch=chords if sec%2==0 else chords2; rt=roots if sec%2==0 else roots2
    mel=mel_a if sec%2==0 else mel_b
    for c in range(4):
        for b in range(2):
            t0=t+(c*2+b)*bar
            add(bass(rt[c],beat*3.5,0.55),t0,0,0.5)
            for k in range(8):
                tt=t0+k*beat/2; sw=0.03 if k%2 else 0
                add(P(ch[c][arp[k]],0.9,0.5 if k%2 else 0.7),tt+sw,-0.25,0.5)
    if sec>=1 or True:
        for (bt,m,d) in mel:
            add(bell(m,max(1.2,d*beat*1.6),0.33),t+bt*beat+ (0 if sec else 0),0.3,0.5)
    t+=8*bar; sec+=1
x=np.stack([L,R],1)
# gentle lowpass-ish smoothing & fades
fi=int(0.6*sr); fo=int(2.5*sr)
x[:fi]*=np.linspace(0,1,fi)[:,None]; x[-fo:]*=np.linspace(1,0,fo)[:,None]
x/=np.abs(x).max()*1.1
w=wave.open('music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype(np.int16).tobytes()); w.close()
# transition chime
t=np.arange(int(0.9*sr))/sr
c=sum(np.sin(2*np.pi*fq*np.maximum(t-d,0))*np.exp(-np.maximum(t-d,0)*6)*(t>=d) for fq,d in [(1318.5,0),(1760,0.09),(2093,0.18)])
c=c/np.abs(c).max()*0.5
w=wave.open('chime.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((c*32767).astype(np.int16).tobytes()); w.close()
print('ok')
