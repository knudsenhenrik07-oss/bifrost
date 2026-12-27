import numpy as np,sys
from scipy.ndimage import gaussian_filter
from PIL import Image
def run(OUT,W):
    d=np.load(OUT+'.npz');s=W/3840;x=d['im'].astype(float)+d['b']+d['br'];H=x.shape[0]
    g=lambda a,k:np.stack([gaussian_filter(a[...,c],k*s) for c in range(3)],-1)
    x=x+.22*g(d['b'],14)+.20*g(d['b'],60)+.22*g(d['b'],190)+.05*g(np.minimum(x,2),40)
    x*=1.9
    x=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)
    x=np.clip(x,0,1)**(1/2.2)
    yy,xx=np.mgrid[0:H,0:W];r=((xx/W-.5)**2+((yy/H-.48)*.8)**2)
    x*=(1-.75*r)[...,None]
    rng=np.random.default_rng(1);x+=rng.normal(0,.006,x.shape[:2])[...,None]+(rng.random(x.shape)-.5)/255
    Image.fromarray((np.clip(x,0,1)*255+.5).astype('u1')).save(OUT+'.png')
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))
