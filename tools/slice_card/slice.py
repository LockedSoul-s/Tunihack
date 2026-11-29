"""slice_card: slice a tarot-card illustration into depth layers for the Foolproof parallax card.

    python slice.py SOURCE.png OUT_DIR

Writes bg/pipes/fig/near/dog/frame PNGs (RGBA, 2x the source size, all registered to one grid). The polygons
below were read by hand off a grid overlay of the ORIGINAL 270x380 artwork: they are specific to that image.
For different artwork you must redo them (see tools/slice_card/README.md). Needs numpy, opencv-python-headless.
"""
import cv2, numpy as np, json, sys, pathlib
if len(sys.argv) != 3:
    sys.exit(__doc__)
SRC, OUT = sys.argv[1], sys.argv[2]
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)
S=2
im0=cv2.imread(SRC); H0,W0=im0.shape[:2]
up=cv2.resize(im0,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
blur=cv2.GaussianBlur(up,(0,0),1.1); up=cv2.addWeighted(up,1.4,blur,-0.4,0)   # gentle unsharp after upscale
H,W=up.shape[:2]

def poly(*polys):
    m=np.zeros((H,W),np.uint8)
    for p in polys: cv2.fillPoly(m,[np.round(np.array(p,np.float32)*S).astype(np.int32)],255)
    return m
def k(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r)+1,2*int(r)+1))
def rrect(x0,y0,x1,y1,r):
    m=np.zeros((H,W),np.uint8); x0,y0,x1,y1,r=[int(v*S) for v in (x0,y0,x1,y1,r)]
    cv2.rectangle(m,(x0+r,y0),(x1-r,y1),255,-1); cv2.rectangle(m,(x0,y0+r),(x1,y1-r),255,-1)
    for cx,cy in ((x0+r,y0+r),(x1-r,y0+r),(x0+r,y1-r),(x1-r,y1-r)): cv2.circle(m,(cx,cy),r,255,-1)
    return m

# ---- hand-read polygons (native 270x380 coords) ----
UPPER=[(118,91),(124,99),(138,101),(144,112),(145,128),(152,131),(162,142),(164,160),(162,185),(160,206),(142,210),(122,210),(104,205),(100,195),(101,175),(104,155),(100,142),(92,136),(78,131),(64,125),(60,118),(68,114),(84,119),(100,127),(105,128),(106,116),(108,104),(112,96)]
LEG_L=[(112,205),(126,208),(120,228),(104,252),(92,268),(86,282),(84,298),(72,306),(62,300),(62,286),(70,276),(82,262),(96,242),(106,222)]
LEG_R=[(130,208),(146,210),(150,236),(148,262),(152,284),(157,296),(156,306),(128,306),(126,296),(132,284),(132,262),(128,236)]
STAFF=[(184,145),(191,148),(159,278),(151,275)]
DOG=[(148,246),(158,236),(170,234),(180,240),(196,246),(212,252),(220,262),(220,300),(206,298),(204,278),(190,276),(185,298),(170,302),(168,282),(160,266),(150,262)]
NEAR=[(44,250),(62,258),(84,272),(98,282),(106,283),(224,283),(224,368),(44,368)]
PIPES=[(186,72),(224,72),(224,238),(186,238)]
HOLE=rrect(52,26,212,360,10)
# keep the "0" medallion and the "FOOL" plate baked into the frame
hole=HOLE.copy()
cv2.circle(hole,(int(135*S),int(17*S)),int(16*S),0,-1)
cv2.rectangle(hole,(int(112*S),int(352*S)),(int(148*S),int(372*S)),0,-1)
WIN=rrect(46,20,218,366,12)          # the window the art lives in (a little larger than the hole)

def grab(core, avoid=None, band=9, iters=6):
    mask=np.full((H,W),cv2.GC_BGD,np.uint8)
    mask[cv2.dilate(core,k(band*S))>0]=cv2.GC_PR_BGD
    mask[core>0]=cv2.GC_PR_FGD
    mask[cv2.erode(core,k(4*S))>0]=cv2.GC_FGD
    if avoid is not None: mask[avoid>0]=cv2.GC_BGD
    bg=np.zeros((1,65)); fg=np.zeros((1,65))
    cv2.grabCut(up,mask,(0,0,1,1),bg,fg,iters,cv2.GC_INIT_WITH_MASK)
    gc=((mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD)).astype(np.uint8)*255
    out=cv2.bitwise_or(gc,cv2.erode(core,k(3*S)))                       # guaranteed core (dark legs)
    out=cv2.morphologyEx(out,cv2.MORPH_CLOSE,k(2*S)); out=cv2.morphologyEx(out,cv2.MORPH_OPEN,k(1))
    n,lab,st,_=cv2.connectedComponentsWithStats(out)
    keep=np.zeros_like(out)
    for i in range(1,n):
        if st[i,cv2.CC_STAT_AREA]>60*S*S: keep[lab==i]=255
    return keep

dog_core=poly(DOG)
fig_core=poly(UPPER,LEG_L,LEG_R,STAFF)
dog=grab(dog_core,band=6)
fig=grab(fig_core,avoid=cv2.erode(dog_core,k(2*S)),band=7)
fig=cv2.bitwise_and(fig,cv2.bitwise_not(cv2.erode(dog,k(1))))   # the dog is in front of the staff
NEAR_PLAT=[(98,282),(106,283),(224,283),(224,368),(98,368)]
NEAR_WASH=[(44,246),(66,256),(90,276),(100,284),(100,368),(44,368)]
plat=cv2.bitwise_and(poly(NEAR_PLAT),cv2.bitwise_not(cv2.bitwise_or(fig,dog)))
wash_soft=cv2.GaussianBlur(poly(NEAR_WASH),(0,0),7*S)                      # soft falloff: no hard seam in the painted wash
wash_soft=cv2.bitwise_and(wash_soft,cv2.bitwise_not(cv2.bitwise_or(fig,dog)))
near=np.maximum(plat,wash_soft)                                            # a soft-edged "mask", used as alpha directly
pipes=cv2.bitwise_and(poly(PIPES),cv2.bitwise_not(cv2.bitwise_or(cv2.bitwise_or(fig,dog),near)))
for m in (fig,dog,pipes): m[:]=cv2.bitwise_and(m,cv2.dilate(WIN,k(8*S)))   # nothing outside the window region

def alpha(m,feather=0.9):
    a=cv2.GaussianBlur(m,(0,0),feather*S/2+0.3); return a
def rgba(mask):
    a=alpha(mask); out=cv2.cvtColor(up,cv2.COLOR_BGR2BGRA); out[:,:,3]=a; return out
cv2.imwrite(f"{OUT}/fig.png",rgba(fig)); cv2.imwrite(f"{OUT}/dog.png",rgba(dog))
nn=cv2.cvtColor(up,cv2.COLOR_BGR2BGRA); nn[:,:,3]=np.maximum(alpha(plat),wash_soft); cv2.imwrite(f"{OUT}/near.png",nn); cv2.imwrite(f"{OUT}/pipes.png",rgba(pipes))

# background plate: everything that became a layer is inpainted away (inside the window only)
remove=cv2.bitwise_and(cv2.dilate(cv2.bitwise_or(cv2.bitwise_or(fig,dog),cv2.bitwise_or((near>40).astype(np.uint8)*255,pipes)),k(2*S)),cv2.dilate(WIN,k(6*S)))
known=(remove==0)&(cv2.erode(WIN,k(7*S))>0)          # only real ART pixels may feed the fill (never the gold frame)
kf=known.astype(np.float32); out=up.astype(np.float32).copy(); filled=known.copy()
for sigma in (3,6,12,24,48):
    sg=sigma*S/2
    num=cv2.GaussianBlur(out*kf[:,:,None],(0,0),sg); den=cv2.GaussianBlur(kf,(0,0),sg)
    ok=(den>0.03)&(~filled)
    out[ok]=num[ok]/den[ok][:,None]; kf=np.where(ok,1.0,kf).astype(np.float32); filled|=ok
tex=np.random.default_rng(7).normal(0,3.0,out.shape[:2]).astype(np.float32)   # tiny grain so the fill is not a dead flat gradient
region=(remove>0)&(cv2.dilate(WIN,k(6*S))>0)
out[region]+=tex[region][:,None]
bgplate=np.where(region[:,:,None],np.clip(out,0,255),up).astype(np.uint8)
bgb=cv2.cvtColor(bgplate,cv2.COLOR_BGR2BGRA); bgb[:,:,3]=255
cv2.imwrite(f"{OUT}/bg.png",bgb)

# frame: the original card with the window cut out (alpha 0 in the hole)
frame=cv2.cvtColor(up,cv2.COLOR_BGR2BGRA); frame[:,:,3]=255-cv2.GaussianBlur(hole,(0,0),0.8*S/2+0.3)
cv2.imwrite(f"{OUT}/frame.png",frame)
np.save(f"{OUT}/win.npy",WIN)
print("layers written; sizes",up.shape[:2])
