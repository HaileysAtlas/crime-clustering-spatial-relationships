# Street-segment Gi* for Paper 1: six relationships x four categories x two cities (2024)
import pickle, numpy as np, pandas as pd, itertools, scipy.sparse as sp, sys
from scipy.spatial import cKDTree
from scipy.stats import norm
CAT_C={'Violent':{'01A','02','03','04A','04B'},'Property':{'05','06','07','09'},'Narcotics':{'18'}}
CAT_H={'Violent':{'09A','11A','11B','11C','120','13A'},'Property':{'200','220','23A','23B','23C','23D','23E','23F','23G','23H','240'},'Narcotics':{'35A'}}
SPECS=['IVD','IVD2','FDB','ZOID','KNN','NET']
def gi_stats(x,Wx,sw,s2):
    n=len(x); xb=x.mean(); S=np.sqrt((x**2).mean()-xb**2)
    z=(Wx-xb*sw)/(S*np.sqrt((n*s2-sw**2)/(n-1))); p=2*(1-norm.cdf(np.abs(z)))
    b=(np.where(p<.01,3,np.where(p<.05,2,np.where(p<.10,1,0)))*np.sign(z)).astype(int); return z,p,b
def bh(p):
    n=len(p); o=np.argsort(p); q=p[o]*n/np.arange(1,n+1); q=np.minimum.accumulate(q[::-1])[::-1]; out=np.empty(n); out[o]=np.minimum(q,1); return out
def run(city):
    f='seg_inputs.pkl' if city=='Chicago' else 'seg_inputs_hou.pkl'; g,s=pickle.load(open(f,'rb')); n=len(g)
    fld,CAT=('fbi_code',CAT_C) if city=='Chicago' else ('NIBRSClass',CAT_H)
    X={'All':g.All.values.astype(float)}
    for c,codes in CAT.items(): X[c]=np.bincount(s[s[fld].astype(str).str.strip().isin(codes)].index_right.astype(int),minlength=n).astype(float)
    m=g.geometry.centroid; XY=np.c_[m.x,m.y]; T=cKDTree(XY)  # true centroids, as ArcGIS uses for line features
    dk,_=T.query(XY,31); thr=THR_OVERRIDE.get(city,dk[:,30].mean())   # OHSA fallback rule: mean distance to the 30th nearest neighbor
    # sparse weights (diagonal = 1, as in ArcGIS Gi*)
    def fin(W): W=W.tolil(); W.setdiag(1.0); return W.tocsr()
    D=T.sparse_distance_matrix(T,thr,output_type='coo_matrix'); k=D.row!=D.col; R,C,dd=D.row[k],D.col[k],D.data[k]
    W={'FDB':fin(sp.csr_matrix((np.ones(len(R)),(R,C)),shape=(n,n))),'IVD':fin(sp.csr_matrix((1/np.maximum(dd,1),(R,C)),shape=(n,n))),'IVD2':fin(sp.csr_matrix((1/np.maximum(dd,1)**2,(R,C)),shape=(n,n)))}
    _,o=T.query(XY,5); W['KNN']=fin(sp.csr_matrix((np.ones(n*4),(np.repeat(np.arange(n),4),o[:,1:].ravel())),shape=(n,n)))
    nodes=pd.concat([pd.DataFrame({'i':range(n),'nd':g.FNODE_ID.values}),pd.DataFrame({'i':range(n),'nd':g.TNODE_ID.values})])
    pr=nodes.merge(nodes,on='nd'); pr=pr[pr.i_x!=pr.i_y].drop_duplicates(['i_x','i_y'])
    W['NET']=fin(sp.csr_matrix((np.ones(len(pr)),(pr.i_x,pr.i_y)),shape=(n,n)))
    stats={}
    for k_,Wk in W.items():
        Wx={c:Wk@x for c,x in X.items()}; stats[k_]=(Wx,np.asarray(Wk.sum(1)).ravel(),np.asarray(Wk.multiply(Wk).sum(1)).ravel())
    # zone of indifference (all pairs), blockwise: weight 1 within thr, 1/(d - thr + 1) beyond
    Wx={c:np.zeros(n) for c in X}; sw=np.zeros(n); s2=np.zeros(n)
    for a in range(0,n,400):
        B=np.sqrt(((XY[a:a+400,None,:]-XY[None,:,:])**2).sum(-1)); Wb=np.where(B<=thr,1.0,1/(B-thr+1))
        sw[a:a+400]=Wb.sum(1); s2[a:a+400]=(Wb**2).sum(1)
        for c,x in X.items(): Wx[c][a:a+400]=Wb@x
    stats['ZOID']=(Wx,sw,s2)
    nb={k_:float(np.diff(W[k_].indptr).mean()-1) for k_ in W}
    res={}
    for c,x in X.items():
        for k_ in SPECS:
            Wx,sw,s2=stats[k_]; z,p,b=gi_stats(x,Wx[c],sw,s2); res[(c,k_)]=(z,p,b,bh(p))
    # incremental spatial autocorrelation, OHSA style: drop locational outliers, start = max NN distance, increment = mean NN distance, 10 bands
    sys.path.insert(0,'.'); from seg_isa import moran_sp
    d1,_=T.query(XY,2); nn=d1[:,1]; keep=nn<=nn.mean()+3*nn.std(); XY2=XY[keep]; T2=cKDTree(XY2); d2,_=T2.query(XY2,2)
    st,inc=d2[:,1].max(),d2[:,1].mean(); isa=[]
    for b_ in range(10):
        t=st+b_*inc; D=T2.sparse_distance_matrix(T2,t,output_type='coo_matrix')
        Wd=sp.csr_matrix((np.ones(len(D.data)),(D.row,D.col)),shape=(keep.sum(),)*2); I,zI=moran_sp(X['All'][keep],Wd); isa.append((t,I,zI)); del D,Wd
    nb['_outliers']=int((~keep).sum())
    return g,X,thr,nb,res,isa
THR_OVERRIDE={'Houston':1725.3407778701735}
OUT=pickle.load(open('seg_full_results.pkl','rb')) if len(sys.argv)>1 else {}
for city in (sys.argv[1:] or ['Chicago','Houston']):
    g,X,thr,nb,res,isa=run(city); print(city,'ISA',[(round(t),round(z,1)) for t,I,z in isa]); OUT[city]=dict(isa=isa,thr=thr,nb=nb,res=res,X={k:v.astype(int) for k,v in X.items()},beat=g.beat.values,n=len(g))
    print(city,'n',len(g),'threshold ft',round(thr,1),'neighbors',{k:round(v,1) for k,v in nb.items()})
pickle.dump(OUT,open('seg_full_results.pkl','wb'))
