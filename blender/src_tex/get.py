import json,urllib.request,os,sys
from concurrent.futures import ThreadPoolExecutor
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'texture-fetch/1.0'}),timeout=60).read()
def one(a):
    f=json.loads(get('https://api.polyhaven.com/files/'+a)); i=json.loads(get('https://api.polyhaven.com/info/'+a)); r=[]
    for m in('Diffuse','nor_gl','Rough','AO'):
        if m in f: open('src/%s_%s.jpg'%(a,m),'wb').write(get(f[m]['1k']['jpg']['url'])); r.append(m)
    return a,r,i.get('dimensions'),list(i.get('authors',{}))
with ThreadPoolExecutor(6) as e:
    for x in e.map(one,sys.argv[1:]): print(*x)
