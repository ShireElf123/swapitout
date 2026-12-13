import numpy as np
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view

def soften_edges(path,out,ramp=6,floor=200,win=6):
    """Soften machine-cut shadow bottoms. Detects the cut as 'the row after which
    the column stays white', tolerant of a 1-2 row antialias band."""
    a=np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    g=a.mean(axis=2); h,w=g.shape
    prod=g<floor
    prod=sliding_window_view(np.pad(prod,2,mode='edge'),(5,5)).max(axis=(2,3))
    outa=a.copy(); touched=0
    for x in range(w):
        col=g[:,x]
        nz=np.where((col<255)&(~prod[:,x]))[0]
        if not len(nz): continue
        y=int(nz.max())
        # confirm this really is a bottom edge: rows below must be white
        if y+1<h and (g[y+1:min(h,y+3),x]<252).any(): continue
        y0=max(0,y-ramp+1)
        if y0<0 or prod[y0:y+1,x].any(): continue
        seg=outa[y0:y+1,x,:]
        n=seg.shape[0]
        if n<3: continue
        t=np.linspace(0,1,n,dtype=np.float32)
        blend=(t**3*0.6)[:,None]
        outa[y0:y+1,x,:]=seg*(1-blend)+255.0*blend
        touched+=1
    Image.fromarray(np.clip(outa,0,255).astype('uint8')).save(out,'WEBP',lossless=True,method=6)
    return touched
