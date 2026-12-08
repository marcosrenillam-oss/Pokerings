"""Cose los encuadres de zoom-exterior (350x263, escala de juego) de cada región en un fondo continuo.
Uso: python3 tools/stitch.py [referencias/01-mapas] [tools/.work/bg]"""
import sys,glob,os,re,json
from PIL import Image
import numpy as np
from common import REF, WORK
base=sys.argv[1] if len(sys.argv)>1 else os.path.join(REF,'01-mapas')
outd=sys.argv[2] if len(sys.argv)>2 else os.path.join(WORK,'bg')
os.makedirs(outd,exist_ok=True)
meta={}
for reg in sorted(glob.glob(base+'/regiones-wasd/*/*/zoom-exterior')):
    d=os.path.dirname(reg); name=os.path.basename(d)
    fr={}
    for f in glob.glob(reg+'/fila-*.webp'):
        r,c=map(int,re.findall(r'(\d+)',os.path.basename(f)))
        fr[(r,c)]=np.array(Image.open(f).convert('RGB')).astype(float)
    R=max(k[0] for k in fr); C=max(k[1] for k in fr)
    h,w=263,350
    Z=Image.open(d+'/02-mapa-de-zona.webp')
    Wf=804 if C==3 and R==3 or name not in ('bosque-negro','moria-caradhras','valle-anduin-norte','anduin') else 988
    dx=(Wf-w)/(C-1)
    Hf=Z.size[1]*Wf/Z.size[0]
    dy0=(Hf-h)/(R-1)
    # refine dx,dy by pairwise ssd in +-8
    def sx(dx):
        dx=int(dx); return np.mean([np.mean((fr[(r,c)][:,dx:]-fr[(r,c+1)][:,:w-dx])**2) for r in range(1,R+1) for c in range(1,C)])
    def sy(dy):
        dy=int(dy)
        if h-dy<2: return 0
        return np.mean([np.mean((fr[(r,c)][dy:]-fr[(r+1,c)][:h-dy])**2) for r in range(1,R) for c in range(1,C+1)])
    dxb=min(range(int(dx)-6,int(dx)+7),key=sx)
    dyb=min(range(int(dy0)-8,min(h-1,int(dy0)+9)),key=sy)
    W=dxb*(C-1)+w; H=dyb*(R-1)+h
    acc=np.zeros((H,W,3)); wt=np.zeros((H,W,1))
    # feather weights
    yy,xx=np.mgrid[0:h,0:w]
    fw=np.minimum.reduce([xx+1,w-xx,yy+1,h-yy]).astype(float)[:,:,None]
    fw=np.minimum(fw,12)
    for (r,c),a in fr.items():
        X=(c-1)*dxb; Y=(r-1)*dyb
        acc[Y:Y+h,X:X+w]+=a*fw; wt[Y:Y+h,X:X+w]+=fw
    img=(acc/np.maximum(wt,1e-6)).clip(0,255).astype('uint8')
    Image.fromarray(img).save(f'{outd}/{name}.png')
    meta[name]=dict(R=R,C=C,dx=dxb,dy=dyb,W=W,H=H,errx=round(sx(dxb)),erry=round(sy(dyb)))
    print(name,meta[name])
json.dump(meta,open(outd+'/stitch.json','w'),indent=1)
