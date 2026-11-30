import pandas as pd, geopandas as gpd, numpy as np, pickle
from shapely import wkt
t=pd.read_csv('data/raw/transportation_20240930.csv',dtype={'CLASS':str,'STATUS':str})
t=t[t.CLASS.isin(['2','3','4','5'])&(t.STATUS=='N')].copy()
g=gpd.GeoDataFrame(t[['FNODE_ID','TNODE_ID','TRANS_ID','PRE_DIR','STREET_NAM','STREET_TYP','CLASS','L_F_ADD','L_T_ADD','R_F_ADD','R_T_ADD']],geometry=t.the_geom.map(wkt.loads),crs=4326).to_crs(6455)
# keep segments inside Chicago beats
beats,_=pickle.load(open('../p1_inputs.pkl','rb'))['Chicago']['Beat']
mid=g.geometry.interpolate(0.5,normalized=True)
j=gpd.sjoin(gpd.GeoDataFrame(geometry=mid,crs=6455),beats[['SOURCE_ID','geometry']],predicate='within',how='left')
j=j[~j.index.duplicated()]
g['beat']=j['SOURCE_ID'].values; g=g[g.beat.notna()].reset_index(drop=True)
print('segments',len(g), 'median length ft', round(g.length.median(),1))
c=pd.read_csv('data/raw/ijzp-q8t2__1_.csv',usecols=['date','primary_type','fbi_code','x_coordinate','y_coordinate','beat'],low_memory=False,dtype={'fbi_code':str})
c=c[c.date.str[:4]=='2024']; print('2024 incidents',len(c)); c=c.dropna(subset=['x_coordinate']); c=c[c.x_coordinate>0]; print('with coords',len(c))
pts=gpd.GeoDataFrame(c,geometry=gpd.points_from_xy(c.x_coordinate,c.y_coordinate),crs=3435).to_crs(6455)
s=gpd.sjoin_nearest(pts,g[['geometry']],how='left',max_distance=250,distance_col='d')
s=s[~s.index.duplicated()]
print('snapped within 250 ft',s.index_right.notna().sum(), 'median dist',round(s.d.median(),1))
s=s[s.index_right.notna()]
g['All']=np.bincount(s.index_right.astype(int),minlength=len(g))
pickle.dump((g,s[['primary_type','fbi_code','index_right','d']]),open('seg_inputs.pkl','wb'))
x=g.All.values; print('zero segs',(x==0).mean().round(3),'mean',x.mean().round(2),'max',x.max())
xs=np.sort(x)[::-1]; cs=np.cumsum(xs)/xs.sum(); print('pct segs for 50%',round(100*(np.searchsorted(cs,.5)+1)/len(x),2))
