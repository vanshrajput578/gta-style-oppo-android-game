"""Shop signs and billboards for Varsha Bay. All names and slogans are invented."""
import os,random,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter,features
H=os.path.dirname(os.path.abspath(__file__)); F=H+'/../game/assets/fonts/'; R=random.Random(4); print('raqm',features.check('raqm'))
def f(n,s,w=600):
    t=ImageFont.truetype(F+n,s)
    if n=='Teko.ttf': t.set_variation_by_axes([w])
    return t
im=Image.new('RGB',(2048,2048),(20,20,22))
S=[('RANE MOTORS','रेन मोटर्स',(214,92,30),(255,244,225)),('BAY GENERAL HOSPITAL','अस्पताल',(236,240,240),(190,30,28)),('VARSHA BAY POLICE','पुलिस',(24,42,88),(240,226,170)),('THE BAY LEDGER','since the first flood',(28,28,30),(240,236,220)),('SALT & STEAM CAFE','चाय · नाश्ता',(22,82,78),(250,220,150)),('SAGAR NIWAS','सागर निवास',(120,40,40),(250,226,180)),('MALHAR MARINE','PORTS · LAND · POWER',(12,20,34),(208,170,84)),('CENTRAL BUS TERMINAL','बस अड्डा',(232,150,24),(28,24,20)),('LEHAR FUEL','पेट्रोल',(16,108,116),(255,255,255)),('DOCK 9','',(150,34,24),(250,240,220)),('DOCK 7','',(40,60,70),(250,240,220)),('DOCK 8','',(40,60,70),(250,240,220)),('DOCK 6','',(40,60,70),(250,240,220)),('DOCK 10','',(40,60,70),(250,240,220)),('DOCK 11','',(40,60,70),(250,240,220))]
N=[('NIRMAL TEXTILES','निर्मल वस्त्र'),('BOMBIL HOUSE','ताज़ी मछली'),('GULAB SWEETS','गुलाब मिठाई'),('TARANG RADIO','रेडियो · घड़ी'),('OCEAN TAILORS','दर्ज़ी'),('KESAR JUICE','ताज़ा रस'),('NINE LANTERNS','नौ लालटेन'),('PINTO & SONS','नाव का सामान'),('MEDICO PLUS','दवाखाना'),('HASEENA BANGLES','चूड़ी घर'),('RAINCOAT KING','बरसाती'),('UMBRELLA WORKS','छाता मरम्मत'),('MANGO POST','पान · डाक'),('BOOK ISLAND','पुस्तक द्वीप'),('SHANTI HARDWARE','औज़ार'),('NEON DOSA','डोसा'),('COPPER KETTLE','चाय घर'),('ZOYA MOBILES','मोबाइल'),('TIDE & TWINE','जाल · रस्सी'),('MOTI JEWELLERS','मोती ज्वेलर्स'),('HILLTOP HERBS','जड़ी बूटी'),('BLUE DOOR HOTEL','होटल'),('SPICE LEDGER','मसाले'),('FERRYMAN GRILL','खाना'),('JHAROKHA ART','कला'),('CYCLE CLINIC','साइकिल'),('PAPER KITE','पतंग'),('IDLI EXPRESS','इडली'),('ANCHOR GYM','व्यायाम'),('RUBY SALON','सैलून'),('NIGHT PHARMACY','रात दवा'),('COCONUT CO.','नारियल'),('LOOM & LEAF','चाय · कपड़ा')]
P=[((176,38,28),(255,238,200)),((18,92,84),(255,232,170)),((236,176,36),(60,20,10)),((26,44,92),(255,214,120)),((238,230,212),(150,30,30)),((70,28,70),(255,200,120)),((30,30,32),(110,230,200)),((210,86,32),(255,248,230)),((48,92,36),(250,240,190))]
S+=[(a,b,*P[(i*5+i//3)%len(P)]) for i,(a,b) in enumerate(N)]
for i,(a,b,bg,fg) in enumerate(S[:48]):
    x,y=i%4*512,i//4*128; d=ImageDraw.Draw(im); d.rectangle([x,y,x+511,y+127],fill=bg); d.rectangle([x+6,y+6,x+505,y+121],outline=fg,width=3 if i%3 else 1)
    s=86 if b else 112; t=f('Teko.ttf',s)
    while d.textlength(a,font=t)>470: s-=3; t=f('Teko.ttf',s)
    d.text((x+256,y+(52 if b else 70)),a,font=t,fill=fg,anchor='mm')
    if b: t2=f('Hind-Bold.ttf',26); d.text((x+256,y+100),b,font=t2,fill=fg,anchor='mm')
    for _ in range(5): q=R.randrange(512); d.line([x+q,y,x+q,y+R.randrange(20,120)],fill=tuple(int(c*.86) for c in bg),width=1)
B=[('MONSOON FM 98.8','the city never dries',(22,30,66),(255,180,60)),('LEHAR SODA','पी लो बारिश',(190,40,30),(255,244,220)),('MALHAR MARINE','a new shore is coming',(14,26,40),(212,174,90)),('ROOST SCOOTERS','small wheels, long nights',(240,190,50),(40,20,14)),('HILLTOP HERBS TEA','grown above the clouds',(28,84,50),(240,236,190)),('THE BAY LEDGER','read what they hide',(236,230,216),(24,24,26)),('PALM TERRACE','homes above the tide',(206,120,84),(255,246,230)),('NIGHT FERRY','every hour, any weather',(12,70,84),(200,246,240))]
for i,(a,b,bg,fg) in enumerate(B):
    x,y=i%4*512,1536+i//4*256; t=Image.new('RGB',(512,256),bg); d=ImageDraw.Draw(t); lt=tuple(min(255,c+34) for c in bg)
    if i%4==0: [d.arc([300-r,60-r,300+r,60+r],0,360,fill=lt,width=8) for r in range(30,330,34)]
    elif i%4==1: [d.ellipse([R.randrange(512),R.randrange(256)]*1+[0,0],fill=lt) if False else d.ellipse([(q:=R.randrange(500)),(w:=R.randrange(240)),q+R.randrange(10,46),w+R.randrange(46,50)],fill=lt) for _ in range(26)]
    elif i%4==2: [d.polygon([(k*64,256),(k*64+20,70+R.randrange(120)),(k*64+58,256)],fill=lt) for k in range(9)]
    else: [d.line([(0,k*22+q),(512,k*22-60+q)],fill=lt,width=7) for k in range(18) for q in(0,)]
    s=92; q=f('Teko.ttf',s,700)
    while d.textlength(a,font=q)>470: s-=3; q=f('Teko.ttf',s,700)
    d.text((24,150),a,font=q,fill=fg,anchor='lm'); d.text((26,212),b,font=f('Hind-SemiBold.ttf',27),fill=fg,anchor='lm'); im.paste(t,(x,y))
os.makedirs(H+'/../game/assets/tex',exist_ok=True); im.save(H+'/../game/assets/tex/signs.png'); im.resize((1000,1000)).save('/tmp/claude-0/s/131544729742/scratchpad/signs.jpg')
