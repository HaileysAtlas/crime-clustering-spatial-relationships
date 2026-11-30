# Incremental Spatial Autocorrelation (as in ArcGIS Pro defaults): FDB, row-standardized Moran's I,
# start = distance giving every feature >=1 neighbor, increment = mean nearest-neighbor distance, 10 bands; first peak of z.
import pickle, numpy as np, pandas as pd, sys
sys.path.insert(0,'.')
from spstats import moran
from gistat import centroids
from scipy.spatial import cKDTree
D=pickle.load(open('p1_inputs.pkl','rb')); rows=[]; peaks=[]
for city in D:
  for unit in ['Beat','District']:
    g,cnt=D[city][unit]; XY=centroids(g); d,_=cKDTree(XY).query(XY,2); start=d[:,1].max(); inc=d[:,1].mean()
    DM=np.sqrt(((XY[:,None]-XY[None])**2).sum(-1))
    for cat,x in cnt.items():
      zs=[]
      for b in range(10):
        t=start+b*inc; W=(DM<=t).astype(float); I,EI,z,p=moran(x,W); zs.append(z)
        rows.append(dict(City=city,Unit=unit,Crime=cat,Band=b+1,Distance_ft=t,MoransI=I,z=z,p=p))
      pk=[i for i in range(1,9) if zs[i]>zs[i-1] and zs[i]>=zs[i+1]]
      fp=pk[0] if pk else None; mx=int(np.argmax(zs))
      peaks.append(dict(City=city,Unit=unit,Crime=cat,Start_ft=start,Increment_ft=inc,First_peak_ft=start+fp*inc if fp is not None else np.nan,
                        First_peak_z=zs[fp] if fp is not None else np.nan,Max_z_ft=start+mx*inc,Max_z=zs[mx]))
P=pd.DataFrame(peaks); pd.set_option('display.width',250); print(P.round(2).to_string())
with pd.ExcelWriter('Paper1_ISA_2024.xlsx') as w: P.to_excel(w,'Peaks',index=False); pd.DataFrame(rows).to_excel(w,'All_bands',index=False)
