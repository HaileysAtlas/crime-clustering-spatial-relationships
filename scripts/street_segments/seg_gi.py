import pickle, numpy as np, pandas as pd, itertools, scipy.sparse as sp
from scipy.spatial import cKDTree
from scipy.stats import norm
import sys
CITY=sys.argv[1] if len(sys.argv)>1 else 'Chicago'; SUF='' if CITY=='Chicago' else '_hou'; IDF='SOURCE_ID' if CITY=='Chicago' else 'unit'
g,s=pickle.load(open(f'seg_inputs{SUF}.pkl','rb')); n=len(g)
m=g.geometry.interpolate(0.5,normalized=True); XY=np.c_[m.x,m.y]; T=cKDTree(XY)
def fin(W):
    W=W.tolil(); W.setdiag(1.0); return W.tocsr()
def cont():
    nodes=pd.concat([pd.DataFrame({'i':range(n),'nd':g.FNODE_ID}),pd.DataFrame({'i':range(n),'nd':g.TNODE_ID})])
    p=nodes.merge(nodes,on='nd'); p=p[p.i_x!=p.i_y].drop_duplicates(['i_x','i_y'])
    return fin(sp.csr_matrix((np.ones(len(p)),(p.i_x,p.i_y)),shape=(n,n)))
def knn(k):
    d,o=T.query(XY,k+1); r=np.repeat(np.arange(n),k); return fin(sp.csr_matrix((np.ones(n*k),(r,o[:,1:].ravel())),shape=(n,n)))
def fdb(th,p=0):
    D=T.sparse_distance_matrix(T,th,output_type='coo_matrix'); keep=D.row!=D.col
    v=np.ones(keep.sum()) if p==0 else 1/np.maximum(D.data[keep],1)**p
    return fin(sp.csr_matrix((v,(D.row[keep],D.col[keep])),shape=(n,n)))
def gistar(x,W):
    x=x.astype(float); xb=x.mean(); S=np.sqrt((x**2).mean()-xb**2)
    sw=np.asarray(W.sum(1)).ravel(); s2=np.asarray(W.multiply(W).sum(1)).ravel()
    z=(W@x-xb*sw)/(S*np.sqrt((n*s2-sw**2)/(n-1))); p=2*(1-norm.cdf(np.abs(z))); return z,p
SP={'Network contiguity':cont(),'K-nearest (k = 4)':knn(4),'Fixed band 660 ft':fdb(660),'Fixed band 1,320 ft':fdb(1320),'Inverse distance 1,320 ft':fdb(1320,1)}
x=g.All.values; rows=[]; HOT={}; Z={}
for nm,W in SP.items():
    z,p=gistar(x,W); Z[nm]=z
    # BH FDR
    o=np.argsort(p); q=p[o]*n/np.arange(1,n+1); q=np.minimum.accumulate(q[::-1])[::-1]; pf=np.empty(n); pf[o]=q
    hot=set(np.where((p<.05)&(z>0))[0]); hotf=set(np.where((pf<.05)&(z>0))[0]); HOT[nm]=hot
    nb=np.diff(W.indptr)-1
    rows.append(dict(Spec=nm,Mean_neighbors=round(nb.mean(),1),Hot95=len(hot),Hot95_pct=round(100*len(hot)/n,2),Cold95=int(((p<.05)&(z<0)).sum()),Hot95_FDR=len(hotf),
                     Crime_share_pct=round(100*x[list(hot)].sum()/x.sum(),1),Hot_with_0_incidents=int((x[list(hot)]==0).sum())))
R=pd.DataFrame(rows); print(R.to_string(index=False))
names=list(SP); S=[HOT[k] for k in names]
J=pd.DataFrame([[len(a&b)/len(a|b) for b in S] for a in S],index=names,columns=names).round(2); print(J)
print('any',len(set.union(*S)),'all',len(set.intersection(*S)))
# relation to beat hot spots (FDB beats, all crime)
bins=pickle.load(open('../p1_gi_bins_ISA.pkl','rb'))
beats,_=pickle.load(open('../p1_inputs.pkl','rb'))[CITY]['Beat']
bb={}
for spec in ['IVD','KNN','FDB','CEC']:
    b=np.asarray(bins[(CITY,spec,'All')]); hotbeats=set(beats[IDF].values[b>=2])
    inb=g.beat.isin(hotbeats).values
    bb[spec]=dict(beats=len(hotbeats),segs_in=int(inb.sum()),pct_segs_in_hotbeats_that_are_hot_seg_FDB1320=round(100*len(HOT['Fixed band 1,320 ft']&set(np.where(inb)[0]))/max(inb.sum(),1),1),
                 pct_hotseg_contig_outside=round(100*len(HOT['Network contiguity']-set(np.where(inb)[0]))/len(HOT['Network contiguity']),1))
pd.set_option('display.width',250); print(J.to_string()); print(pd.DataFrame(bb).T.to_string())
pickle.dump(dict(R=R,J=J,HOT=HOT,Z=Z,bb=bb),open(f'seg_results{SUF}.pkl','wb'))
with pd.ExcelWriter(f'Paper1_StreetSegment_Example_{CITY}_2024.xlsx') as w:
    R.to_excel(w,'Specifications',index=False); J.to_excel(w,'Jaccard'); pd.DataFrame(bb).T.to_excel(w,'Beat_vs_Segment')
