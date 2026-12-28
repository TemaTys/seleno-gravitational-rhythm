"""Exploratory checks. No model selection; these never change the external test family."""
from model import *
from contour1 import REG, eligible, family_data, covariates, COHORTS

TARGETS=[('PROPERTY','H7'),('PROPERTY','H8'),('PROPERTY','BQ'),('PROPERTY','BQ3'),
         ('VIOLENT','H6'),('VIOLENT','H2c')]

def information():
    """Distinguish noise reduction from preservation of a known additive contrast.

    For design [A, B], perturbation Z=(A-B)/2 has a contrast of 1; partial out A+B.
    Use ORIGINAL means throughout, including the regression with test data added.
    The exercise is a unit test, not a source of additional evidence.
    """
    store={};checks=[]
    for db,m in REG.items():
        if m['kind']!='crime':continue
        a=frame(db);a=a[a.use==1];y=family_data(db,a)
        idx=a.index; t=cal(m['tz']).loc[idx]
        bare=Design(idx,**covariates(m,'bare'))
        harmonic=bare.E[['P23c','P23s','c2','s2']].values
        ref={};denom={}
        for spec in ['paired','calendar','main','smooth','offset']:
            if spec=='paired':d=bare
            else:
                aug=harmonic if spec=='smooth' else pd.get_dummies(t.off,dtype=float).values if spec=='offset' else None
                d=Design(idx,**covariates(m,'drymodel' if spec=='calendar' else 'full'),add=aug)
            for f,k in TARGETS:
                if f not in y or not eligible(db,f):continue
                x,h=d.features(k)
                yy=y[f].values.astype(float);yy=100*yy/yy.mean()
                z=x@h/(h@h)
                zr=d.remove(z)
                if len(h)>1:
                    g=d.remove(x.sum(1))
                    zr-=g*(zr@g)/(g@g)
                if spec=='paired':
                    ref[k]=zr.copy()
                    denom[k]=d.remove(yy).std()
                info=(zr@zr)/(ref[k]@ref[k])
                # A phase-day dummy is itself a column (or sum of columns) of
                # the nearest-phase design. Avoid silently assigning it a zero.
                if info<1e-9:
                    assert spec=='offset' and k in ('H8','H2c')
                    checks.append(dict(db=db,collection=m['collection'],series=f,test=k,spec=spec,
                                retained_design=0.,identified=False))
                    continue
                both=np.column_stack([yy,yy+.5*z])
                res=d.regress(both,[k],scale_by='none')
                v=elem(res,k,0,d,y[f].sum())
                increment=res[k][0][1]-v['b']
                assert abs(increment-.5)<1e-7 and info<=1+1e-7
                # Benchmark mistake: purge the outcome only, then use the paired (unpurged) exposure.
                naive=.5*(ref[k]@d.remove(z))/(ref[k]@ref[k])
                checks.append(dict(db=db,collection=m['collection'],series=f,test=k,spec=spec,identified=True,
                      retained_design=info,sd_ratio=d.remove(yy).std()/denom[k],injected=.5,
                      recovered=increment,outcome_only=naive,**stats_for(v)))
                store.setdefault((f,k,spec),{})[db]=v
    tab=pd.DataFrame(checks)
    rows=[]
    for (f,k,spec),obs in store.items():
        for group,classes in COHORTS.items():
            sub={db:v for db,v in obs.items() if REG[db]['collection'] in classes}
            if not sub:continue
            use=tab[(tab.series==f)&(tab.test==k)&(tab.spec==spec)&tab.db.isin(sub)]
            val=pool(list(sub.values()))
            rows.append(dict(collection=group,series=f,test=k,spec=spec,k=len(sub),n_positive=(use.effect>0).sum(),
                       median_info=use.retained_design.median(),median_sd_ratio=use.sd_ratio.median(),
                       max_injection_error=(use.injected-use.recovered).abs().max(),
                       median_outcome_only=use.outcome_only.median(),**stats_for(val)))
    tab1=pd.DataFrame(rows)
    tab1['q_diagnostics']=tab1.groupby('collection').p.transform(lambda v:adjust(v))
    table(tab,'filter_sources');table(tab1,'filter_check')
    print('Injected',int(tab.identified.sum()),'not identifiable',int((~tab.identified).sum()),
          'max error',float((tab.recovered-.5).abs().max()),flush=True)

def smooth_periods():
    """Same-source time comparison using fixed harmonic-mean volume weights."""
    data={}
    for db,m in REG.items():
        if m['kind']!='crime':continue
        a=frame(db);a=a[a.use==1];y=family_data(db,a)
        times=[y[y.index<'2020-03-01'],y[y.index>='2021-07-01']]
        if min(map(len,times))<700:continue
        for i,t in enumerate(times):
            terms=expos(m['tz']).loc[t.index,['P23c','P23s','c2','s2']].values
            d=Design(t.index,**covariates(m,'full'),add=terms)
            for f,k in TARGETS:
                if f not in t or not eligible(db,f):continue
                res=d.regress(t[f],[k])
                v=elem(res,k,0,d,t[f].sum())
                data.setdefault((f,k),{}).setdefault(db,{})[i]=v
    rows=[]
    for (f,k),sets in data.items():
        for group,classes in COHORTS.items():
            sub=[v for db,v in sets.items() if REG[db]['collection'] in classes]
            if not sub:continue
            w=np.array([2/(1/x[0]['total']+1/x[1]['total']) for x in sub]);w/=w.sum()
            a,b=[pool([x[i] for x in sub],w) for i in [0,1]]
            rows.append(dict(collection=group,series=f,test=k,k=len(sub),pre=a['b'],post=b['b'],
                        pre_p=stats_for(a)['p'],post_p=stats_for(b)['p'],**stats_for(diff(b,a))))
    tab=pd.DataFrame(rows);tab['q_change']=tab.groupby('collection').p.transform(lambda v:adjust(v))
    table(tab,'smooth_periods')

def sf_fire():
    """Count one key per day, separately for the principal dispatch labels. Do not re-add to H6."""
    db='sf_fire';m=REG[db];base=frame(db);base=base[base.use==1]
    keys=WINS+['H6','H7','H8','BQ','BQ3','PRE_Q','POST_Q','PRE_S','POST_S','DvsGaps']
    rows=[]
    for label,a in [('full',base),('pre',base[base.index<'2020-03-01']),('post',base[base.index>='2021-07-01'])]:
        d=Design(a.index,**covariates(m,'full'))
        y=a[['RAW_ALL','MEDICAL','CRASH','ALARM','ALL']].rename(columns={'ALL':'ARCHIVE_ALL'})
        assert y.notna().all().all() and (y.RAW_ALL>=y.MEDICAL+y.CRASH+y.ALARM).all()
        res=d.regress(y,keys)
        for k in keys:
            for j,f in enumerate(y.columns):
                v=elem(res,k,j,d,y[f].sum())
                rows.append(dict(epoch=label,series=f,test=k,mean=y[f].mean(),**detail(v)))
    tab=pd.DataFrame(rows)
    tab['q_all']=adjust(tab.p)
    table(tab,'sf_fire')
    print('SF Fire/EMS: dispatch days after QC',len(base),'count',int(base.RAW_ALL.sum()),flush=True)

if __name__=='__main__':
    sf_fire();information();smooth_periods()
