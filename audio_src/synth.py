# Original sound effects and music for Monsoon Mile, synthesised with NumPy. No samples, no third-party audio.
import numpy as np, subprocess, sys, os, wave
from concurrent.futures import ProcessPoolExecutor
SR=32000; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/assets/audio')
R=np.random.default_rng(5)
def T(d): return np.arange(int(d*SR))/SR
def noise(d,seed=0): return np.random.default_rng(seed).uniform(-1,1,int(d*SR))
def band(x,lo,hi,order=2):
    f=np.fft.rfftfreq(len(x),1/SR); g=1/np.sqrt(1+(lo/np.maximum(f,1e-3))**(2*order)) if lo else np.ones_like(f)
    if hi: g=g/np.sqrt(1+(f/hi)**(2*order))
    return np.fft.irfft(np.fft.rfft(x)*g,len(x))
def norm(x,p=.9): return x/max(1e-9,np.abs(x).max())*p
def env(t,a,d): return np.minimum(t/max(a,1e-4),1)*np.exp(-np.maximum(t-a,0)/d)
def loopify(x,f=.4): # crossfade the tail into the head so the loop has no seam
    n=int(f*SR); w=np.linspace(0,1,n); w=w if x.ndim==1 else w[:,None]; y=x[:-n].copy(); y[:n]=y[:n]*np.sqrt(w)+x[-n:]*np.sqrt(1-w); return y
def save(name,x,q=4,loop=False):
    x=np.asarray(x); x=x if x.ndim==2 else x[:,None]; pcm=(np.clip(x,-1,1)*32767).astype('<i2'); p=f'/tmp/mm_{name}.wav'
    with wave.open(p,'wb') as w: w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    subprocess.run(['ffmpeg','-v','error','-y','-i',p,'-c:a','libvorbis','-q:a',str(q),f'{OUT}/{name}.ogg'],check=True); os.remove(p)
    return f"{name:12s} {len(x)/SR:6.2f}s peak {np.abs(x).max():.2f} rms {np.sqrt((x**2).mean()):.3f} seam {np.abs(x[0]-x[-1]).max():.3f} {os.path.getsize(f'{OUT}/{name}.ogg')//1024}KB"
def sfx():
    r=[]; S=lambda n,x,**k: r.append(save(n,x,**k))
    t=T(.16); S('step',norm(band(noise(.16,1),90,900)*env(t,.003,.022)+.5*np.sin(2*np.pi*85*t)*env(t,.002,.03),.6))
    t=T(.28); S('step_wet',norm(band(noise(.28,2),400,5200)*env(t,.012,.05)+.4*band(noise(.28,3),80,500)*env(t,.003,.03),.55))
    t=T(.3); S('land',norm(np.sin(2*np.pi*(95-90*t)*t)*env(t,.002,.07)+.5*band(noise(.3,4),100,1200)*env(t,.003,.05),.8))
    t=T(.24); f=np.sin(np.pi*t/.24)**2; S('whoosh',norm(band(noise(.24,5),500,2600)*f,.5))
    t=T(.3); S('punch',norm(np.tanh(2.5*(np.sin(2*np.pi*(150*np.exp(-t*22)+55)*t)*env(t,.001,.06)+.8*band(noise(.3,6),300,3600)*env(t,.001,.018))),.85))
    t=T(.55); g=np.sign(np.sin(2*np.pi*(110+40*np.sin(2*np.pi*23*t))*t)); S('zap',norm(band((g*.6+noise(.55,7))*(np.random.default_rng(8).random(len(t)//80+1).repeat(80)[:len(t)]>.35),900,9000)*env(t,.002,.14),.7))
    t=T(.42); S('door',norm(band(noise(.42,9),70,1400)*(env(t,.002,.03)+.7*env(np.maximum(t-.13,0),.002,.05)*(t>.13))+.8*np.sin(2*np.pi*72*t)*env(np.maximum(t-.13,0),.002,.08)*(t>.13),.8))
    def horn(fs,d,b): t=T(d); x=sum(sum(np.sin(2*np.pi*f*k*t+k)/k**.8 for k in range(1,9)) for f in fs); return norm(band(np.tanh(x*.5),b,4200)*np.minimum(1,np.minimum(t/.015,(d-t)/.05)),.6)
    S('horn',horn([415,522],.5,200)); S('horn_big',horn([185,233,277],.95,90)); t=T(.45); S('horn_rick',norm(band(np.sign(np.sin(2*np.pi*330*t+2.2*np.sin(2*np.pi*31*t))),250,3000)*np.minimum(1,np.minimum(t/.01,(.45-t)/.06)),.5))
    t=T(.5); S('thud',norm(np.sin(2*np.pi*(80*np.exp(-t*9)+38)*t)*env(t,.002,.12)+.5*band(noise(.5,10),80,900)*env(t,.002,.05),.9))
    t=T(1.3); m=sum(np.sin(2*np.pi*f*t+i)*np.exp(-t*(5+i)) for i,f in enumerate([213,377,561,843,1190,1723,2310])); gl=band(noise(1.3,12),2500,12000)*(env(t,.001,.05)+.35*env(np.maximum(t-.09,0),.001,.28)*(t>.09)); S('crash',norm(np.tanh(1.8*(band(noise(1.3,11),50,2600)*env(t,.001,.13)*2+.22*m+.5*gl)),.95))
    t=T(.4); S('bump',norm(band(noise(.4,13),70,900)*env(t,.001,.05)+.3*np.sin(2*np.pi*240*t)*env(t,.001,.05),.7))
    for n,f0,sd in (('mumble_m',118,1),('mumble_f',205,2)): # wordless murmur for street chatter
        q=np.random.default_rng(sd); x=[]
        for _ in range(7):
            d=q.uniform(.09,.19); t=T(d); f=f0*q.uniform(.88,1.18)*(1-.12*t/d); s=sum(np.sin(2*np.pi*f*k*t)/k for k in range(1,14)); F=q.choice([[520,1050],[320,2100],[680,1250],[400,850]]); s=band(s,F[0]*.7,F[0]*1.3)+.5*band(s,F[1]*.85,F[1]*1.15); x+=[s*np.sin(np.pi*t/d)**.6,np.zeros(int(q.uniform(.01,.07)*SR))]
        S(n,norm(np.concatenate(x),.45))
    bell=lambda f,d,a=.5: (lambda t: sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(3+2.2*k))*w for k,w in ((1,1),(2.01,.5),(3.02,.25),(4.6,.12)))*a)(T(d))
    def seq(notes,d): # [(time,freq,len)]
        x=np.zeros(int(d*SR)); 
        for a,f,l in notes: b=bell(f,l); i=int(a*SR); n=min(len(b),len(x)-i); x[i:i+n]+=b[:n]
        return x
    S('ui_tap',norm(bell(1180,.12),.35)); S('ui_beep',norm(bell(660,.35),.5)); S('ui_go',norm(bell(1320,.7),.6)); S('ui_cash',norm(seq([(0,1318,.4),(.07,1760,.5),(.14,2217,.6)],.8),.5)); S('ui_lantern',norm(seq([(0,587,1),(.09,880,1),(.18,1174,1.2),(.30,1480,1.2)],1.6),.6))
    S('ui_start',norm(seq([(0,293,1.2),(.16,440,1.2),(.32,587,1.6)],2.0),.7)); S('ui_pass',norm(seq([(0,440,1),(.14,587,1),(.28,740,1),(.42,880,2),(.42,1174,2),(.42,587,2)],2.6),.8)); S('ui_fail',norm(seq([(0,330,1.2),(.22,277,1.2),(.44,220,2.2),(.44,110,2.2)],2.6),.8))
    S('ui_clear',norm(seq([(0,587,.8),(.12,784,1.2)],1.4),.5)); t=T(.9); S('ui_heat',norm(band(np.tanh(3*np.sin(2*np.pi*(520+170*np.sign(np.sin(2*np.pi*4.5*t)))*t)),300,2400)*np.minimum(1,(.9-t)/.2),.45))
    t=T(.12); S('ui_radio_click',norm(band(noise(.12,20),800,3800)*env(t,.002,.03),.35)); t=T(.3); S('ui_shutter',norm(band(noise(.3,21),1200,9000)*(env(t,.001,.012)+env(np.maximum(t-.1,0),.001,.02)*(t>.1)),.6))
    t=T(1.2); S('ui_splash',norm(band(noise(1.2,22),200,4200)*env(t,.02,.25)+.5*band(noise(1.2,23),60,400)*env(t,.01,.15),.8)); t=T(6.5); S('ui_gate',norm(band(noise(6.5,24),40,420)*(.6+.4*np.sin(2*np.pi*1.6*t))+.16*np.sign(np.sin(2*np.pi*46*t))*(np.sin(2*np.pi*3.2*t)>0)+.25*np.sin(2*np.pi*(187+6*np.sin(2*np.pi*.7*t))*t),.8)*np.minimum(1,np.minimum(t/.3,(6.5-t)/.8)))
    for i in (1,2): t=T(5); S(f'thunder{i}',norm(band(np.cumsum(noise(5,30+i))*.05,28,190+60*i)*env(t,.05+.05*i,1.1)*(1+.7*np.sin(2*np.pi*(2.1+i)*t+i))+(2-i)*.5*band(noise(5,33),400,5000)*env(t,.002,.12),.95))
    # loops
    def eng(f,d,rough,hi): # firing pulses with body resonance; f*d must be whole for a seamless loop
        t=T(d); ph=(f*t)%1; x=sum(np.sin(2*np.pi*f*k*t+.7*k*k)/k**.75*(1+.25*np.sin(2*np.pi*f/2*t*(1 if k%2 else 0))) for k in range(1,22)); n=band(noise(d,40),200,hi)*(np.exp(-ph*5)); n=n*rough; y=np.tanh(.55*(x+n)); fr=np.fft.rfft(y); fq=np.fft.rfftfreq(len(y),1/SR); fr*=(1/np.sqrt(1+(fq/hi)**4))*(1+1.4*np.exp(-((fq-140)/70)**2)+.7*np.exp(-((fq-420)/160)**2)); return norm(np.fft.irfft(fr,len(y)),.7)
    S('engine',eng(40,2,.9,1700)); S('engine_big',eng(24,2,1.3,1100)); S('engine_rick',eng(28,2,1.5,2600))
    n=lambda d,s: noise(d,s)
    x=loopify(np.stack([band(n(8.4,50+c),500,9000)*.5+band(n(8.4,60+c),120,900)*.35 for c in (0,1)],1)); S('rain',norm(x,.6))
    d=12.4; t=T(d); sw=(.45+.55*np.sin(2*np.pi*t/6)**2); x=np.stack([band(n(d,70+c),60,1500)*np.roll(sw,int(c*SR*.7)) for c in (0,1)],1); S('sea',norm(loopify(x),.6))
    x=np.stack([band(n(10.4,80+c),45,420) for c in (0,1)],1); q=np.random.default_rng(81)
    for _ in range(9): a=int(q.uniform(0,8.5)*SR); h=horn([q.uniform(300,480)],.35,200)*.05; x[a:a+len(h)]+=h[:,None]*np.array([q.random(),q.random()])
    S('city',norm(loopify(x),.5)); t=T(6); x=np.sin(2*np.pi*4300*t)*(np.sin(2*np.pi*28*t)>.1)*(np.sin(2*np.pi*.5*t)>0)*.5+np.sin(2*np.pi*3700*t)*(np.sin(2*np.pi*22*t)>.2)*(np.sin(2*np.pi*(1/3)*t+1)>.2)*.4; S('crickets',norm(band(x,2500,6000),.25))
    t=T(4); f=760+330*np.sin(2*np.pi*.5*t-np.pi/2); ph=2*np.pi*np.cumsum(f)/SR; ph+=t*(2*np.pi*round(ph[-1]/2/np.pi)-ph[-1])/4; S('siren',norm(band(np.tanh(2.2*np.sin(ph)),400,3200),.55))
    x=loopify(band(n(2.4,90),700,3200)*(1+.4*np.sin(2*np.pi*31*T(2.4)))+.3*np.sin(2*np.pi*(930+25*np.sin(2*np.pi*7*T(2.4)))*T(2.4)),.3); S('skid',norm(x,.5)); x=loopify(band(n(3.4,91),80,900),.4); S('wind',norm(x,.5)); return r
# ------------------------------------------------------------------ music
def mtof(m): return 440*2**((m-69)/12)
class Song:
    def __init__(s,bpm,bars,seed=1): s.b=60/bpm; s.n=int(bars*4*s.b*SR); s.L=np.zeros((s.n+SR*4,2)); s.W=np.zeros((s.n+SR*4,2)); s.q=np.random.default_rng(seed)
    def put(s,beat,x,vol=1.,pan=0.,wet=.2):
        i=int(beat*s.b*SR); i=max(0,i); g=np.array([np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)])*vol; n=min(len(x),len(s.L)-i); s.L[i:i+n]+=x[:n,None]*g; s.W[i:i+n]+=x[:n,None]*g*wet
    def mix(s,rev=1.6,duck=None,drive=1.1):
        k=int(rev*SR); t=np.arange(k)/SR; N=len(s.W)+k; out=np.zeros((N,2))
        for c in (0,1): ir=np.random.default_rng(7+c).standard_normal(k)*np.exp(-t*5.2/rev); ir=band(ir,180,5200); ir/=np.sqrt((ir**2).sum()); out[:,c]=np.fft.irfft(np.fft.rfft(s.W[:,c],N)*np.fft.rfft(ir,N),N)
        x=s.L+out[:len(s.L)]
        if duck is not None: x*=duck[:len(x),None]
        y=x[:s.n].copy(); tail=x[s.n:]; y[:len(tail)]+=tail # the reverb tail wraps round, so the loop is seamless
        for c in (0,1): y[:,c]=band(y[:,c],32,14000)
        return norm(np.tanh(y/np.percentile(np.abs(y),99.7)*drive),.88)
def pluck(m,d=1.6,br=1.,det=.12): # hammered string
    f=mtof(m); t=T(d); x=sum((np.sin(2*np.pi*f*k*(1+.0004*k*k)*t)+np.sin(2*np.pi*f*k*(1+.0004*k*k)*2**(det/12/8)*t+1))*np.exp(-t*(1.6+.9*k/br))/k**1.15*np.sin(np.pi*k*.21) for k in range(1,min(14,int(SR/2.2/f)+1))); return x*np.minimum(t/.002,1)*np.minimum(1,(d-t)/.05)*.5
def ep(m,d=1.8): f=mtof(m); t=T(d); return np.sin(2*np.pi*f*t+1.3*np.exp(-t*3.2)*np.sin(2*np.pi*f*t)+.35*np.exp(-t*14)*np.sin(2*np.pi*f*14*t))*np.minimum(t/.004,1)*np.exp(-t*1.5)*np.minimum(1,(d-t)/.08)*.6
def pad(m,d,br=6): f=mtof(m); t=T(d); x=sum(sum(np.sin(2*np.pi*f*k*(1+dt)*t+k*dt*900)/k**1.5 for k in range(1,br)) for dt in (-.0035,.0,.004)); a=min(.7,d*.3); return x*np.minimum(1,np.minimum(t/a,(d-t)/a))*.16
def bass(m,d=.5,dr=1.6): f=mtof(m); t=T(d); return np.tanh(dr*(np.sin(2*np.pi*f*t)+.45*np.sin(4*np.pi*f*t)*np.exp(-t*6)+.2*np.sin(6*np.pi*f*t)*np.exp(-t*9)))*np.minimum(t/.006,1)*np.minimum(1,(d-t)/.04)*np.exp(-t*.9)*.6
def flute(notes,b): # [(beats,midi or None)] joined into one breathy, gliding line
    f=[]; a=[]
    for d,m in notes:
        n=int(d*b*SR); t=np.arange(n)/SR
        if m is None: f.append(np.full(n,f[-1][-1] if f else 440.)); a.append(np.zeros(n)); continue
        g=mtof(m); s=f[-1][-1] if f else g; f.append(g+(s-g)*np.exp(-t*26)); a.append(np.minimum(1,t/.05)*np.minimum(1,(n/SR-t)/.07)*(.82+.18*np.sin(np.pi*t/(n/SR))))
    f=np.concatenate(f); a=np.concatenate(a); t=np.arange(len(f))/SR; f=f*(1+.0055*np.sin(2*np.pi*5.1*t)*np.minimum(1,a)); p=2*np.pi*np.cumsum(f)/SR; a=np.convolve(a,np.ones(300)/300,'same'); return (np.sin(p)+.28*np.sin(2*p)+.10*np.sin(3*p)+.10*band(noise(len(f)/SR+.01,3)[:len(f)],900,5000))*a*.55
def saw(m,d,cut=2600,a=.005): f=mtof(m); t=T(d); K=min(24,int(cut*2.2/f)+1); return sum(sum(np.sin(2*np.pi*f*k*(1+dt)*t+dt*999)/k/(1+(f*k/cut)**2) for k in range(1,K+1)) for dt in (-.004,.004))*np.minimum(1,np.minimum(t/a,(d-t)/.03))*.3
def kick(p=48,d=.32): t=T(d); return np.sin(2*np.pi*(p*t+95*(1-np.exp(-t*32))/32))*np.exp(-t*11)*np.minimum(1,(d-t)/.02)
def snare(): t=T(.24); return (.55*np.sin(2*np.pi*185*t)*np.exp(-t*26)+.7*band(noise(.24,5),900,8000)*np.exp(-t*19))*np.minimum(1,(.24-t)/.02)
def clap(): t=T(.26); return band(noise(.26,6),900,5200)*(sum(np.exp(-np.maximum(t-o,0)*(60 if o<.02 else 16))*(t>=o) for o in (0,.011,.024)))*.45*np.minimum(1,(.26-t)/.03)
def hat(o=False): d=.22 if o else .055; t=T(d); return band(noise(d,8),6500,None)*np.exp(-t*(14 if o else 75))*.5*np.minimum(1,(d-t)/.01)
def shaker(): t=T(.09); return band(noise(.09,9),4200,11000)*np.sin(np.pi*t/.09)**2*.35
def tabla(k): # na, tin on the small drum; ge, ke on the large one
    if k=='na': t=T(.35); return sum(np.sin(2*np.pi*f*t)*np.exp(-t*q)*w for f,q,w in ((392,15,.5),(784,11,.6),(1176,18,.4),(1568,26,.2)))*.55+band(noise(.35,2),1500,6000)*np.exp(-t*130)*.25
    if k=='tin': t=T(.6); return sum(np.sin(2*np.pi*f*t)*np.exp(-t*q)*w for f,q,w in ((392,6,.7),(588,8,.35),(784,9,.3)))*.5
    if k=='ge': t=T(.55); return np.sin(2*np.pi*(82*t+4.2*(1-np.exp(-t*7))))*np.exp(-t*6)*.95
    t=T(.12); return band(noise(.12,4),250,1800)*np.exp(-t*45)*.5
def dhol(hi): t=T(.3); f=180 if hi else 74; return np.tanh(1.6*(np.sin(2*np.pi*(f*t+(3 if hi else 5)*(1-np.exp(-t*20))/2))*np.exp(-t*(17 if hi else 9))+(.35 if hi else .12)*band(noise(.3,11),1200,6000)*np.exp(-t*50)))*.8
def theme(): # "First Rain", 76 bpm, D dorian
    s=Song(76,24,1); ch=[[50,57,60,65,69],[48,55,60,64,67],[46,53,58,62,69],[45,52,57,62,64]]
    for bar in range(24):
        c=ch[(bar//2)%4]; b=bar*4
        if bar%2==0:
            for i,m in enumerate(c[1:]): s.put(b,pad(m,8.3*s.b),.8,(-.6,.5,-.2,.6)[i],.7)
            s.put(b,bass(c[0]-12,3.6*s.b,1.1),.55); s.put(b+5.5,bass(c[0]-12,1.4*s.b,1.1),.4)
        for i,k in enumerate([0,2,3,4,3,2,4,1]): s.put(b+i*.5+s.q.uniform(-.012,.012),ep(c[k]+12,1.5),.22+.07*(i%4==0),.45*np.sin(i*1.7),.5)
        if bar>=4:
            for p,k,v in ((0,'ge',.5),(.75,'tin',.28),(1.5,'na',.4),(2,'ge',.3),(2.5,'na',.34),(3,'tin',.28),(3.5,'ke',.2),(3.75,'na',.22)): s.put(b+p,tabla(k),v*.75,.18 if k in('na','tin') else -.12,.25)
        if bar>=12:
            for i in range(8): s.put(b+i*.5+.25,shaker(),.20,.3,.2)
    m1=[(1,None),(1,69),(.5,72),(1.5,74),(2,72),(.5,69),(.5,67),(1,69),(4,65),(1,None),(1,67),(1,69),(1,72),(2,69),(.5,67),(.5,65),(1,64),(4,62)]
    m2=[(1,None),(.5,74),(.5,76),(2,77),(1,76),(1,74),(1.5,72),(.5,74),(4,69),(1,None),(.5,69),(.5,72),(1.5,74),(.5,72),(1,69),(1,67),(.5,65),(.5,67),(2,64),(2,62),(1,None)]
    s.put(32,flute(m1,s.b),.55,-.08,.75); s.put(64,flute(m2,s.b),.6,.08,.75); return s.mix(2.6,drive=1.0)
def lantern(): # "Lantern Street", 84 bpm, swung
    s=Song(84,24,2); ch=[[43,58,62,65,69],[48,58,63,67,70],[41,57,60,64,67],[46,57,62,65,69]]
    for bar in range(24):
        c=ch[bar%4]; b=bar*4; fill=bar%8==7
        for p in (0,1.62,2.5): 
            for i,m in enumerate(c[1:]): s.put(b+p+i*.012,ep(m,1.3),.24*(1 if p==0 else .7),-.3+.2*i,.35)
        for p,o,l in ((0,0,1.2),(1.5,0,.4),(2.0,7,.7),(3.1,12,.3),(3.55,10,.3)): s.put(b+p,bass(c[0]+o-(12 if c[0]+o>50 else 0),l*s.b,1.3),.62,0,.02)
        for p in (0,2.56)+((1.6,) if bar%2 else ()): s.put(b+p,kick(46),.8,0,.03)
        for p in (1,3): s.put(b+p,snare(),.42,.05,.22)
        for i in range(8): s.put(b+i*.5+(.09 if i%2 else 0),hat(i==7 and bar%4==3),.26 if i%2==0 else .17,.25,.05)
        if fill: 
            for i,k in enumerate(['na','ke','tin','na','ge','na']): s.put(b+2.5+i*.25,tabla(k),.35,-.2,.3)
    mel=[(0,74),(.5,77),(1,74),(1.6,72),(2.5,70),(4.5,67),(5,70),(5.6,72),(7,74),(8,72),(8.6,69),(9.5,72),(10.5,67),(12.5,69),(13,70),(13.6,69),(14.5,65),(15,62)]
    for k in (4,12,16): 
        for p,m in mel: s.put(k*4+p,pluck(m,1.4,1.2),.42,.22,.55); 
    s.put(80,flute([(1,None),(1,74),(2,77),(1,79),(1,77),(2,74),(1,72),(1,74),(2,70),(2,69),(2,67)],s.b),.4,-.2,.7); return s.mix(1.8)
def arc(): # "Arc After Midnight", 104 bpm, A minor
    s=Song(104,28,3); ch=[[45,57,60,64],[41,57,60,65],[48,55,60,64],[43,55,59,62]]; du=np.ones(len(s.L)); kt=int(s.b*SR)
    for i in range(28*4):
        a=i*kt
        if i>=16 and a<len(du): n=min(kt,len(du)-a); du[a:a+n]=.55+.45*np.minimum(1,np.arange(n)/kt*2.2)
    for bar in range(28):
        c=ch[(bar//2)%4]; b=bar*4
        if bar%2==0:
            for i,m in enumerate(c[1:]): s.put(b,saw(m,8*s.b,900,.6),.34,(-.6,0,.6)[i],.5); s.put(b,pad(m+12,8*s.b),.5,(.5,-.3,-.5)[i],.6)
        for i in range(8): s.put(b+i*.5,bass(c[0]-(12 if i%4!=3 else 0),.42*s.b,2.2),.5,0,.02)
        for i in range(16):
            if bar>=4: m=(c[1:]+[c[1]+12])[[0,1,2,3,2,1,3,0][i%8]]+12; s.put(b+i*.25,saw(m,.2*s.b,2200+1500*np.sin(bar*.45)),.20,.6*np.sin(i*.9),.4)
        if bar>=4:
            for p in range(4): s.put(b+p,kick(50),.95,0,.02); s.put(b+p+.5,hat(True),.22,.1,.05)
            for p in (1,3): s.put(b+p,clap(),.55,0,.3)
            for i in range(16): s.put(b+i*.25,hat(),.13,-.3,.03)
    L=[(0,76,1.5),(1.5,74,.5),(2,72,1),(3,69,1),(4,72,2.5),(7,74,1),(8,76,1.5),(9.5,79,.5),(10,76,1),(11,74,1),(12,71,3)]
    for k in (12,20):
        for p,m,l in L: s.put(k*4+p,saw(m,l*s.b,3200,.02),.36,-.05,.6); s.put(k*4+p+.75,saw(m,l*s.b*.8,1600,.02),.12,.5,.6)
    return s.mix(2.0,du)
def dholt(): # "Dhol Traffic", 122 bpm
    s=Song(122,32,4); root=[50,50,55,57]; sc=[62,64,66,67,69,71,72,74]
    pat=[(0,0),(.75,1),(1.5,1),(2,0),(2.5,1),(2.75,1),(3.25,1),(3.5,0)]
    for bar in range(32):
        b=bar*4; r=root[(bar//2)%4]
        for p,h in pat: s.put(b+p,dhol(h),.62 if not h else .42,.2 if h else -.15,.12)
        if bar>=4:
            for p in range(4): s.put(b+p,kick(50),.7,0,.02)
            for p in (1,3): s.put(b+p,clap(),.42,0,.2)
            for i in range(8): s.put(b+i*.5+.25,shaker(),.3,-.35,.05)
        for i,o in enumerate((0,0,12,0,7,0,12,10)): s.put(b+i*.5,bass(r-12+o-(12 if r+o>62 else 0),.4*s.b,2.0),.46,0,.02)
        if bar%2==0:
            for m in (r+12,r+16 if r!=57 else r+15,r+19): s.put(b,pad(m,8*s.b),.35,0,.4)
    A=[(0,69),(.5,71),(.75,72),(1,74),(1.5,72),(2,71),(2.5,69),(3,67),(3.5,69),(4,66),(4.5,67),(5,69),(6,64),(6.5,66),(7,62)]; B=[(0,74),(.25,74),(.5,76),(1,78),(1.5,76),(2,74),(2.5,72),(3,71),(3.5,72),(4,74),(4.5,71),(5,69),(5.5,67),(6,66),(6.5,64),(7,62)]
    for k in range(8,32,2):
        if k in (16,17): continue
        for p,m in (A if (k//4)%2==0 else B): s.put(k*4+p,pluck(m,.9,1.6),.5,.15,.35); s.put(k*4+p,pluck(m+12,.7,1.2),.16,-.3,.4)
    return s.mix(1.3,drive=1.25)
def chase(): # "Tide Gate", 136 bpm, E phrygian
    s=Song(136,24,5); rt=[40,40,41,38]
    for bar in range(24):
        b=bar*4; r=rt[(bar//2)%4]
        for i in range(16): s.put(b+i*.25,saw(r+(12 if i%8 in(3,6) else 0)+([0,0,0,1][i%4] if bar%4==3 else 0),.21*s.b,900+700*(i%4==0)),.42,-.25 if i%2 else .25,.10)
        for p in (0,.75,1.5,2.5,3.25): s.put(b+p,dhol(False),.6,-.1,.15)
        for p in (1,3): s.put(b+p,snare(),.55,0,.25)
        for p in (0,2): s.put(b+p,kick(46),.95,0,.03)
        for i in range(8): s.put(b+i*.5+.25,hat(),.22,.3,.04)
        if bar%2==0:
            for m in (r+24,r+31,r+36): s.put(b,saw(m,8*s.b,1300,.4),.16,.4 if m%2 else -.4,.6)
        if bar>=8 and bar%4 in(0,1): 
            for i,m in enumerate((64,65,64,62,64,67,65,64) if bar%8<4 else (71,72,71,67,69,67,65,64)): s.put(b+i*.5,pluck(m,.6,1.8),.5,.1,.35)
    return s.mix(1.2,drive=1.35)
MUS={'m_theme':theme,'m_lantern':lantern,'m_arc':arc,'m_dhol':dholt,'m_chase':chase}
def one(n): return sfx() if n=='sfx' else [save(n,MUS[n](),q=3)]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one,(sys.argv[1:] or ['sfx']+list(MUS))): print('\n'.join(r))
