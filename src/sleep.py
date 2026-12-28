"""Secondary analysis of the CC BY 4.0 PNAS archive. No individual records exported.
Rodríguez Ferrante et al., 2026, https://zenodo.org/records/24071936.
"""
from model import *
import zipfile,hashlib
PLANNED=['preS_preQ','DvsGaps']
SITES=['Seattle','TobaQom']
THETA=['onset_min','duration_min']
TZ={'Seattle':-8,'TobaQom':-3}

def load_sleep():
    f=R/'_download'/'sleep.zip'
    assert hashlib.md5(f.read_bytes()).hexdigest()=='a980461197d208a75fa035b7c597d3d1'
    z=zipfile.ZipFile(f)
    read=lambda k:pd.read_csv(z.open(next(s for s in z.namelist() if '/data/Data_'+k in s)))
    env=read('S4');env['date']=pd.to_datetime(env.NightDate,format='%m/%d/%Y')
    frames=[]; records=[]
    for name,city,key,fmt in [('Seattle','Seattle','S1','%Y-%m-%d'),('TobaQom','Ingeniero Juarez','S2','%m/%d/%Y')]:
        raw=read(key)
        a=raw[['night','ID','ID_year','year','Start_Time','End_Time','Duration']].copy()
        a['date']=pd.to_datetime(a.night,format=fmt,errors='raise')
        a=a.merge(env.loc[env.city==city,['date','mean_Total_C','Illu']],on='date',how='left',validate='many_to_one')
        a['site']=name;a['sub']=name+'_'+a.ID.astype(str);a['cohort']=name+'_'+a.year.astype(str)
        a['session']=name+'_'+a.ID_year.astype(str)
        a['onset_min']=a.Start_Time*60;a['duration_min']=a.Duration
        a['dupe']=a.duplicated(['ID','date','Start_Time','End_Time','Duration'])
        u=a[~a.dupe]
        assert not u.duplicated(['sub','date']).any()
        records.append(dict(site=name,raw_rows=len(raw),repeated_rows=int(a.dupe.sum()),unique_nights=len(u),participants=u.ID.nunique(),dates=u.date.nunique(),seasons=u.cohort.nunique(),
                           first=u.date.min().date(),last=u.date.max().date(),missing_environment=int(u.mean_Total_C.isna().sum())))
        frames.append(a)
    table(pd.DataFrame(records),'sleep_coverage')
    return pd.concat(frames,ignore_index=True)

def dummy(s):return pd.get_dummies(s,dtype=float).values
def compute(t,keylist,mode,site,shifts=False):
    t=t.reset_index(drop=True)
    st=t.site
    session=pd.factorize(t.session)[0];n=len(t)
    g=np.bincount(session)
    group=sparse.csr_matrix((1/g[session],(session,np.arange(n))),shape=(len(g),n))
    def demean(x):return x-(group@x)[session]
    dow=dummy(st+'_'+t.date.dt.weekday.astype(str))
    pos=(t.date-pd.Timestamp('2000-01-01')).dt.days.to_numpy()
    block=14 if mode=='two_weeks' else 7
    mov=dummy(t.cohort)
    loc=mov.T@pos/mov.sum(0)
    C=[dow,mov*(pos[:,None]-loc)/30]
    if mode in ('environment','grav','illum','controlled'):
        for col in (['Illu','mean_Total_C'] if mode=='environment' else ['Illu'] if mode=='illum' else ['mean_Total_C'] if mode=='grav' else []):
            C.append(dummy(st)*scale(t[col])[:,None])
    Z=projmat(demean(np.column_stack(C)))
    def remove(x):
        b=demean(x)
        return b-Z@(Z.T@b)
    Y=remove(t[THETA].to_numpy())
    dates=t.date
    masks=[];codes=[]
    for nm in SITES:
        rows=np.flatnonzero((st==nm).to_numpy())
        if not len(rows):continue
        a=cal(TZ[nm]); i=a.index.get_indexer(dates.iloc[rows])
        assert (i>=0).all()
        masks.append((rows,i,a['state_civil' if mode=='civil' else 'state'].to_numpy()))
    def grouped(v):
        i=pd.factorize(v)[0];return sparse.csr_matrix((np.ones(n),(i,np.arange(n))),shape=(max(i)+1,n))
    ids=grouped(t['sub']);weeks=grouped(pos//block);both=grouped(t['sub']+'_'+pd.Series(pos//block).astype(str))
    df=min(ids.shape[0],weeks.shape[0])-1
    def var(A,m):
        e=A@m;return (e*e).sum(axis=0)*A.shape[0]/(A.shape[0]-1)
    def getx(s,k):
        if k=='preS_preQ':return np.isin(s,[1,7]),np.isin(s,[4,10])
        if k=='preQ_rest':return np.isin(s,[4,10]),None
        if k=='postQ_rest':return np.isin(s,[6,12]),None
        if k=='preQ_postQ':return np.isin(s,[4,10]),np.isin(s,[6,12])
        if k=='DvsGaps':return s==16,np.isin(s,[13,14,15])
        if k=='preFull_preNew':return s==7,s==1
        if k=='phaseS_phaseQ':return np.isin(s,[2,8]),np.isin(s,[5,11])
        if k=='synodicS_Q':return np.isin(s,[1,2,3,7,8,9]),np.isin(s,[4,5,6,10,11,12])
        if k=='H6':return np.isin(s,[10,11,12,16]),np.isin(s,[4,5,6,14])
        return s==WINNUM[k],None
    def mark(offset):
        s=np.empty((n,len(offset)),np.int16)
        for rows,i,grid in masks:s[rows]=grid[i[:,None]+offset]
        return s
    state=mark(np.array([0])).ravel()
    out=[];null=[]
    for k in keylist:
        if k in ['gravity_light','light_gravity']:
            aa=scale(t.mean_Total_C.to_numpy());bb=scale(t.Illu.to_numpy())
            if k=='light_gravity':aa,bb=bb,aa
            if not np.isfinite(aa).all() or not np.isfinite(bb).all():continue
            X=remove(np.column_stack((aa,bb)))
            h=np.array([1.,0.]);n1=n;n0=np.nan
        else:
            x1,x2=getx(state,k)
            X=remove((x1[:,None] if x2 is None else np.column_stack((x1,x2))).astype(float))
            h=np.array([1.]) if x2 is None else np.array([1.,-1.])
            n1=int(x1.sum());n0=int(x2.sum()) if x2 is not None else n-n1
        inv=np.linalg.inv(X.T@X);coef=inv@X.T@Y;est=h@coef
        scores=(X@(inv@h))[:,None]*(Y-X@coef)
        v1,v2,vc=[var(A,scores) for A in [ids,weeks,both]]
        v=v1+v2-vc
        # The conservative envelope avoids paradoxically smaller SEs from negative sample covariances.
        se=np.sqrt(np.maximum.reduce([v,v1,v2]))*np.sqrt((n-len(g)-1)/(n-len(g)-Z.shape[1]-len(h)))
        err=stats.t.ppf(.975,df)*se
        pval=2*stats.t.sf(abs(est/se),df)
        ref=[None,None]
        if k in PLANNED and shifts:
            offsets=np.r_[np.arange(-365,0),np.arange(1,366)]
            allb=[]
            for j in range(0,len(offsets),48):
                off=offsets[j:j+48];a,b=getx(mark(off),k)
                a=remove(a.astype(float));b=remove(b.astype(float))
                aa=(a*a).sum(0);ab=(a*b).sum(0);bb=(b*b).sum(0)
                bs=((bb+ab)[:,None]*(a.T@Y)-(aa+ab)[:,None]*(b.T@Y))/(aa*bb-ab*ab)[:,None]
                allb.append(bs)
                for shift,vv in zip(off,bs):null.append(dict(test=k,shift_days=shift,onset_min=vv[0],duration_min=vv[1]))
            ref=(1+np.sum(np.abs(np.vstack(allb))>=np.abs(est),axis=0))/(len(offsets)+1)
        for j,outcome in enumerate(THETA):
            out.append(dict(site=site,variant=mode,outcome=outcome,test=k,n=n,n1=n1,n0=n0,dates=dates.nunique(),people=ids.shape[0],weeks=weeks.shape[0],
                  effect=est[j],se=se[j],low=est[j]-err[j],high=est[j]+err[j],p=pval[j],shift_share=ref[j],person_se=np.sqrt(v1[j]),week_se=np.sqrt(v2[j])))
    return out,null

def run():
    raw=load_sleep()
    rows=[];unique=raw[~raw.dupe].copy()
    for site in ['both']+SITES:
        t=unique if site=='both' else unique[unique.site==site]
        for mode in ['main','civil','raw_rows','two_weeks','dur_2_14h','controlled','environment','illum','grav']:
            a=t
            if mode=='raw_rows':a=raw if site=='both' else raw[raw.site==site]
            if mode=='dur_2_14h':a=t[t.Duration.between(120,840)]
            if mode in ['controlled','environment','illum','grav']:a=t.dropna(subset=['Illu','mean_Total_C'])
            ks=PLANNED+['synodicS_Q','phaseS_phaseQ','H6','preFull_preNew']
            if mode=='main':ks+=WINS+['preQ_rest','postQ_rest','preQ_postQ']
            if mode=='controlled':ks+=['gravity_light','light_gravity']
            b,nu=compute(a,ks,mode,site,site=='both' and mode=='main')
            rows.extend(b)
            if nu:table(pd.DataFrame(nu),'sleep_offsets')
    out=pd.DataFrame(rows)
    m=(out.site=='both')&(out.variant=='main')&out.test.isin(PLANNED)
    assert m.sum()==4
    out.loc[m,'holm4']=adjust(out.loc[m,'p'],'holm')
    wins=out.test.isin(WINS)
    out.loc[wins,'q_windows']=adjust(out.loc[wins,'p'])
    around=out.test.isin(['preQ_rest','postQ_rest','preQ_postQ'])
    out.loc[around,'q_followup']=adjust(out.loc[around,'p'])
    table(out,'sleep')
    print(out.loc[m,['test','outcome','n','effect','low','high','p','holm4','shift_share']].round(4).to_string(index=False))
    # Export date-level means only when at least 5 anonymous observations contribute.
    y=unique.copy()
    for k in THETA:y[k]=y[k]-y.groupby('session')[k].transform('mean')
    a=y.groupby(['site','date']).agg(n=('sub','size'),onset_centered_min=('onset_min','mean'),duration_centered_min=('duration_min','mean'),Illu=('Illu','first'),mean_Total_C=('mean_Total_C','first')).reset_index()
    a=a[a.n>=5].copy()
    a['window']=[cal(TZ[site]).at[date,'window'] for site,date in zip(a.site,a.date)]
    a.to_csv(D/'sleep_daily_n5.csv',index=False,float_format='%.5f')

if __name__=='__main__':run()
