import pandas as pd, geopandas as gpd, numpy as np, pickle, shapely
r=gpd.read_file('tig/tl_rd22_48201_roads.shp'); r=r[r.MTFCC.isin(['S1200','S1400'])].to_crs(2278)
hb,_=pickle.load(open('../p1_inputs.pkl','rb'))['Houston']['Beat']
city=hb.dissolve().geometry.iloc[0]
r=r[r.intersects(city.buffer(500))]
# split at every intersection (node the network)
u=shapely.node(shapely.union_all(r.geometry.values)) if hasattr(shapely,'node') else None
lines=list(shapely.get_parts(shapely.line_merge(shapely.union_all(r.geometry.values)) if u is None else u))
g=gpd.GeoDataFrame(geometry=lines,crs=2278); g=g[g.length>20].reset_index(drop=True)
key=lambda p:(round(p[0]),round(p[1]))
g['FNODE_ID']=[hash(key(l.coords[0])) for l in g.geometry]; g['TNODE_ID']=[hash(key(l.coords[-1])) for l in g.geometry]
mid=g.geometry.interpolate(0.5,normalized=True)
j=gpd.sjoin(gpd.GeoDataFrame(geometry=mid,crs=2278),hb[['unit','geometry']],predicate='within',how='left'); j=j[~j.index.duplicated()]
g['beat']=j['unit'].values; g=g[g.beat.notna()].reset_index(drop=True)
print('segments',len(g),'median length ft',round(g.length.median(),1))
h=pd.read_excel('data/raw/Houston_2024_Crime/NIBRSPublicView2024.xlsx')
h['Beat']=h.Beat.astype(str).str.strip(); h=h[h.Beat.isin(set(hb.unit))].drop_duplicates('Incident')
print('incidents in beats',len(h)); h=h.dropna(subset=['MapLongitude','MapLatitude']); h=h[(h.MapLongitude<-90)]; print('with coords',len(h))
pts=gpd.GeoDataFrame(h,geometry=gpd.points_from_xy(h.MapLongitude,h.MapLatitude),crs=4326).to_crs(2278)
s=gpd.sjoin_nearest(pts,g[['geometry']],how='left',max_distance=250,distance_col='d'); s=s[~s.index.duplicated()]
print('snapped within 250 ft',s.index_right.notna().sum(),'median dist',round(s.d.median(),1))
s=s[s.index_right.notna()]
g['All']=np.bincount(s.index_right.astype(int),minlength=len(g))
pickle.dump((g,s[['NIBRSClass','index_right','d']]),open('seg_inputs_hou.pkl','wb'))
x=g.All.values; print('zero segs',(x==0).mean().round(3),'mean',x.mean().round(2),'max',x.max())
xs=np.sort(x)[::-1]; cs=np.cumsum(xs)/xs.sum(); print('pct segs for 50%',round(100*(np.searchsorted(cs,.5)+1)/len(x),2))
