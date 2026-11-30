import pickle, numpy as np, pandas as pd, geopandas as gpd, os
O=pickle.load(open('seg_full_results.pkl','rb')); os.makedirs('export',exist_ok=True)
CATS=['All','Violent','Property','Narcotics']; SPECS=['IVD','IVD2','FDB','ZOID','KNN','NET']
summ=[]; settings=[]
for city,f in [('Chicago','seg_inputs.pkl'),('Houston','seg_inputs_hou.pkl')]:
    g,_=pickle.load(open(f,'rb')); R=O[city]; X=R['X']
    out=gpd.GeoDataFrame({'SEG_ID':np.arange(len(g)),'BEAT':g.beat.astype(str).values,'ALL_C':X['All'],'VIOL_C':X['Violent'],'PROP_C':X['Property'],'NARC_C':X['Narcotics']},geometry=g.geometry.values,crs=g.crs)
    out.to_file(f'export/Paper1_Segments_{city}_2024.shp')
    n=len(g); nodes=pd.concat([pd.DataFrame({'i':range(n),'nd':g.FNODE_ID.values}),pd.DataFrame({'i':range(n),'nd':g.TNODE_ID.values})])
    pr=nodes.merge(nodes,on='nd'); pr=pr[pr.i_x!=pr.i_y].drop_duplicates(['i_x','i_y'])
    pd.DataFrame({'SEG_ID':pr.i_x.values,'NID':pr.i_y.values,'WEIGHT':1}).to_csv(f'export/Paper1_Segments_{city}_NetworkNeighbors.csv',index=False)
    B=pd.DataFrame({'SEG_ID':np.arange(n)})
    for c in CATS:
        for s in SPECS:
            z,p,b,pf=R['res'][(c,s)]; B[f'{c[:4]}_{s}']=b
            summ.append(dict(City=city,Crime=c,Spec=s,Hot95=int((b>=2).sum()),Cold95=int((b<=-2).sum()),Hot95_FDR=int(((pf<.05)&(z>0)).sum()),Cold95_FDR=int(((pf<.05)&(z<0)).sum())))
    B.to_csv(f'export/Paper1_Segments_{city}_PythonBins.csv',index=False)
    settings.append(dict(City=city,Segments=n,Threshold_ft=round(R['thr'],2),Outliers=R['nb']['_outliers']))
pd.DataFrame(summ).to_csv('export/Paper1_Segments_Python_Summary.csv',index=False)
pd.DataFrame(settings).to_csv('export/Paper1_Segments_Settings.csv',index=False)
print(pd.DataFrame(settings)); print(pd.DataFrame(summ).pivot_table(index=['City','Crime'],columns='Spec',values='Hot95')[SPECS])
