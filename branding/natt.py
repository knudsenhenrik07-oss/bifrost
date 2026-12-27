import sys,numpy as np,time
from numba import njit,prange
from math import sqrt,exp,sin,cos,floor,pi,atan2
from scipy.ndimage import gaussian_filter
from PIL import Image
W=int(sys.argv[1]);H=W*9//16;SPP=int(sys.argv[2]);OUT=sys.argv[3]
FM=dict(fastmath=True,cache=False)
@njit(**FM)
def hsh(i,j):
    n=(i*374761393+j*668265263)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff
    return ((n^(n>>16))&0xffffff)/16777215.
@njit(**FM)
def nd(x,y):
    i=int(floor(x));j=int(floor(y));fx=x-i;fy=y-j
    ux=fx*fx*fx*(fx*(fx*6-15)+10);uy=fy*fy*fy*(fy*(fy*6-15)+10)
    dx=30*fx*fx*(fx*(fx-2)+1);dy=30*fy*fy*(fy*(fy-2)+1)
    a=hsh(i,j);b=hsh(i+1,j);c=hsh(i,j+1);d=hsh(i+1,j+1);k=a-b-c+d
    return a+(b-a)*ux+(c-a)*uy+k*ux*uy,dx*(b-a+k*uy),dy*(c-a+k*ux)
@njit(**FM)
def fbm(x,y,o):
    s=0.;a=.5
    for _ in range(o):
        s+=a*nd(x,y)[0];a*=.5;x,y=1.6*x+1.2*y+3.1,-1.2*x+1.6*y+1.7
    return s
@njit(**FM)
def ero(x,y,o):
    s=0.;a=1.;sx=0.;sy=0.
    for _ in range(o):
        n,dx,dy=nd(x,y);sx+=dx*.75;sy+=dy*.75
        s+=a*n/(1+sx*sx+sy*sy);a*=.49;x,y=1.6*x+1.2*y,-1.2*x+1.6*y
    return s
@njit(**FM)
def ss(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)));return t*t*(3-2*t)
@njit(**FM)
def height(x,z,o):
    c=.9*sin(z*.22+.4)+.35*sin(z*.61)
    d=abs(x-c)-(1.15+.05*z)
    env=ss(-.1,3.2,d)
    e=ero(x*.62+7.3,z*.62+2.1,o)
    h=env*(e*2.1+.25)+(e-.55)*.35*ss(-.6,.5,d)-.16+.12*ss(-.3,.2,d)
    # huvudtoppen
    r=sqrt((x-3.6)**2+((z-17)*.8)**2)
    h+=max(0.,1-r/4.6)**1.45*3.6*(.62+.55*e)
    r=sqrt((x+5.2)**2+((z-13)*.8)**2)
    h+=max(0.,1-r/3.6)**1.4*1.7*(.6+.55*e)
    r=sqrt((x+1.2)**2+((z-27)*.6)**2)
    h+=max(0.,1-r/6)**1.3*2.6*(.5+.6*e)
    return h
CY=.42
@njit(**FM)
def trace(ox,oy,oz,dx,dy,dz,tmax,q):
    t=.35;pt=t
    while t<tmax:
        y=oy+dy*t
        if y>6.5 and dy>0:return -1.
        d=y-height(ox+dx*t,oz+dz*t,7)
        if d<.0006*t:
            a=pt;b=t
            for _ in range(7):
                m=.5*(a+b)
                if oy+dy*m<height(ox+dx*m,oz+dz*m,9):b=m
                else:a=m
            return b
        pt=t;t+=max(.0025*t*q,.33*d)
    return -1.
@njit(**FM)
def aurora(dx,dy,dz):
    r=g=b=0.
    if dy<.015:return r,g,b
    N=70
    for i in range(N):
        f=(i+.5)/N;alt=1+f*1.5
        k=alt/(dy+.05);x=dx*k;z=dz*k
        w=fbm(x*.35+4.2,z*.35+1.3,3)
        n=x*.34-.30*z+3.0*w+1.6
        prof=ss(0,.05,f)*exp(-f*3.6)
        s=0.
        for c,wd,am in ((1.15,.040,1.1),(2.05,.055,.9),(2.95,.05,.8),(.25,.06,.7)):
            q=(n-c)/(wd*1.6)
            # skarp framkant, mjuk baksida
            s+=am*exp(-q*q) + am*.16*exp(-abs(n-c)*4.)
        ray=.35+1.3*nd(x*5.+w*9,z*5.)[0]**2*1.4
        pat=.25+1.1*ss(.3,.7,fbm(x*.5+9,z*.5+5,2))
        v=s*prof*ray*pat*exp(-k*.055)
        r+=v*(.10+.75*ss(.3,.95,f));g+=v*(1.-.80*ss(.15,.8,f));b+=v*(.42+.5*ss(.1,.7,f))
    m=.080*ss(.015,.12,dy)
    return r*m,g*m,b*m
@njit(**FM)
def sky(dx,dy,dz,stars,px):
    y=max(dy,0.)
    r=.0035+.010*exp(-y*7);g=.0065+.030*exp(-y*6);b=.017+.045*exp(-y*5)
    # vintergata
    m=dx*.55+dy*.62-dz*.33+.02;mw=exp(-(m/.16)**2)
    if mw>.01:
        q=fbm(dx*5+3,dy*5+dz*3,5);v=mw*max(0.,q-.28)*.055
        r+=v*.8;g+=v*.85;b+=v*1.15
    if stars:
        u=atan2(dx,dz)
        for sc,th,br in ((75.,.965,.40),(170.,.93,.20),(30.,.982,1.1)):
            a=u*sc;c=dy*sc;i=int(floor(a));j=int(floor(c));h=hsh(i+91,j+17)
            if h>th-.05*mw:
                cx=i+.2+.6*hsh(i+5,j+77);cy=j+.2+.6*hsh(i+55,j+7)
                d2=((a-cx)**2+(c-cy)**2)/(sc*max(px*.62,.00034))**2
                w=br*(hsh(i+3,j+3)**3+.12)*exp(-d2)*ss(0,.12,dy);t=hsh(i,j+400)
                r+=w*(.75+.35*t);g+=w*.9;b+=w*(1.15-.3*t)
    a,c,e=aurora(dx,dy,dz)
    return r+a,g+c,b+e
LX,LY,LZ=-.62,.42,-.35
_l=sqrt(LX*LX+LY*LY+LZ*LZ);LX/=_l;LY/=_l;LZ/=_l
@njit(**FM)
def shade(x,y,z,dx,dy,dz,t,o):
    e=max(.0012,.0007*t)
    h=height(x,z,o);nx=h-height(x+e,z,o);nz=h-height(x,z+e,o)
    l=sqrt(nx*nx+nz*nz+e*e);nx/=l;ny=e/l;nz/=l
    dif=max(0.,nx*LX+ny*LY+nz*LZ)
    if dif>0:
        s=.05;sh=1.
        for _ in range(26):
            c=(y+LY*s)-height(x+LX*s,z+LZ*s,5)
            sh=min(sh,14*c/s+.2)
            if sh<=0:break
            s+=max(.05,.5*c)
        dif*=max(0.,min(1.,sh))
    n=fbm(x*9,z*9,3)
    snow=ss(.50,.68,ny+.13*(n-.45)+.07*min(y,2.))*ss(.02,.16,y+.1*n)
    ar=.030+.72*snow;ag=.032+.78*snow;ab=.040+.86*snow
    amb=.35+.65*ny
    r=ar*(dif*.056+amb*.007);g=ag*(dif*.085+amb*.028);b=ab*(dif*.135+amb*.035)
    # ljus från bron
    bx=-2.2-x;by=1.6-y;bz=8.5-z;d2=bx*bx+by*by+bz*bz;d=sqrt(d2)
    k=max(0.,(nx*bx+ny*by+nz*bz)/d)*.16/(1+d2*.55)
    r+=ar*k*1.0;g+=ag*k*.75;b+=ab*k*1.1
    f=1-exp(-(t*.040)**1.35);m=(1-exp(-t*.10))*exp(-max(y,0.)*4.2)*.75
    f=1-(1-f)*(1-m)
    return r*(1-f)+.0125*f,g*(1-f)+.036*f,b*(1-f)+.052*f
@njit(parallel=True,**FM)
def render(W,H,spp,FOC,PIT):
    im=np.zeros((H,W,3));dep=np.full((H,W),1e9);px=1/(FOC*W)
    cp=cos(PIT);sp=sin(PIT)
    for j in prange(H):
        for i in range(W):
            for s in range(spp):
                jx=(s+.5)/spp;jy=((s*0.618+.5)%1.)
                u=((i+jx)/W-.5)/FOC;v=-((j+jy)/H-.5)*H/W/FOC
                l=sqrt(u*u+v*v+1);dx=u/l;dy=(v*cp+sp)/l;dz=(cp-v*sp)/l
                tw=-CY/dy if dy<-1e-5 else 1e9
                t=trace(0.,CY,0.,dx,dy,dz,min(tw,46.),1.)
                if t>0:
                    r,g,b=shade(dx*t,CY+dy*t,dz*t,dx,dy,dz,t,12)
                    if t<dep[j,i]:dep[j,i]=t
                elif tw<1e8:
                    x=dx*tw;z=dz*tw
                    a=.020/(1+tw*.10);R=hsh(i*spp+s+13,j+999)-.5;R2=hsh(i*spp+s+513,j+77)-.5
                    n1=fbm(x*7,z*16,4)-.47;n2=fbm(x*7+31,z*16+9,3)-.44
                    nx=a*n2*1.6+R2*.003;nz=a*n1*3.2+R*.010
                    k=2*(dx*nx+dy+dz*nz);rx=dx-k*nx;ry=abs(dy-k);rz=dz-k*nz
                    q=sqrt(rx*rx+ry*ry+rz*rz);rx/=q;ry/=q;rz/=q
                    t2=trace(x,.004,z,rx,ry,rz,42.,2.2)
                    if t2>0:r,g,b=shade(x+rx*t2,ry*t2,z+rz*t2,rx,ry,rz,tw+t2,8)
                    else:r,g,b=sky(rx,ry,rz,False,px)
                    F=.10+.90*(1-abs(dy))**4
                    r=r*F*.85+.0008;g=g*F*.9+.0022;b=b*F*.95+.0042
                    m=(1-exp(-tw*.05))*.55
                    r=r*(1-m)+.0125*m;g=g*(1-m)+.036*m;b=b*(1-m)+.052*m
                    if tw<dep[j,i]:dep[j,i]=tw
                else:r,g,b=sky(dx,dy,dz,True,px)
                im[j,i,0]+=r/spp;im[j,i,1]+=g/spp;im[j,i,2]+=b/spp
    return im,dep
FOC=.80;PIT=.155
@njit(**FM)
def spect(v):
    # 0..1 -> röd..violett, dämpad
    k=((1.,.10,.10),(1.,.36,.06),(1.,.78,.14),(.18,.95,.32),(.10,.72,1.),(.20,.28,1.),(.62,.16,1.))
    x=min(5.999,max(0.,v*6));i=int(x);f=x-i
    return k[i][0]*(1-f)+k[i+1][0]*f,k[i][1]*(1-f)+k[i+1][1]*f,k[i][2]*(1-f)+k[i+1][2]*f
@njit(**FM)
def bridge(W,H,dep,N,FOC,PIT,refl):
    o=np.zeros((H,W,3));cp=cos(PIT);sp=sin(PIT)
    for n in range(N):
        u=np.random.random()**1.0;v=np.random.random()
        # båge från vänstra stranden till huvudtoppen
        x=-3.3+6.6*u+.25*sin(u*3);z=5.2+11.0*u
        y=.10+2.55*u+2.35*sin(pi*u)**.9*(1-.25*u)
        w=.62
        ox=w*(v-.5)*.80;oz=-w*(v-.5)*.60
        fl=fbm(v*26,u*5+v*2,3);fl=ss(.25,.72,fl)
        bri=(.22+1.25*fl*fl)*(1-.35*ss(.75,1.,u))
        edge=exp(-((v-.02)/.02)**2)+exp(-((v-.98)/.02)**2);bri+=.7*edge
        if np.random.random()<.10:   # lösa gnistor
            y-=np.random.random()**3*.45;bri*=.35
        X=x+ox;Y=y+(.5-v)*.20;Z=z+oz
        if refl:
            Y=-Y;Y+=np.random.normal()*.05
        Yc=Y-CY;d=sqrt(X*X+Yc*Yc+Z*Z)
        cz=Z*cp+Yc*sp;cy=-Z*sp+Yc*cp
        a=(X/cz*FOC+.5)*W;b=(-cy/cz*FOC*W/H+.5)*H
        i=int(a);j=int(b)
        if i<0 or j<0 or i>=W or j>=H:continue
        if refl:
            tt=dep[j,i]; dyw=Yc/d
            if abs(-CY/dyw-tt)>.05*tt:continue
            bri*=.42
        elif d>dep[j,i]:continue
        r,g,bb=spect(v);bri*=exp(-d*.03)*(1-ss(.90,1.,u))*(1+1.2*exp(-((u-.93)/.04)**2))
        o[j,i,0]+=r*bri;o[j,i,1]+=g*bri;o[j,i,2]+=bb*bri
    return o*(W*H/N)
t0=time.time()
im,dep=render(W,H,SPP,FOC,PIT);print('terr',time.time()-t0)
s=W/3840
N=int(9e7*s*s)+3000000
b=bridge(W,H,dep,N,FOC,PIT,False)*.0165;br=bridge(W,H,dep,N//2,FOC,PIT,True)*.0165
b=np.stack([gaussian_filter(b[...,c],1.1*s) for c in range(3)],-1)
br=np.stack([gaussian_filter(br[...,c],(5*s,2.5*s)) for c in range(3)],-1)
np.savez(OUT+'.npz',im=im.astype('f4'),b=b.astype('f4'),br=br.astype('f4'))
import grade;grade.run(OUT,W)
print(time.time()-t0)
