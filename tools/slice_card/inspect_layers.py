"""inspect_layers: diagnostic sheet + recomposition error for the layers written by slice.py.

    python inspect_layers.py SOURCE.png LAYERS_DIR OUT_SHEET.png
"""
import cv2, numpy as np, sys
if len(sys.argv) != 4:
    sys.exit(__doc__)
SRC_IMG, L, SHEET = sys.argv[1], sys.argv[2], sys.argv[3]
S=2
def load(n): return cv2.imread(f"{L}/{n}.png",cv2.IMREAD_UNCHANGED)
names=["bg","pipes","fig","near","dog","frame"]
lay={n:load(n) for n in names}
H,W=lay["bg"].shape[:2]
def over(base,top,dx=0,dy=0):
    M=np.float32([[1,0,dx],[0,1,dy]])
    t=cv2.warpAffine(top,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
    a=t[:,:,3:4].astype(np.float32)/255
    return (base.astype(np.float32)*(1-a)+t[:,:,:3].astype(np.float32)*a)
# depth factors (back -> front): how many px each layer moves per unit of pointer input
DEPTH={"bg":0.15,"pipes":0.35,"fig":0.65,"near":0.9,"dog":1.0,"frame":0.0}
K=7*S   # max shift in px at 2x for depth 1.0
def comp(px,py):
    base=np.zeros((H,W,3),np.uint8)
    for n in names:
        base=over(base,lay[n],-px*K*DEPTH[n],-py*K*DEPTH[n]).astype(np.uint8)
    return base
orig=cv2.resize(cv2.imread(SRC_IMG),(W,H),interpolation=cv2.INTER_LANCZOS4)
rest=comp(0,0); shifted=comp(1,0.4)
diff=cv2.absdiff(rest,cv2.addWeighted(orig,1.4,cv2.GaussianBlur(orig,(0,0),1.1),-0.4,0))
print("rest vs original: mean abs diff = %.3f (0-255), %% pixels differing >12: %.2f"%(diff.mean(),100*(diff.max(axis=2)>12).mean()))
def on_checker(img):
    c=np.zeros((H,W,3),np.uint8); c[:]=(255,0,255)
    c[(np.add.outer(np.arange(H)//16,np.arange(W)//16)%2)==0]=(40,40,40)
    a=img[:,:,3:4].astype(np.float32)/255 if img.shape[2]==4 else 1
    return (c*(1-a)+img[:,:,:3]*a).astype(np.uint8)
tiles=[orig]+[on_checker(lay[n]) for n in ("fig","dog","near","pipes","bg")]+[rest,shifted]
h=H//2; w=W//2
tiles=[cv2.resize(t,(w,h),interpolation=cv2.INTER_AREA) for t in tiles]
labels=["original","fig","dog","near","pipes","bg(inpainted)","recomposed@rest","shifted(+x,+y)"]
for t,l in zip(tiles,labels): cv2.putText(t,l,(4,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,255),1,cv2.LINE_AA)
row1=np.hstack(tiles[:4]); row2=np.hstack(tiles[4:])
cv2.imwrite(SHEET,np.vstack([row1,row2])); print("sheet",np.vstack([row1,row2]).shape)
