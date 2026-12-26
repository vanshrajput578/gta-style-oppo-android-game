"""Textures for the vehicles: tyre, fabric and leather detail, number plate glyphs and cabin screens, and the reflection panorama.
python3 car_tex.py [folder with captured cube faces]   (the panorama is our own city, photographed from the bazaar by a tool script)"""
import os,sys,math,random,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); F=H+'/../game/assets/fonts/'; O=H+'/../game/assets/tex/'; R=np.random.default_rng(5)
def blur(a,s):
    k=int(3*s)+1; w=np.exp(-.5*(np.arange(-k,k+1)/s)**2); w/=w.sum(); o=sum(q*np.roll(a,i,1) for i,q in zip(range(-k,k+1),w)); p=np.pad(o,((k,k),(0,0)),'edge'); return sum(q*p[k+i:p.shape[0]-k+i] for i,q in zip(range(-k,k+1),w))
def nrm(h,k): # height (rows down) to normal, tiling across
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k; l=np.sqrt(dx*dx+dy*dy+1); return np.stack([-dx/l*.5+.5,-dy/l*.5+.5],2)
def detail():
    W=1024; D=np.zeros((W,W,3)); D[...,:2]=.5; D[...,2]=1
    def put(y0,h,k,cav): n=nrm(h,k); D[y0:y0+h.shape[0],:,:2]=n; D[y0:y0+h.shape[0],:,2]=cav
    # tread: 4 blocks per repeat, three long grooves, curved side sipes
    S=2; im=Image.new('L',(W*S,500*S),255); d=ImageDraw.Draw(im)
    for y,w in((96,20),(196,24),(300,24),(400,20)): d.rectangle((0,(y-w/2)*S,W*S,(y+w/2)*S),fill=0)
    for i in range(-1,9):
        x=i*128
        for a,b,s in((0,86,1),(410,500,-1)): d.line([((x+20*s*(t/8)**2+ (30 if s<0 else 0))*S,(a+(b-a)*t/8)*S) for t in range(9)],fill=20,width=12*S); d.line([((x+64+20*s*(t/8)**2)*S,(a+(b-a)*t/8)*S) for t in range(9)],fill=120,width=4*S)
        for a,b,s in((108,184,1),(312,388,-1)): d.line([((x+40+34*s*t/8)*S,(a+(b-a)*t/8)*S) for t in range(9)],fill=40,width=9*S); d.line([((x+100+34*s*t/8)*S,(a+(b-a)*t/8)*S) for t in range(5)],fill=110,width=4*S)
        d.line([(x*S,212*S),((x+26)*S,248*S)],fill=60,width=7*S); d.line([((x+90)*S,284*S),((x+64)*S,252*S)],fill=60,width=7*S)
    h=np.asarray(im.resize((W,500),Image.LANCZOS),float)/255; h=blur(h,1.2); put(0,h,3.2,.12+.88*h)
    # side wall: rings, ribs, raised lettering (sizes only, no maker)
    im=Image.new('L',(W*2,230*2),110); d=ImageDraw.Draw(im); f1=ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf',74); f2=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',26)
    for y,w,v in((30,5,170),(44,3,60),(318,6,60),(330,5,175),(400,8,60),(430,10,170)): d.rectangle((0,y,W*2,y+w),fill=v)
    for i in range(128): x=i*16; d.rectangle((x,408,x+7,426),fill=190)
    t=Image.new('L',im.size,0); q=ImageDraw.Draw(t); q.text((90,105),'MONSOON GRIP',font=f1,fill=255); q.text((1130,125),'195/60 R16  89H',font=f1,fill=255); q.text((760,120),'RAIN  SAFETY',font=f2,fill=255); q.text((760,152),'TUBELESS RADIAL',font=f2,fill=255); q.text((1820,130),'ROTATION >>',font=f2,fill=255); q.text((90,215),'INFLATE TO 230 kPa   MAX LOAD 580 kg   INSIDE / OUTSIDE',font=f2,fill=200); t=t.transpose(Image.FLIP_TOP_BOTTOM); a=np.asarray(t,float)
    h=np.asarray(im,float); h=np.maximum(h,110+a*.38)/255; h=h.reshape(230,2,W,2).mean((1,3)); put(520,blur(h,.7),2.2,.55+.45*np.clip(h*1.3,0,1))
    # woven seat cloth (left half) and stitched leather grain (right half)
    y,x=np.mgrid[0:250,0:W]; h=.5+.5*np.sin(x*2*math.pi/8)*np.sin(y*2*math.pi/8); h=h*.7+.3*blur(R.random((250,W)),1.0); g=blur(R.random((250,W)),2.6); g=(g-g.min())/(np.ptp(g)); h[:,512:]=np.clip(g[:,512:]*1.6-.3,0,1); put(766,h,1.3,.7+.3*h)
    Image.fromarray(np.uint8(np.clip(D*255,0,255))).save(O+'car_detail.png')
def ui():
    im=Image.new('RGB',(1024,512),(0,0,0)); d=ImageDraw.Draw(im); f=ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf',92); G='0123456789ABCDEFGHJKLMNPQRSTUVWXYZ -'
    for i,c in enumerate(G[:36]): w=d.textlength(c,font=f); x=(i%18)*56; y=(i//18)*96; g=Image.new('L',(int(w)+8,110),0); ImageDraw.Draw(g).text((4,-4),c,font=f,fill=255); g=g.crop(g.getbbox() or (0,0,8,8)).resize((44 if c not in '1I' else 20,80)) if c not in ' -' else Image.new('L',(8,8),0); im.paste((255,255,255),(x+(56-g.width)//2,y+8),g)
    s=lambda n:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',n)
    K=d; mp=Image.new('RGB',(480,456)); d=ImageDraw.Draw(mp); d.rectangle((0,200,479,455),fill=(6,10,16)) # map screen
    for a in range(-6,14): d.line((a*60,455,a*60+130,200),fill=(24,36,50),width=5); d.line((0,215+a*42,479,190+a*42),fill=(24,36,50),width=5)
    d.line((60,455,150,300,300,285,350,210),fill=(40,150,235),width=9); d.ellipse((140,290,162,312),fill=(255,255,255)); d.rectangle((0,200,479,228),fill=(10,14,20)); d.text((12,203),'14:20',font=s(20),fill=(220,228,236)); d.text((380,203),'29\u00b0C',font=s(20),fill=(220,228,236)); d.rectangle((330,360,470,445),fill=(16,24,34)); d.text((342,368),'Harbour Rd',font=s(18),fill=(230,236,240)); d.text((342,396),'1.4 km',font=s(26),fill=(90,200,255))
    im.paste(mp.crop((0,200,480,456)),(0,200)); d=K; d.rectangle((496,200,1023,455),fill=(3,4,6))
    for cx,mx in((620,200),(900,8)):
        d.arc((cx-105,222,cx+105,432),135,405,fill=(200,205,210),width=4)
        for k in range(11):
            a=math.radians(135+27*k); r0,r1=86,102; d.line((cx+r0*math.cos(a),327+r0*math.sin(a),cx+r1*math.cos(a),327+r1*math.sin(a)),fill=(235,238,240),width=4)
        a=math.radians(165); d.line((cx,327,cx+88*math.cos(a),327+88*math.sin(a)),fill=(255,60,30),width=6); d.ellipse((cx-10,317,cx+10,337),fill=(60,62,66))
    d.text((728,290),'P',font=s(54),fill=(120,220,160)); d.text((716,360),'21 840',font=s(20),fill=(200,205,210)); im.save(O+'car_ui.png')
def env(D):
    """cube faces to a latitude/longitude panorama; alpha marks open sky, which is tinted with the live sky colour in the shader"""
    f=[np.asarray(Image.open(D+'/0_%d.png'%i).convert('RGB'),float)/255 for i in range(6)]; m=[]
    for i in range(6): a=np.asarray(Image.open(D+'/1_%d.png'%i).convert('RGB'),float)/255; m.append(((a[...,0]>.75)&(a[...,2]>.75)&(a[...,1]<a[...,0]-.18)).astype(float))
    W,Hh=1024,512; v,u=np.mgrid[0:Hh*2,0:W*2]; th=(v+.5)/(Hh*2)*math.pi; ph=(u+.5)/(W*2)*2*math.pi-math.pi; x=np.sin(th)*np.sin(ph); y=np.cos(th); z=np.sin(th)*np.cos(ph)
    FR=[((1,0,0),(0,1,0)),((-1,0,0),(0,1,0)),((0,1,0),(0,0,-1)),((0,-1,0),(0,0,-1)),((0,0,1),(0,1,0)),((0,0,-1),(0,1,0))]; out=np.zeros((Hh*2,W*2,4)); n=f[0].shape[0]; P=np.stack([x,y,z],-1)
    ax=np.argmax(np.abs(P),-1)
    for i,(d,up) in enumerate(FR):
        d,up=np.array(d,float),np.array(up,float); r=np.cross(d,up); k=(ax==np.argmax(np.abs(d)))&((P@d)>0); q=P[k]; w=q@d; a=np.clip(((q@r)/w*.5+.5)*n,0,n-1).astype(int); b=np.clip((.5-(q@up)/w*.5)*n,0,n-1).astype(int); out[k,:3]=f[i][b,a]; out[k,3]=m[i][b,a]
    out=out.reshape(Hh,2,W,2,4).mean((1,3)); th=th[::2,0]; g=np.clip((np.cos(th)*-1-.02)/.10,0,1)[:,None,None]; lum=out[...,:3].mean(2,keepdims=True); out[...,:3]=out[...,:3]*(1-g)+g*(np.array([.20,.20,.205])*(.75+.5*lum)) # plain road below the horizon
    s=out[...,3:]; sky=np.clip(lum*1.0,0,1); out[...,:3]=np.where(s>.5,sky,out[...,:3]); Image.fromarray(np.uint8(np.clip(out*255,0,255)),'RGBA').save(O+'car_env.png')
detail(); ui()
if len(sys.argv)>1: env(sys.argv[1])
