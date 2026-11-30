import pickle, numpy as np, pandas as pd, itertools
O=pickle.load(open('seg_full_results.pkl','rb')); bins=pickle.load(open('../p1_gi_bins_ISA.pkl','rb')); INP=pickle.load(open('../p1_inputs.pkl','rb'))
SPECS=['IVD','IVD2','FDB','ZOID','KNN','NET']; CATS=['All','Violent','Property','Narcotics']; rows=[]
for city in ['Chicago','Houston']:
    R=O[city]; beats,_=INP[city]['Beat']; idf='SOURCE_ID' if city=='Chicago' else 'unit'
    for c in CATS:
        x=R['X'][c]; S={s:set(np.where(R['res'][(c,s)][2]>=2)[0]) for s in SPECS}
        J=[len(a&b)/len(a|b) for a,b in itertools.combinations(S.values(),2) if a|b]
        xs=np.sort(x)[::-1]; cs=np.cumsum(xs)/xs.sum()
        hb=set(beats[idf].values[np.asarray(bins[(city,'FDB',c)])>=2]); inhb=np.isin(R['beat'],list(hb))
        row=dict(City=city,Crime=c,Segments=R['n'],Incidents=int(x.sum()),Zero_pct=round(100*(x==0).mean(),1),Pct_segs_50=round(100*(np.searchsorted(cs,.5)+1)/len(x),2))
        for s in SPECS: row[s]=len(S[s])
        row.update(Hot_min=min(map(len,S.values())),Hot_max=max(map(len,S.values())),Any=len(set.union(*S.values())),All6=len(set.intersection(*S.values())),
                   Mean_J=round(np.mean(J),2),Min_J=round(min(J),2),Max_J=round(max(J),2),
                   FDB_hot_zero_incidents=int((x[list(S['FDB'])]==0).sum()),
                   NET_outside_beat_FDB_pct=round(100*np.mean([not inhb[i] for i in S['NET']]),1) if S['NET'] else np.nan,
                   Beat_FDB_hot_beats=len(hb),Segs_in_beat_hot_pct=round(100*inhb.mean(),1),
                   FDR_hot_FDB=int(((R['res'][(c,'FDB')][3]<.05)&(R['res'][(c,'FDB')][0]>0)).sum()),
                   Cold95_FDB=int((R['res'][(c,'FDB')][2]<=-2).sum()), Cold95_NET=int((R['res'][(c,'NET')][2]<=-2).sum()))
        rows.append(row)
T=pd.DataFrame(rows); pd.set_option('display.width',300); print(T.to_string(index=False))
isa=pd.DataFrame([dict(City=k,Band=i+1,Distance_ft=round(t,1),MoransI=round(I,4),z=round(z,2)) for k in O for i,(t,I,z) in enumerate(O[k]['isa'])])
with pd.ExcelWriter('Paper1_StreetSegments_Results_2024.xlsx') as w:
    T.to_excel(w,'Summary',index=False); isa.to_excel(w,'ISA',index=False)
    pd.DataFrame([dict(City=k,Threshold_ft=round(O[k]['thr'],2),Threshold_m=round(O[k]['thr']*0.3048,1),Outliers=O[k]['nb']['_outliers'],**{f'Neighbors_{s}':round(v,1) for s,v in O[k]['nb'].items() if s!='_outliers'}) for k in O]).to_excel(w,'Settings',index=False)
