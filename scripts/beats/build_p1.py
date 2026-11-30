import pandas as pd, geopandas as gpd, numpy as np, pickle
SP='data/raw/'
# ---------------- Chicago ----------------
c=pd.read_csv('data/raw/ijzp-q8t2__1_.csv',low_memory=False,dtype={'fbi_code':str})
c['beat_s']=c.beat.astype(int).astype(str); c['dist_s']=c.district.astype('Int64').astype(str)
CAT_C={'Violent':{'01A','02','03','04A','04B'},'Property':{'05','06','07','09'},'Narcotics':{'18'}}
L=pickle.load(open(SP+'annual/full_layers.pkl','rb'))
beats=gpd.read_file(SP+'local/chi.gdb',layer='ChicagoPoliceBeats_Project'); dists=gpd.read_file(SP+'local/chi.gdb',layer='ChicagoPoliceDistricts_Project')
CB=L[('Beat','FDB')][['SOURCE_ID','geometry']].copy()
rp=gpd.GeoDataFrame(geometry=CB.geometry.representative_point(),crs=CB.crs)
CB['unit']=gpd.sjoin(rp,beats[['beat_num','geometry']],how='left',predicate='within').beat_num.astype(str).values
CD=L[('District','FDB')][['SOURCE_ID','geometry']].copy()
dcol=[k for k in dists.columns if 'dist' in k.lower() and 'num' in k.lower()][0]
rp=gpd.GeoDataFrame(geometry=CD.geometry.representative_point(),crs=CD.crs)
CD['unit']=gpd.sjoin(rp,dists[[dcol,'geometry']],how='left',predicate='within')[dcol].astype(int).astype(str).values
def counts_c(field, units):
    out={}
    for cat in ['All','Violent','Property','Narcotics']:
        s=c if cat=='All' else c[c.fbi_code.isin(CAT_C[cat])]
        vc=s.groupby(field).size(); out[cat]=units.map(vc).fillna(0).astype(int).values
    return out
CB_counts=counts_c('beat_s',CB.unit); CD_counts=counts_c('dist_s',CD.unit)
print('Chicago records',len(c),'| beat totals',{k:int(v.sum()) for k,v in CB_counts.items()},'| district',{k:int(v.sum()) for k,v in CD_counts.items()})
print('Chicago beats',len(CB),'districts',len(CD))
# ---------------- Houston ----------------
H='data/raw/Houston_2024_Crime/'
h=pd.read_excel(H+'NIBRSPublicView2024.xlsx'); h['Beat']=h.Beat.astype(str).str.strip(); h['NIBRSClass']=h.NIBRSClass.astype(str).str.strip()
hb=gpd.read_file(H+'COH_POLICE_BEATS/COH_POLICE_BEATS.shp').to_crs(2278)
hb['unit']=hb.Beats.astype(str).str.strip()
CAT_H={'Violent':{'09A','11A','11B','11C','120','13A'},'Property':{'200','220','23A','23B','23C','23D','23E','23F','23G','23H','240'},'Narcotics':{'35A'}}
h=h[h.Beat.isin(set(hb.unit))]
b2d=dict(zip(hb.unit,hb.Division)); h['div']=h.Beat.map(b2d)
HD=hb.dissolve(by='Division').reset_index()[['Division','geometry']].rename(columns={'Division':'unit'})
def counts_h(field, units):
    out={}
    for cat in ['All','Violent','Property','Narcotics']:
        s=h if cat=='All' else h[h.NIBRSClass.isin(CAT_H[cat])]
        vc=s.drop_duplicates(['Incident']).groupby(field).size() if cat=='All' else s.drop_duplicates(['Incident']).groupby(field).size()
        out[cat]=units.map(vc).fillna(0).astype(int).values
    return out
HB_counts=counts_h('Beat',hb.unit); HD_counts=counts_h('div',HD.unit)
print('Houston incidents in beats',h.Incident.nunique(),'| beat totals',{k:int(v.sum()) for k,v in HB_counts.items()},'| divisions',len(HD),{k:int(v.sum()) for k,v in HD_counts.items()})
pickle.dump(dict(Chicago=dict(Beat=(CB,CB_counts),District=(CD,CD_counts)),Houston=dict(Beat=(hb[['unit','geometry']],HB_counts),District=(HD,HD_counts))),open('p1_inputs.pkl','wb'))
