"""Targeted follow-ups; not part of the external six-test family."""
from model import *
from contour1 import REG,COHORTS,eligible,covariates,family_data

def mta():
    source=R/'_download'/'mta.csv'
    if source.exists():
        v=pd.read_csv(source,parse_dates=['date'])
        t=v[v['mode'].isin(['Subway','Bus'])].pivot(index='date',columns='mode',values='count')
        t.to_csv(D/'mta_daily.csv')
    t=ld(D/'mta_daily.csv')
    a=frame('nyc911');a=a.loc[(a.index>='2021-07-01')&a.use.eq(1)]
    z=t.reindex(a.index)
    assert z.notna().all().all() and (z>0).all().all()
    vals=pd.DataFrame(index=a.index)
    vals['EDP']=a.RAW_EDP_TRANSIT
    vals['Subway']=z.Subway
    vals['Subway_Bus']=z.Subway+z.Bus
    for m in ['Subway','Subway_Bus']:vals['EDP_per_million_'+m]=a.RAW_EDP_TRANSIT*1e6/vals[m]
    d=Design(a.index,-5,'US','nyc')
    res=d.regress(vals,['BQ','BQ3','PRE_Q','W4','W10','H8','H6'])
    rows=[]
    for k in res:
        for j,c in enumerate(vals):
            r=elem(res,k,j,d,vals[c].sum())
            rows.append(dict(metric=c,test=k,mean=vals[c].mean(),**stats_for(r),days=len(a),target=r['n1']))
    table(pd.DataFrame(rows),'transit_exposure')

def distance():
    per=[];store={}
    for db,m in REG.items():
        if m['kind']!='crime':continue
        t=frame(db);t=t[t.use.eq(1)];y=family_data(db,t);d=Design(t.index,**covariates(m,'full'))
        c=cal(m['tz']).loc[t.index]
        near=(c.R.values<np.median(c.R.values)).astype(float)
        q=d.E.H8.to_numpy()
        x=np.column_stack([q*near,q*(1-near),near])
        extra={k:(x,h) for k,h in [('near',[1,0,0]),('far',[0,1,0]),('near_far',[1,-1,0])]}
        res=d.regress(y,list(extra),extra=extra)
        for f,name in enumerate(y):
            if not eligible(db,name):continue
            for k in extra:
                a=elem(res,k,f,d,y[name].sum())
                store.setdefault((name,k),{})[db]=a
                per.append(dict(db=db,series=name,test=k,median_km=c.R.median(),n_near=int((q*near).sum()),n_far=int((q*(1-near)).sum()),**stats_for(a)))
    rows=[]
    for (f,k),v in store.items():
        for group,sets in COHORTS.items():
            sub=[a for db,a in v.items() if REG[db]['collection'] in sets]
            if not sub:continue
            r=pool(sub)
            rows.append(dict(collection=group,series=f,test=k,k=len(sub),negative=sum(a['b']<0 for a in sub),**stats_for(r)))
    q=pd.DataFrame(rows);q['q_diagnostic']=adjust(q.p)
    table(q,'quarter_distance');table(pd.DataFrame(per),'quarter_distance_sources')

def edp_months():
    counts=frame('nyc911')
    rows=[]
    for era,mask in [('pre',counts.index<'2020-03-01'),('post',counts.index>='2021-07-01')]:
        t=counts[(counts.use==1)&mask]
        y=t[['RAW_EDP_TRANSIT','RAW_EDP_INSIDE']]
        for test in ['plain','weather','skip_holidays','trim','civil','skip_spring','recorded']:
            a=y.copy();idx=t.index
            if test=='skip_holidays':
                h=holidays('US').loc[idx]
                drop=h[[k for k in h if k in ['fed0','nye','halloween','newyear','jul4','thanksgiving','easter','good_friday','superbowl','lny','xmas_eve','jan2','xmas']]].any(axis=1)
                idx=idx[~drop]
            if test=='skip_spring':idx=idx[~idx.month.isin([3,4,5])]
            if test=='recorded':a=t[['AMBULANCE CASE: EDP/TRANSIT','AMBULANCE CASE: EDP/INSIDE']]
            if test=='trim':a=y.clip(lower=y.quantile(.005),upper=y.quantile(.995),axis=1)
            d=Design(idx,-5,'US',weather=None if test=='plain' else 'nyc',mode='bare' if test=='plain' else 'full',civil=test=='civil')
            fi=d.regress(a.loc[idx],['BQ','PRE_Q','BQ3'])
            for k in fi:
                u,v=[elem(fi,k,j,d,a.loc[idx].iloc[:,j].sum()) for j in range(2)]
                delta=diff(u,v)
                rows.append(dict(epoch=era,variant=test,test=k,transit=u['b'],inside=v['b'],**stats_for(delta),days=len(idx),target=u['n1'],wild_p=wild(delta,0,reps=9999)))
    table(pd.DataFrame(rows),'edp_checks')

def precipitation():
    bag={}
    for db,m in REG.items():
        if not m['weather'] or m['collection']=='external':continue
        t=frame(db);t=t[t.use.eq(1)]
        a=family_data(db,t);d=Design(a.index,**covariates(m,'full'))
        keys=['H6','H8','H7','H2c','BQ','BQ3']
        for label in ['wet','dry','interaction']:
            extra={}
            for k in keys:
                x,h=d.features(k);rain=x*d.rain[:,None]
                hh={'wet':np.r_[h,h],'dry':np.r_[h,np.zeros(len(h))],'interaction':np.r_[np.zeros(len(h)),h]}[label]
                extra[k]=(np.column_stack([x,rain]),hh)
            res=d.regress(a,keys,extra=extra)
            for k in res:
                for j,f in enumerate(a):
                    if not eligible(db,f):continue
                    val=elem(res,k,j,d,a[f].sum())
                    bag.setdefault((k,f,label),{})[db]=val
    rows=[]
    for (k,f,label),values in bag.items():
        if label!='interaction':continue
        for tag in ['archive','core','extra']:
            groups=[db for db in values if REG[db]['collection'] in COHORTS[tag]]
            if not groups:continue
            p=[pool([bag[(k,f,i)][db] for db in groups]) for i in ['wet','dry','interaction']]
            assert np.isclose(p[0]['b']-p[1]['b'],p[2]['b'])
            rows.append(dict(collection=tag,series=f,test=k,wet=p[0]['b'],dry=p[1]['b'],**stats_for(p[2])))
    x=pd.DataFrame(rows);x['q_family']=x.groupby('collection').p.transform(lambda y:adjust(y))
    table(x,'rain')

if __name__=='__main__':mta();distance();edp_months();precipitation()
