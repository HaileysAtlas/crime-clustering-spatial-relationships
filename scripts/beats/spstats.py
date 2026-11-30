import numpy as np, sys

from gistat import weights, gistar, centroids
from scipy.stats import norm
def _rowstd(W):
    W=W.copy(); np.fill_diagonal(W,0); s=W.sum(1,keepdims=True); s[s==0]=1; return W/s
def moran(x,W):
    x=np.asarray(x,float); n=len(x); W=_rowstd(W); z=x-x.mean(); S0=W.sum()
    I=n/S0*(z@W@z)/(z@z); EI=-1/(n-1)
    S1=0.5*((W+W.T)**2).sum(); S2=((W.sum(1)+W.sum(0))**2).sum(); b2=n*(z**4).sum()/((z**2).sum()**2)
    A=n*((n*n-3*n+3)*S1-n*S2+3*S0**2); B=b2*((n*n-n)*S1-2*n*S2+6*S0**2); C=(n-1)*(n-2)*(n-3)*S0**2
    V=(A-B)/C-EI**2; zI=(I-EI)/np.sqrt(V); return I,EI,zI,2*(1-norm.cdf(abs(zI)))
def generalG(x,W):
    x=np.asarray(x,float); n=len(x); W=_rowstd(W)
    num=x@W@x; den=x.sum()**2-(x**2).sum(); G=num/den
    S0=W.sum(); S1=0.5*((W+W.T)**2).sum(); S2=((W.sum(1)+W.sum(0))**2).sum()
    EG=S0/(n*(n-1)); m1,m2,m3,m4=[(x**k).sum() for k in (1,2,3,4)]
    b0=(n*n-3*n+3)*S1-n*S2+3*S0**2; b1=-((n*n-n)*S1-2*n*S2+6*S0**2); b2=-(2*n*S1-(n+3)*S2+6*S0**2)
    b3=4*(n-1)*S1-2*(n+1)*S2+8*S0**2; b4=S1-S2+S0**2
    EG2=(b0*m2**2+b1*m4+b2*m1**2*m2+b3*m1*m3+b4*m1**4)/((m1**2-m2)**2*n*(n-1)*(n-2)*(n-3))
    zG=(G-EG)/np.sqrt(EG2-EG**2); return G,EG,zG,2*(1-norm.cdf(abs(zG)))
