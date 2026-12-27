# Skriver loggans SVG-filer
import math,sys
H=['#ff4a4a','#ff8a3c','#ffd23f','#4be07a','#3cc6ff','#5b6cff','#b45cff']
def rune(cx,cy,k,w,col):
    p=[(0,-196,0,196)]
    for m in(-1,1):
        for y in(-18,80):p+=[(0,y,m*66,y+49),(m*66,y+49,0,y+98)]
        p+=[(0,-52,m*112,-152),(0,-108,m*76,-176)]
    d=' '.join(f'M{cx+a*k:.2f} {cy+b*k:.2f}L{cx+c*k:.2f} {cy+e*k:.2f}' for a,b,c,e in p)
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def arcs(cx,cy,r0,step,w,a,cols):
    s=''
    for i,c in enumerate(cols):
        r=r0+i*step;x=r*math.sin(a);y=r*math.cos(a)
        s+=f'<path d="M{cx-x:.2f} {cy-y:.2f}A{r:.2f} {r:.2f} 0 {int(a>1.5708)} 1 {cx+x:.2f} {cy-y:.2f}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'
    return s
def svg(n,b,s=256):open(n,'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 256 256">{b}</svg>\n')
o=sys.argv[1]
# färglogga: runa under regnbågsbron
svg(o+'/bifrost-logo.svg',arcs(128,152,86,5.4,3.8,1.75,H)+rune(128,160,.39,10,'#f2ede2'))
# vit (paneler, info)
svg(o+'/bifrost-logo-white.svg',arcs(128,152,96,16,7,1.75,['#fff','#fff'])+rune(128,160,.39,11,'#fff'))
# liten ikon till startmenyn: grövre linjer, tål 22 px
svg(o+'/bifrost-start.svg',arcs(128,146,108,14,15,1.75,['#8f7bff'])+rune(128,152,.47,18,'#f2ede2'))
