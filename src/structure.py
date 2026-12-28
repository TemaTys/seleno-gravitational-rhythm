"""Question-specific descriptive decomposition. Nothing here changes the six external checks."""
from model import *
from contour1 import REG,eligible,family_data,covariates,COHORTS,PRIMARY,fitset
SPLIT={'H7_CONTINUOUS':([2,3,13,4],None),'H7_GAP':([13],None),'H7_minus_A':([2,3,4],[13]),
 'PHASE_S_Q':([2,8],[5,11]),'PRE_S_Q':([1,7],[4,10]),'POST_S_Q':([3,9],[6,12]),
 'W4_vs_W10':([4],[10]),'W3_vs_W9':([3],[9]),'D_minus_B':([16],[14]),
 'W10_12_minus_W4_6':([10,11,12],[4,5,6]),'W2_minus_W8':([2],[8]),'W5_minus_W11':([5],[11]),
 'NEW3':([1,2,3],None),'FULL3':([7,8,9],None)}
BASE=['H6','H7','H8','H2c','BQ','BQ3','PRE_Q','WAVE_SCALE','ABS_DDF']
def run():
    store={};early={};noise=[];era_rows=[]
    for db,m in REG.items():
        t=frame(db); y=family_data(db,t); cols=[k for k in y if eligible(db,k)]
        ii=t.index[t.use.eq(1)];y=y.loc[ii,cols];c=cal(m['tz']).loc[ii];s=c.state.values
        d=Design(ii,**covariates(m,'full'))
        if len(cols)==0:continue
        def storeit(mod,d,y,fit):
            for k in fit:
                for h,f in enumerate(y.columns):
                    a=elem(fit,k,h,d,y.iloc[:,h].sum())
                    if np.isfinite(a['b']):store.setdefault((mod,f,k),{})[db]=a
        extra={}
        for key,(a,b) in SPLIT.items():
            x1=np.isin(s,a).astype(float)
            extra[key]=(x1[:,None],[1]) if b is None else (np.column_stack((x1,np.isin(s,b))),[1,-1])
        defs=list(extra)+['TAIL_A','TAIL_B','TAIL_C','TAIL_D']
        storeit('detail',d,y,d.regress(y,defs,extra=extra))
        # Range-driven amplitude: one SD in distance^-3, centred before interactions.
        strength=scale((384400./c.R.values)**3)
        assert abs(strength.std()-1)<1e-8
        for k in ['H8','H6','BQ','PRE_Q']:
            a,h=d.features(k)
            x=np.column_stack([strength,a,a*strength[:,None]])
            extra[k]=(x,np.r_[np.zeros(1+len(h)),h])
        storeit('distance_delta',d,y,d.regress(y,['H8','H6','BQ','PRE_Q'],extra=extra))
        # Winsorization is a sensitivity analysis; it never defines the main sample.
        gg=y.groupby(ii.year)
        w=y.clip(lower=gg.transform('quantile',q=.005),upper=gg.transform('quantile',q=.995),axis=0)
        storeit('winsor_0.5pct',d,w,d.regress(w,BASE))
        if m['collection']!='external' and m['weather']:
            d0=Design(ii,**covariates(m,'drymodel'))
            a=d.demean(y.to_numpy(dtype=float));b=d0.remove(y.values);e=d.remove(y.values)
            for j,f in enumerate(cols):
                noise.append(dict(db=db,series=f,paired_sd=a[:,j].std(),calendar_sd=b[:,j].std(),full_sd=e[:,j].std(),
                     paired_resid_ratio=e[:,j].std()/a[:,j].std(),weather_ratio=e[:,j].std()/b[:,j].std(),calendar_df=d0.df,full_df=d.df))
        # Smooth synodic and semisynodic functions of time since successive actual new moons.
        dp=Design(ii,**covariates(m,'full'),add=d.E[['P23c','P23s','c2','s2']].values)
        storeit('after_smooth',dp,y,dp.regress(y,BASE))
        near=pd.get_dummies(c.off,dtype='float64').values
        dg=Design(ii,**covariates(m,'full'),add=near)
        storeit('given_phase_offset',dg,y,dg.regress(y,['BQ','BQ3','WAVE_SCALE','ABS_DDF']))
        # Use the same databases and fixed harmonic counts for comparisons across disjoint epochs.
        m0=ii<'2020-03-01';m1=ii>='2021-07-01'
        if m0.sum()>=700 and m1.sum()>=700:
            pre=fitset(db,y,ii[m0],BASE);post=fitset(db,y,ii[m1],BASE)
            for key in pre.keys()&post.keys():early.setdefault(key,{})[db]=(pre[key],post[key])
        print('structure',db,flush=True)
    for (f,k),dbs in early.items():
        for tag,sets in COHORTS.items():
            inc=sorted([db for db in dbs if REG[db]['collection'] in sets])
            if not inc:continue
            v=[dbs[db] for db in inc]
            w=np.array([2/(1/x['total']+1/y['total']) for x,y in v]);w/=w.sum()
            a,b=[pool(list(col),w) for col in zip(*v)]
            era_rows.append(dict(collection=tag,series=f,test=k,k=len(v),dbs=';'.join(inc),pre=a['b'],post=b['b'],
                              pre_p=stats_for(a)['p'],post_p=stats_for(b)['p'],**stats_for(diff(b,a))))
    rows=[]
    for (variant,f,k),obs in store.items():
        for tag,sets in COHORTS.items():
            items=[v for db,v in obs.items() if REG[db]['collection'] in sets]
            if not items:continue
            z=pool(items)
            rows.append(dict(collection=tag,variant=variant,series=f,test=k,k=len(items),positive=sum(a['b']>0 for a in items),**stats_for(z)))
    x=pd.DataFrame(rows);x['q_variant']=x.groupby(['collection','variant']).p.transform(lambda p:adjust(p))
    e=pd.DataFrame(era_rows);e['q_era']=e.groupby('collection').p.transform(lambda p:adjust(p))
    table(x,'structure');table(e.sort_values(['collection','series','test']),'same_sources_time');table(pd.DataFrame(noise),'noise')
if __name__=='__main__':run()
