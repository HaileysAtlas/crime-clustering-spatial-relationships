import pickle, numpy as np, pandas as pd, sys, itertools
sys.path.insert(0,'.')
from spstats import moran, generalG
from gistat import weights, gistar, centroids
from scipy.spatial import cKDTree
D=pickle.load(open('p1_inputs.pkl','rb'))
ISA={('Chicago','Beat'):17163.01,('Houston','Beat'):63670.63}
SPECS=['IVD','IVD2','FDB','ZOID','KNN','CE','CEC']
rows=[]; sets={}; thr_tab=[]
for city in D:
    for unit in ['Beat','District']:
        g,cnt=D[city][unit]; XY=centroids(g); d,_=cKDTree(XY).query(XY,5); thr=ISA.get((city,unit), d[:,4].max()); rule="ISA first peak (all crime)" if (city,unit) in ISA else "max 4th-NN"
        thr_tab.append(dict(City=city,Unit=unit,n=len(g),Threshold_ft=round(thr,2),Rule=rule))
        Ws={s:weights(g,s,thr=thr,k=4,zoi='inc') for s in SPECS}
        for cat,x in cnt.items():
            for s in SPECS:
                W=Ws[s]; I,EI,zI,pI=moran(x,W); G,EG,zG,pG=generalG(x,W); z,p,b=gistar(x,W)
                hot=set(np.where(b>=2)[0]); cold=set(np.where(b<=-2)[0]); sets[(city,unit,cat,s)]=hot
                rows.append(dict(City=city,Unit=unit,Crime=cat,Spec=s,n=len(g),Total=int(x.sum()),MoransI=I,Moran_z=zI,Moran_p=pI,GeneralG=G,G_z=zG,G_p=pG,Hot95=len(hot),Cold95=len(cold),Hot_pct=100*len(hot)/len(g)))
R=pd.DataFrame(rows)
# overlap across specifications
ov=[]
for city in D:
    for unit in ['Beat','District']:
        for cat in ['All','Violent','Property','Narcotics']:
            S=[sets[(city,unit,cat,s)] for s in SPECS]; U=set.union(*S); A=set.intersection(*S)
            J=[len(a&b)/len(a|b) if (a|b) else np.nan for a,b in itertools.combinations(S,2)]
            ov.append(dict(City=city,Unit=unit,Crime=cat,Hot_min=min(map(len,S)),Hot_max=max(map(len,S)),Any_spec=len(U),All7=len(A),Mean_Jaccard=np.nanmean(J),Min_Jaccard=np.nanmin(J)))
OV=pd.DataFrame(ov)
# concentration: share of units containing 50% of incidents
con=[]
for city in D:
    for unit in ['Beat','District']:
        g,cnt=D[city][unit]
        for cat,x in cnt.items():
            xs=np.sort(x)[::-1]; cs=np.cumsum(xs)/xs.sum(); k=np.searchsorted(cs,0.5)+1
            con.append(dict(City=city,Unit=unit,Crime=cat,Units=len(x),Units_for_50pct=int(k),Pct_units_50=100*k/len(x),Zero_units=int((x==0).sum())))
CON=pd.DataFrame(con)
pd.set_option('display.width',250)
print(pd.DataFrame(thr_tab).to_string())
print(R[R.Unit=='Beat'].pivot_table(index=['City','Crime'],columns='Spec',values='Hot95')[SPECS].to_string())
print(R[R.Unit=='District'].pivot_table(index=['City','Crime'],columns='Spec',values='Hot95')[SPECS].to_string())
print(R[(R.Unit=='Beat')].pivot_table(index=['City','Crime'],columns='Spec',values='MoransI')[SPECS].round(3).to_string())
print(OV.round(2).to_string()); print(CON.round(1).to_string())
with pd.ExcelWriter('Paper1_Chicago_Houston_2024_Results_ISA.xlsx') as w:
    pd.DataFrame(thr_tab).to_excel(w,'Thresholds',index=False); R.to_excel(w,'Moran_G_GiCounts',index=False); OV.to_excel(w,'Overlap',index=False); CON.to_excel(w,'Concentration',index=False)
pickle.dump(dict(R=R,OV=OV,CON=CON,sets=sets),open('p1_results_ISA.pkl','wb'))
