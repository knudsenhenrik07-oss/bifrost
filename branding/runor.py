import sys,numpy as np
from math import *
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,map_coordinates
W=int(sys.argv[1]);OUT=sys.argv[2];LOGIN=len(sys.argv)>3;H=W*9//16;s=W/3840;SS=2;K=s*SS
rng=np.random.default_rng(7)
# Yngre futhark som streck (x 0..1, y 0 topp..1 botten), stav vid x=.0 el .5
R={
'f':[(0,0,0,1),(0,.52,.55,.08),(0,.80,.62,.28)],
'u':[(0,0,0,1),(0,0,.5,.32),(.5,.32,.5,1)],
'th':[(0,0,0,1),(0,.25,.42,.5),(.42,.5,0,.75)],
'o':[(.3,0,.3,1),(0,.22,.6,.42),(0,.46,.6,.66)],
'r':[(0,0,0,1),(0,0,.5,.24),(.5,.24,.02,.5),(.02,.5,.5,1)],
'k':[(0,0,0,1),(0,.55,.45,.15)],
'h':[(.3,0,.3,1),(0,.32,.6,.68),(.6,.32,0,.68)],
'n':[(.3,0,.3,1),(.02,.38,.58,.62)],
'i':[(0,0,0,1)],
'a':[(.3,0,.3,1),(.58,.38,.02,.62)],
's':[(0,0,0,.58),(0,.58,.42,.36),(.42,.36,.42,1)],
't':[(.35,0,.35,1),(.35,0,0,.3),(.35,0,.7,.3)],
'b':[(0,0,0,1),(0,0,.46,.25),(.46,.25,0,.5),(0,.5,.46,.75),(.46,.75,0,1)],
'm':[(.35,0,.35,1),(0,0,.35,.34),(.7,0,.35,.34)],
'l':[(0,0,0,1),(0,0,.45,.34)],
'R':[(.35,0,.35,1),(.35,.66,0,1),(.35,.66,.7,1)]}
def wid(r):return max(max(a[0],a[2]) for a in R[r])
class L:
    def __init__(q):q.i=Image.new('L',(W*SS,H*SS));q.d=ImageDraw.Draw(q.i)
    def line(q,a,b,w,v=255):
        w*=K;a=(a[0]*K,a[1]*K);b=(b[0]*K,b[1]*K);q.d.line([a,b],fill=v,width=max(1,round(w)))
        if w>3:
            for p in(a,b):q.d.ellipse([p[0]-w/2,p[1]-w/2,p[0]+w/2,p[1]+w/2],fill=v)
    def circ(q,c,r,w,v=255):
        q.d.ellipse([(c[0]-r-w/2)*K,(c[1]-r-w/2)*K,(c[0]+r+w/2)*K,(c[1]+r+w/2)*K],outline=v,width=max(1,round(w*K)))
    def arr(q):return np.asarray(q.i.resize((W,H),Image.BOX)).astype(float)/255
def rune(l,r,c,h,ang,w,v=255):
    m=wid(r)/2
    for x0,y0,x1,y1 in R[r]:
        P=[]
        for x,y in((x0,y0),(x1,y1)):
            x=(x-m)*h*.82;y=(y-.5)*h
            P.append((c[0]+x*cos(ang)-y*sin(ang),c[1]+x*sin(ang)+y*cos(ang)))
        l.line(P[0],P[1],w,v)
C=(1920,1040)
pol=lambda r,a:(C[0]+r*sin(a),C[1]-r*cos(a))
fine=L();main=L();sig=L();txt=L();rain=L()
# --- ringar
for r,w,v in((905,2.5,150),(893,1.5,80),(775,2.5,150),*(() if LOGIN else ((664,1.5,110),(600,1.5,90),(590,1.5,50))),(262,2.5,170),(250,1.5,90)):fine.circ(C,r,w,v)
for i in range(360):
    a=2*pi*i/360;big=i%15==0;fine.line(pol(893,a),pol(893-(20 if big else 9),a),2 if big else 1.3,150 if big else 80)
# --- runring: hela futharken i ordning, upprepad
F=['f','u','th','o','r','k','h','n','i','a','s','t','b','m','l','R']
n=48
for i in range(n):
    a=2*pi*(i+.5)/n;rune(main,F[i%16],pol(822,a),62,a,5.2,200)
# --- kodring
font=ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf',round(33*K))
T='FROM ghcr.io/ublue-os/bazzite:stable  ::  RUN /ctx/build.sh  ::  bootc container lint  ::  cosign verify bifrost:latest  ::  bootc switch bifrost:latest  ::  ostree commit  ::  systemctl reboot  ::  '
rad=716;N=len(T)
for i,ch in enumerate(T):
    if ch==' ' or LOGIN:continue
    a=2*pi*i/N;t=Image.new('L',(round(60*K),)*2);ImageDraw.Draw(t).text((30*K,30*K),ch,font=font,fill=215,anchor='mm')
    t=t.rotate(-degrees(a),Image.BICUBIC);x,y=pol(rad,a);p=(round((x-30)*K),round((y-30)*K))
    txt.i.paste(255,p,t)
# --- heptagram {7/3}, en spets per runa i BIFROST
V=[pol(775 if LOGIN else 600,2*pi*i/7) for i in range(7)]
for i in range(7):fine.line(V[i],V[(i+3)%7],2.6,150);fine.line(V[i],V[(i+2)%7],1.3,60)
name=['b','i','f','r','o','s','t'];mask=L()
for i in range(7):
    p=pol(600,2*pi*i/7);mask.d.ellipse([(p[0]-62)*K,(p[1]-62)*K,(p[0]+62)*K,(p[1]+62)*K],fill=255)
mask.d.ellipse([(C[0]-250)*K,(C[1]-250)*K,(C[0]+250)*K,(C[1]+250)*K],fill=255)
node=L();nodes=[]
for i in range(7):
    p=pol(600,2*pi*i/7);node.circ(p,62,2.5,190);node.circ(p,54,1.3,90)
    q=L();rune(q,name[i],p,66,0,6.5);nodes.append(q.arr())
# --- bindruna: stav (i), speglad b, speglad f
cx,cy=C;t=cy-196;b=cy+196;w=13
sig.line((cx,t),(cx,b),w)
for m in(-1,1):
    for y in(cy-18,cy+80):
        sig.line((cx,y),(cx+m*66,y+49),w);sig.line((cx+m*66,y+49),(cx,y+98),w)
    sig.line((cx,cy-52),(cx+m*112,cy-152),w);sig.line((cx,cy-108),(cx+m*76,cy-176),w)
# --- runregn i kanterna
for x in range(40,3840,74):
    e=abs(x-1920)/1920
    if e<.50:continue
    y=rng.uniform(-900,200)
    while y<2160:
        ln=rng.integers(7,22);pk=rng.uniform(.25,1)
        for k in range(ln):
            v=pk*(k/ln)**1.6*min(1,(e-.48)/.3)
            if rng.random()<.72:rune(rain,F[rng.integers(16)],(x,y),34,0,2.6,int(170*v)+4)
            else:rain.d.text((x*K,y*K),'01{}$#/;:<>'[rng.integers(11)],font=font,fill=int(150*v)+4,anchor='mm')
            y+=52
        y+=rng.uniform(120,700)
# --- sten/rök
def noise(sx,sy,o,seed,warp=None):
    g=np.random.default_rng(seed);yy,xx=np.mgrid[0:H,0:W]/s;z=np.zeros((H,W));a=.5
    for k in range(o):
        G=g.random((64,64));u=xx/sx*2**k;v=yy/sy*2**k
        if warp is not None:u=u+warp*2**k;v=v+warp*.7*2**k
        z+=a*map_coordinates(G,[v%64,u%64],order=1,mode='grid-wrap');a*=.52
    return z
w1=noise(1100,900,5,1);smoke=noise(1300,650,6,2,w1*2.6)
smoke=np.clip((smoke-.36)/.34,0,1)**1.7
stone=noise(210,210,6,3);gx=np.gradient(gaussian_filter(stone,1.2*s),axis=1)*W/3840*14
crack=noise(520,520,5,5,w1*1.4);crack=np.exp(-(np.abs(crack-.485)/.0028)**1)
yy,xx=np.mgrid[0:H,0:W]/s;dx=xx-C[0];dy=yy-C[1];r=np.hypot(dx,dy);th=np.arctan2(dx,-dy)
G=lambda a,k:gaussian_filter(a,k*s)
im=np.zeros((H,W,3))
glow=np.exp(-(r/1050)**2)
base=np.array([.0060,.0066,.0085]);im+=base*(1+1.0*gx.clip(-.7,.9)*0.8)[...,None]*(.45+1.5*glow)[...,None]
im+=(smoke*(.10+.9*np.exp(-((r-850)/620)**2)))[...,None]*np.array([.020,.024,.032])
im-=(crack*.004*(.3+glow))[...,None]
m=1-mask.arr()
gap=1
if LOGIN:   # inloggning: ringen bryts nertill, där ordet BIFROST står
    m=1-np.clip((250-r)/2+.5,0,1)
    m=m*(1-.75*np.clip((1-np.hypot(dx/520,(yy-480)/170))*3,0,1))
    gap=1-np.clip((470-np.abs(dx))/70,0,1)*(yy>1700)
    m=m*gap
wear=.45+.75*np.clip((noise(330,330,5,9)-.33)/.3,0,1)   # slitna linjer
bone=np.array([.80,.76,.68]);cold=np.array([.42,.52,.66])
f=fine.arr()*m*wear;im+=f[...,None]*cold*.20+G(f,16)[...,None]*cold*.10
a=main.arr()*wear*gap;im+=a[...,None]*bone*.30+G(a,14)[...,None]*bone*.12
a=txt.arr()*wear;im+=a[...,None]*cold*.26+G(a,12)[...,None]*cold*.10
a=rain.arr();im+=a[...,None]*np.array([.30,.42,.50])*.17+G(a,9)[...,None]*cold*.05
im+=0 if LOGIN else node.arr()[...,None]*bone*.22
hues=np.array([[1.,.07,.08],[1.,.33,.05],[1.,.74,.12],[.16,.90,.30],[.08,.72,1.],[.20,.26,1.],[.62,.14,1.]])
for i,q in enumerate([] if LOGIN else nodes):
    im+=q[...,None]*(hues[i]*.75+.10)+G(q,9)[...,None]*hues[i]*.55+G(q,45)[...,None]*hues[i]*.75
# --- bron: spektralbåge mellan ringarna 262 och 340, över sigillet
rr=(r-278)/50;arc=np.clip((1.75-np.abs(th))/1.5,0,1)**1.5*((rr>0)&(rr<1))
lane=np.clip((1-rr)*7,0,6.999);k=lane.astype(int);fr=lane-k
sep=np.clip((.30-np.abs(fr-.5))/.10,0,1)
streak=.45+.75*noise(60,60,3,12)
A=(arc*sep*streak)[...,None]*hues[::-1][k]*.42
im+=A+np.stack([G(A[...,c],16)*.55+G(A[...,c],70)*.7+G(A[...,c],240)*.55 for c in range(3)],-1)
g=sig.arr();im+=g[...,None]*np.array([1.,.96,.88])*1.0+G(g,10)[...,None]*bone*.45+G(g,55)[...,None]*np.array([.75,.72,.85])*.42
im*=(1-.55*np.clip((r-900)/1300,0,1))[...,None]
x=np.maximum(im,0)*1.35;x=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14);x=np.clip(x,0,1)**(1/2.2)
x+=rng.normal(0,.007,(H,W))[...,None]+(rng.random(x.shape)-.5)/255
Image.fromarray((x.clip(0,1)*255+.5).astype('u1')).save(OUT+'.png')
