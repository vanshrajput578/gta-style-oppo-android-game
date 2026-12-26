# Draws the in-game map from the same city data the 3D world uses. x -1100..1100, z -1000..760, 1 px = 1 m (2x supersampled)
import json,os,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from shapely.geometry import LineString
H=os.path.dirname(os.path.abspath(__file__)); c=json.load(open(H+'/../game/world/city.json')); S=3; W,D=2200,1760
P=lambda x,z:((x+1100)*S,(z+1000)*S)
h=np.fromfile(H+'/../game/world/height.dat',dtype='<f4').reshape(221,276)
im=Image.fromarray(h).resize((W*S,D*S),Image.BICUBIC); a=np.asarray(im)
land=a>-1.15; base=np.zeros((D*S,W*S,3),np.float32); sea=np.array([16,38,50]); deep=np.array([11,26,37]); k=np.clip((-1.15-a)/7,0,1)[...,None]; base[:]=sea*(1-k)+deep*k
gy,gx=np.gradient(a); sh=np.clip(1+(-gx*1.4-gy*1.0)*2.2,.72,1.28)[...,None]; hill=np.clip((a-2)/40,0,1)[...,None]; L=(np.array([44,54,56])*(1-hill)+np.array([46,70,58])*hill)*sh; base=np.where(land[...,None],L,base)
img=Image.fromarray(base.clip(0,255).astype('uint8')); d=ImageDraw.Draw(img)
def poly(p,f): 
    if len(p)>2: d.polygon([P(q[0],q[1]) for q in p],fill=f)
col={'park':(52,92,66),'market':(66,60,54)}
for b in c['blocks']:
    p=b.get('p') or b.get('poly') or b.get('pts')
    if p: poly(p,col.get(b['d'],(56,66,69)))
q=c['poi']['lake']; d.ellipse([*P(q['x']-q['rx'],q['z']-q['rz']),*P(q['x']+q['rx'],q['z']+q['rz'])],fill=(24,58,74))
for s in c['solids']:
    if s['h']>2.5: poly(s['p'],(86,96,98))
for w,f in ((3.2,(22,30,33)),(0,None)):
    for e in c['edges']:
        g=LineString([(x[0],x[1]) for x in e['pts']]).buffer(e['hw']+w); fc=f or ((236,190,112) if e['cls'] in('avenue','arc') else (196,198,190) if e['cls']!='ghat' else (170,178,160)); d.polygon([P(*x) for x in g.exterior.coords],fill=fc)
        for hole in g.interiors: pass
img=img.resize((W,D),Image.LANCZOS); os.makedirs(H+'/../game/assets/ui',exist_ok=True); img.save(H+'/../game/assets/ui/map.png'); img.crop((400,500,2000,1500)).resize((1120,700)).save('/tmp/claude-0/s/131544729742/scratchpad/map.jpg'); print(img.size)
