import pickle, numpy as np, geopandas as gpd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, FancyArrow
from scipy.stats import norm
plt.rcParams['font.family']='DejaVu Serif'
import sys
CITY=sys.argv[1] if len(sys.argv)>1 else 'Chicago'; SUF='' if CITY=='Chicago' else '_hou'; EPSG=6455 if CITY=='Chicago' else 2278
g,s=pickle.load(open(f'seg_inputs{SUF}.pkl','rb')); O=pickle.load(open('seg_full_results.pkl','rb'))[CITY]; THR=O['thr']
beats,_=pickle.load(open('../p1_inputs.pkl','rb'))[CITY]['Beat']
bins=pickle.load(open('../p1_gi_bins_ISA.pkl','rb'))
hotFDB=beats[np.asarray(bins[(CITY,'FDB','All')])>=2]
GC={-3:'#4575B5',-2:'#849EBA',-1:'#C0CCBE',0:'#D4D4D4',1:'#FAB984',2:'#ED7551',3:'#D62F27'}
def binz(z):
    p=2*(1-norm.cdf(np.abs(z))); return (np.where(p<.01,3,np.where(p<.05,2,np.where(p<.10,1,0)))*np.sign(z)).astype(int)
# window: centered on the beat with the most network-contiguity hot segments
from shapely.geometry import Point
CEN={'Chicago':(-87.6875,41.8755)}
c=gpd.GeoSeries([Point(*CEN.get(CITY,(0,0)))],crs=4326).to_crs(EPSG).iloc[0] if CITY in CEN else Point(*[float(v) for v in sys.argv[2:4]]); HW=9000; top='NearWest'
city=beats.dissolve()
x0,x1,y0,y1=c.x-HW,c.x+HW,c.y-HW,c.y+HW
win=g.cx[x0:x1,y0:y1].copy(); bw=beats.cx[x0:x1,y0:y1]; hw=hotFDB.dissolve().cx[x0:x1,y0:y1]
P=[('a','Recorded incidents per segment, 2024',None),('b','Network contiguity','NET'),('c','K-nearest neighbors (k = 4)','KNN'),('d',f'Fixed distance band ({THR:,.0f} ft / {THR*0.3048:,.0f} m)','FDB')]
fig,axs=plt.subplots(2,2,figsize=(10,10.6)); axs=axs.ravel()
for ax,(lt,title,key) in zip(axs,P):
    ax.set_facecolor('#BFE3F5' if CITY=='Chicago' else '#E3E3E3'); city.plot(ax=ax,color='#F7F7F7',zorder=1)
    if key is None:
        x=win.All.values; br=[0,1,5,10,25,50,1e9]; cols=['#E6E6E6','#FDD49E','#FDBB84','#FC8D59','#E34A33','#B30000']; lw=[0.4,0.6,0.9,1.3,1.8,2.4]
        k=np.digitize(x,br[1:-1],right=False)
        for i in range(6): win[k==i].plot(ax=ax,color=cols[i],linewidth=lw[i],zorder=3+i)
        ents=[Line2D([],[],color=cols[i],lw=lw[i]+0.6,label=l) for i,l in enumerate(['0','1–4','5–9','10–24','25–49','50 or more'])]
        INC=ents
    else:
        b=O['res'][('All',key)][2][win.index.values]
        for v in [0,-1,-2,-3,1,2,3]:
            sub=win[b==v]
            if len(sub): sub.plot(ax=ax,color=GC[v],linewidth=0.5 if v==0 else 1.6,zorder=3 if v==0 else 5)
        n95=int((O['res'][('All',key)][2]>=2).sum()); title=f'{title}\nCitywide 95% hot segments: {n95:,}'
    bw.boundary.plot(ax=ax,color='#7A7A7A',linewidth=0.6,zorder=8)
    hw.boundary.plot(ax=ax,color='black',linewidth=1.6,linestyle=(0,(4,2)),zorder=9)
    ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel(''); ax.set_aspect('equal')
    ax.set_title(f'({lt}) {title}',fontsize=10.5,loc='left')
    for sp_ in ax.spines.values(): sp_.set_edgecolor('#7F7F7F')
# scale + north in panel a (bottom right)
ax=axs[0]; L=5280; sx=x1-1500-L; sy=y0+1300
ax.add_patch(Rectangle((sx-500,y0+400),L+1500,2300,fc='white',ec='#404040',lw=0.7,zorder=19))
ax.plot([sx,sx+L],[sy,sy],color='k',lw=2,zorder=20); ax.text(sx+L/2,sy+250,'1 mile (1,609 m)',ha='center',fontsize=7.5,zorder=20)
ax.annotate('',xy=(sx+L+600,sy+1100),xytext=(sx+L+600,sy-300),arrowprops=dict(arrowstyle='-|>',color='k',lw=1.2),zorder=20)
ax.text(sx+L+600,sy+1250,'N',ha='center',fontsize=8,zorder=20)
# locator inset
ins=axs[0].inset_axes([0.76,0.70,0.22,0.28]); beats.dissolve().plot(ax=ins,color='#EDEDED',edgecolor='#606060',lw=0.4)
ins.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fill=False,ec='red',lw=1.2)); ins.set_xticks([]); ins.set_yticks([]); ins.set_xlabel(''); ins.set_ylabel(''); ins.set_facecolor('#BFE3F5' if CITY=='Chicago' else 'white')
lab={3:'Hot spot, 99% confidence',2:'Hot spot, 95% confidence',1:'Hot spot, 90% confidence',0:'Not significant',-1:'Cold spot, 90% confidence',-2:'Cold spot, 95% confidence',-3:'Cold spot, 99% confidence'}
ents=[Line2D([],[],color=GC[v],lw=2.5,label=lab[v]) for v in [3,2,1,0,-1,-2,-3]]+[Line2D([],[],color='#7A7A7A',lw=0.8,label='Police Beat boundary'),Line2D([],[],color='black',lw=1.6,ls=(0,(4,2)),label='Beat hot spot (Gi*, fixed distance band,\n'+{'Chicago':'17,163 ft / 5,231 m','Houston':'63,671 ft / 19,407 m'}[CITY]+'; all crime)')]
fig.legend(handles=INC,title='Recorded incidents per\nsegment (all crime, 2024)',loc='lower left',bbox_to_anchor=(0.02,0.005),ncol=2,fontsize=8.5,title_fontsize=9,frameon=True,fancybox=False,edgecolor='#404040')
fig.legend(handles=ents,title='Getis-Ord Gi* by street segment, all crime, annual window, 2024',loc='lower right',bbox_to_anchor=(0.99,0.005),ncol=2,fontsize=8.5,title_fontsize=9,frameon=True,fancybox=False,edgecolor='#404040')
plt.subplots_adjust(left=0.02,right=0.98,top=0.96,bottom=0.15,wspace=0.04,hspace=0.12)
fig.savefig(f'Fig_{CITY}_StreetSegments_Gi_2024.png',dpi=250)
print(top,len(win),len(hw))
