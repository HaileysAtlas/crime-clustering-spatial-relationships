import numpy as np, geopandas as gpd
from scipy.stats import norm
from scipy.spatial import cKDTree
def centroids(g):
    if g.geom_type.iloc[0]=='Point': return np.c_[g.geometry.x,g.geometry.y]
    c=g.geometry.centroid; return np.c_[c.x,c.y]
def weights(g,spec,thr=None,k=None,zoi='ratio'):
    XY=centroids(g); n=len(g)
    D=np.sqrt(((XY[:,None,:]-XY[None,:,:])**2).sum(-1))
    if spec=='FDB': W=(D<=thr).astype(float)
    elif spec in('IVD','IVD2'):
        p=1 if spec=='IVD' else 2
        with np.errstate(divide='ignore'): W=np.where(D<=thr, 1/np.maximum(D,1)**p, 0.0)
    elif spec=='ZOID':
        with np.errstate(divide='ignore'):
            W=np.where(D<=thr,1.0,(thr/D) if zoi=='ratio' else 1/(D-thr+1))
    elif spec=='KNN':
        W=np.zeros((n,n)); o=np.argsort(D,1)[:,1:k+1]
        for i in range(n): W[i,o[i]]=1
    elif spec in('CE','CEC'):
        W=np.zeros((n,n)); geo=g.geometry.values; sidx=g.sindex
        for i in range(n):
            for j in sidx.query(geo[i].buffer(1)):
                if j==i: continue
                inter=geo[i].intersection(geo[j])
                if inter.is_empty: 
                    if spec=='CEC' and geo[i].distance(geo[j])<1e-6: W[i,j]=1
                    continue
                if spec=='CEC' or inter.length>0: W[i,j]=1
    np.fill_diagonal(W,1.0)
    return W
def gistar(x,W):
    x=np.asarray(x,float); n=len(x); xb=x.mean(); S=np.sqrt((x**2).mean()-xb**2)
    sw=W.sum(1); num=W@x-xb*sw; den=S*np.sqrt((n*(W**2).sum(1)-sw**2)/(n-1))
    z=num/den; p=2*(1-norm.cdf(np.abs(z)))
    b=np.where(p<.01,3,np.where(p<.05,2,np.where(p<.10,1,0)))*np.sign(z)
    return z,p,b.astype(int)
