import pickle, numpy as np, scipy.sparse as sp, sys
from scipy.spatial import cKDTree
from scipy.stats import norm
def moran_sp(x,W):
    W=W.tolil(); W.setdiag(0); W=W.tocsr(); W.eliminate_zeros()
    rs=np.asarray(W.sum(1)).ravel(); rs[rs==0]=1; W=sp.diags(1/rs)@W
    n=len(x); z=x-x.mean(); S0=W.sum(); I=n/S0*(z@(W@z))/(z@z); EI=-1/(n-1)
    WW=W+W.T; S1=0.5*WW.multiply(WW).sum(); S2=((np.asarray(W.sum(1)).ravel()+np.asarray(W.sum(0)).ravel())**2).sum()
    b2=n*(z**4).sum()/((z**2).sum()**2)
    A=n*((n*n-3*n+3)*S1-n*S2+3*S0**2); B=b2*((n*n-n)*S1-2*n*S2+6*S0**2); C=(n-1)*(n-2)*(n-3)*S0**2
    return I,(I-EI)/np.sqrt((A-B)/C-EI**2)
