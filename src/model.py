"""Shared time-stratified linear estimator. Four core methods: Design, exposure, fit, pool.
No Internet, scipy/numpy/pandas only. A coefficient is % of the series mean, not a rate ratio.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import datetime as dt,json,sys,functools
import pandas as pd,numpy as np
from scipy import stats,linalg,sparse
from pandas.tseries.holiday import USFederalHolidayCalendar
from caldays import easter,_nth_weekday
R=Path(__file__).resolve().parents[1];D=R/'data';O=R/'outputs';O.mkdir(exist_ok=True)
def jread(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def jd(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=1,default=lambda a:a.item()),encoding='utf8')
def ld(p):return pd.read_csv(p,parse_dates=[0],index_col=0).sort_index()
def frame(db):return ld(D/'daily'/(db+'.csv'))
def table(d,p,compress=False):
    if compress:d.to_csv(O/(p+'.csv.gz'),index=False,float_format='%.10g',compression={'method':'gzip','mtime':0,'compresslevel':5})
    else:d.to_csv(O/(p+'.csv'),index=False,float_format='%.10g')

WINS=['W1','W2','W3','A','W4','W5','W6','B','W7','W8','W9','C','W10','W11','W12','D']
WINNUM={**{f'W{i}':i for i in range(1,13)},'A':13,'B':14,'C':15,'D':16}
TRIGGERS=['PHASE_New','PHASE_FirstQ','PHASE_Full','PHASE_LastQ','PHASE_Syzygy','PHASE_Quadrature',
 'WAVE_before_syzygy','WAVE_after_syzygy','WAVE_before_quadrature','WAVE_after_quadrature','WAVE_event','WAVE_syzygy','WAVE_quadrature']
FLAGS=['H6','H7','H8','H2c','BQ','BQ3','PRE_Q','POST_Q','PRE_S','POST_S','H1','ACTIVE','P23','P23SIN','DvsGaps','QUARTER_PAIR','NEW_FULL','WAVE_SCALE','ABS_DDF']
Q0=1979;NQ=(2026-Q0+1)*4

@functools.lru_cache(None)
def cal(tz):
    a=ld(D/'calendar'/f'utc{tz}.csv.gz')
    for col in ('bq','bs','as_','aq','bq_civil'):a[col]=a[col].astype(bool)
    assert a.index.is_unique and a.index.is_monotonic_increasing
    return a

def event_shift(v,lag):
    v=v.astype(bool)
    if lag=='WIN3':return v|v.shift(1,fill_value=False)|v.shift(-1,fill_value=False)
    return v.shift(int(lag),fill_value=False)

@functools.lru_cache(None)
def expos(tz,civil=False):
    a=cal(tz);s=a['state_civil' if civil else 'state']
    one=lambda *args:s.isin(args)
    bq=a['bq_civil' if civil else 'bq']
    z={k:s==j for k,j in WINNUM.items()}
    z.update(H6a=one(10,11,12,16),H6b=one(4,5,6,14),H7=one(2,3,4),H8=one(5,11),H2c=one(2),BQ=bq,BQ3=event_shift(bq,'WIN3'),
       PRE_Q=one(4,10),POST_Q=one(6,12),PRE_S=one(1,7),POST_S=one(3,9),H1a=one(1,2,3,7,8,9),H1b=one(4,5,6,10,11,12),
       ACTIVE=s<=12,DvsGapsa=one(16),DvsGapsb=one(13,14,15),QUARTER_PAIRa=one(11),QUARTER_PAIRb=one(5),
       NEW_FULLa=one(2),NEW_FULLb=one(8),P23c=np.cos(a.theta-2*np.pi*23/29.530589),P23s=np.sin(a.theta-2*np.pi*23/29.530589),
       c2=np.cos(2*a.theta),s2=np.sin(2*a.theta),WAVE_SCALE=a.d2F,ABS_DDF=a.d2F.abs())
    tr=[one(2),one(5),one(8),one(11),one(2,8),one(5,11),a.bs,a.as_,bq,a.aq,a.bs|bq|a.as_|a.aq,a.bs|a.as_,bq|a.aq]
    for k,t in zip(TRIGGERS,tr):
        z[k]=t
        z[k+':WIN3']=event_shift(t,'WIN3')
        z[k+':-1']=event_shift(t,-1)
    for g,w in zip('ABCD',[3,6,9,12]):
        z['TAIL_'+g+'a']=z[g]&one(w).shift(1,fill_value=False)
        z['TAIL_'+g+'b']=z[g]&~z['TAIL_'+g+'a']
    return pd.DataFrame(z,index=a.index,dtype='float64')

@functools.lru_cache(None)
def holidays(co,short=False):
    base=jread(D/'calendar'/'holidays.json')
    dct={k:pd.DatetimeIndex(v) for k,v in base.items()}
    if co!='US':
        starts=('easter','holyweek','good_friday','pentecost','xmas','dec23','dec26','dec30','nye','newyear','jan2')
        if co=='CA':starts+=('labor','lny','halloween','diwali','dst_','passover')
        dct={k:v for k,v in dct.items() if k.startswith(starts)}
    if short:
        dct={k:v for k,v in dct.items() if not k.startswith(('holyweek','easterweek','carnival','sukkot','hanukkah','passover','lny','lantern','purim','shavuot','ramadan','rosh','kippur','eid','diwali'))}
    add={}
    def put(k,t):add.setdefault(k,[]).append(t)
    for y in range(1978,2028):
        ep=easter(y); mon=lambda m,n:_nth_weekday(y,m,0,n)
        if co=='GB':
            for key,date in [('may1',mon(5,1)),('spring',mon(5,-1)),('summer',mon(8,-1))]:
                for i in [-3,-2,-1,0,1]:put(key+str(i),date+dt.timedelta(days=i))
            for dd in [25,26]:
                a=dt.date(y,12,dd)
                if a.weekday()>=5:put('xsub',a+dt.timedelta(days=2))
            a=dt.date(y,1,1)
            if a.weekday()>=5:put('nsub',a+dt.timedelta(days=7-a.weekday()))
        if co=='FR':
            for m,dd in [(5,1),(5,8),(7,14),(8,15),(11,1),(11,11)]:
                for i in [-1,0,1]:put('fr'+str(m)+'_'+str(dd)+'_'+str(i),dt.date(y,m,dd)+dt.timedelta(days=i))
            for i in [38,39,40,41,42,48,50]:put('fr_e'+str(i),ep+dt.timedelta(days=i))
        if co=='CA':
            for k,t in [('fam',mon(2,3)),('canada',dt.date(y,7,1)),('thank',mon(10,2)),('civic',mon(8,1)),('victoria',dt.date(y,5,24)-dt.timedelta(days=dt.date(y,5,24).weekday()))]:
                for i in [-1,0,1]:put(k+str(i),t+dt.timedelta(days=i))
        if co in ('GB','FR'):
            put('springdst',_nth_weekday(y,3,6,-1));put('falldst',_nth_weekday(y,10,6,-1))
    dct.update({k:pd.DatetimeIndex(v) for k,v in add.items()})
    if co=='US':
        fed=USFederalHolidayCalendar().holidays(start='1978-01-01',end='2027-12-31')
        for i in [-1,0,1]:dct[f'fed{i}']=fed+pd.Timedelta(days=i)
    x=pd.DataFrame(0,index=pd.date_range('1978-01-01','2027-12-31'),columns=list(dct),dtype=np.int8)
    for k,v in dct.items():x.loc[x.index.intersection(v),k]=1
    return x

@functools.lru_cache(None)
def getweather(w):return ld(D/'weather'/f'weather_{w}.csv')

def scale(x):
    x=np.asarray(x,dtype=float);return (x-x.mean())/max(1e-12,x.std())

def projmat(X):
    if X.shape[1]==0:return X
    v,V=linalg.eigh(X.T@X,check_finite=False)
    ok=v>max(1e-9,v.max()*1e-11)
    return X@(V[:,ok]/np.sqrt(v[ok]))

class Design:
    def __init__(self,idx,tz,country='US',weather=None,mode='full',civil=False,kp=False,add=None):
        assert idx.is_unique and idx.is_monotonic_increasing
        self.idx=idx;self.n=len(idx);self.tz=tz
        self.qidx=(idx.year.to_numpy()-Q0)*4+(idx.month.to_numpy()-1)//3
        self.q,self.qinv=np.unique(self.qidx,return_inverse=True)
        self.g=len(self.q)
        assert 0<=min(self.q)<=max(self.q)<NQ and self.g>3
        self.Qagg=sparse.csr_matrix((np.ones(self.n),(self.qinv,np.arange(self.n))),shape=(self.g,self.n))
        ym=np.asarray(idx.year*12+idx.month)
        _,code=np.unique(ym*7+idx.dayofweek.to_numpy(),return_inverse=True)
        self.code=code; self.size=np.bincount(code)
        self.avg=sparse.csr_matrix((1/self.size[code],(code,np.arange(self.n))),shape=(len(self.size),self.n))
        self.ne=self.n-len(self.size)
        Z=[]
        if mode!='bare':
            if mode!='no_dom':
                Z+=[np.eye(31)[idx.day.to_numpy()-1,1:],np.asarray(idx.is_month_end).reshape(-1,1)]
            h=holidays(country,mode=='short').loc[idx].to_numpy(dtype=float)
            Z+=[h[:,h.sum(axis=0)>=3]]
        if weather:
            w=getweather(weather).reindex(idx)
            if w.isna().to_numpy().any():w=w.interpolate(limit_direction='both')
            a=scale(w.tmax); p=scale(np.log1p(w.precip));s=scale(np.log1p(w.snow))
            self.rain=(w.precip.to_numpy()>1).astype(float)
            Z.append(np.column_stack((a,a*a,scale(w.tmin),p,self.rain,s,(w.snow.to_numpy()>1))))
        if kp:
            ap=ld(D/'weather'/'geomagnetic.csv').reindex(idx)
            Z.append(np.column_stack((scale(np.log1p(ap.Ap)),scale(ap.Kp_mean))))
        if add is not None:Z.append(np.asarray(add).reshape(self.n,-1))
        self.Z=projmat(self.demean(np.column_stack(Z))) if Z else np.zeros((self.n,0))
        self.df=self.ne-self.Z.shape[1]
        assert self.df>20, (self.n,self.df)
        self.E=expos(tz,civil).loc[idx]

    def demean(self,A):return A-(self.avg@A)[self.code]
    def remove(self,A):
        b=self.demean(A)
        return b-self.Z@(self.Z.T@b)

    def features(self,k):
        if k in ('P23','P23SIN'):
            return self.E[['P23c','P23s']].values, np.array([1.,0.] if k=='P23' else [0.,1.])
        if k in ('WAVE_SCALE','ABS_DDF'):return scale(self.E[k].values)[:,None],np.array([1.])
        if k+'a' in self.E:return self.E[[k+'a',k+'b']].values,np.array([1.,-1.])
        return self.E[[k]].values,np.array([1.])

    def regress(self,Y,keys,scale_by='mean',extra=None):
        # Joint residualization for a matrix of outcomes; each contrast has its own reduced regression.
        arr=np.asarray(Y,dtype=float);arr=arr.reshape(self.n,-1)
        assert np.isfinite(arr).all()
        Yr=self.remove(arr)
        denom=np.mean(arr,axis=0)/100 if scale_by=='mean' else np.std(Yr,axis=0,ddof=1) if scale_by=='sd' else np.ones(arr.shape[1])
        denom=np.where(np.abs(denom)>1e-12,denom,np.nan)
        Yr=Yr/denom
        raw=[extra[k] if extra and k in extra else self.features(k) for k in keys]
        widths=[len(h) for X,h in raw]; idx=np.cumsum([0]+widths)
        Xall=self.remove(np.column_stack([X for X,h in raw]))
        results={}
        for i,k in enumerate(keys):
            x=Xall[:,idx[i]:idx[i+1]]; xx,h=raw[i];h=np.asarray(h)
            if self.df<=x.shape[1] or np.linalg.matrix_rank(x)<len(h):continue
            inv=np.linalg.inv(x.T@x); weights=x@(inv@h)
            fit=inv@(x.T@Yr); b=h@fit
            e=Yr-x@fit
            q=np.zeros((NQ,len(b)))
            scores=self.Qagg@(weights[:,None]*e)
            q[self.q,:]=scores*np.sqrt((self.ne-1)/(self.df-len(h)))
            # Contributions under the null h' beta = 0. These include the fitted
            # difference projected back on the design; uncorrected sum is b.
            q0=np.zeros_like(q)
            q0[self.q,:]=scores+(self.Qagg@(weights**2))[:,None]*b[None,:]/(h@inv@h)
            n1=int(np.sum(xx[:,0]==1)) if np.isin(xx[:,0],[0.,1.]).all() else None
            n0=int(np.sum(xx[:,1]==1)) if len(h)==2 and h[1]==-1 else (self.n-n1 if n1 is not None else None)
            results[k]=(b,q,n1,n0,q0)
        return results

def elem(res,key,j,design,total):
    b,q,n1,n0,q0=res[key]
    return dict(b=float(b[j]),q=q[:,j],q0=q0[:,j],active=design.q,n=design.n,total=float(total),n1=n1,n0=n0)

def pool(items,weights=None):
    if len(items)==1 and weights is None:return items[0]
    assert items
    if weights is None:
        w=np.array([a['total'] for a in items]);w=w/w.sum()
    else:w=np.asarray(weights)
    def sums(k):return sum(a[k] for a in items) if all(a.get(k) is not None for a in items) else None
    return dict(b=float(w@np.array([v['b'] for v in items])),q=w@np.stack([v['q'] for v in items]),
        q0=w@np.stack([v['q0'] for v in items]) if items[0].get('q0') is not None else None,
        active=np.unique(np.concatenate([v['active'] for v in items])),n=sums('n'),total=sums('total'),n1=sums('n1'),n0=sums('n0'))

def diff(a,b):return pool([a,b],[1.,-1.])

def stats_for(a,annual=False):
    qs=a['q'];active=a['active'];b=a['b']
    if annual:qs=qs.reshape(-1,4).sum(1);active=np.unique(active//4)
    g=len(active)
    if g<2:return dict(effect=b,se=np.nan,low=np.nan,high=np.nan,p=np.nan,clusters=g)
    se=float(np.sqrt(qs@qs*g/(g-1)))
    if se<1e-12 or not np.isfinite(se):return dict(effect=b,se=np.nan,low=np.nan,high=np.nan,p=np.nan,clusters=g)
    r=crit(g)*se;p=2*stats.t.sf(abs(b/se),g-1)
    return dict(effect=b,se=se,low=b-r,high=b+r,p=float(p),clusters=g)

@functools.lru_cache(None)
def crit(g):return float(stats.t.ppf(.975,g-1))

def detail(a):
    return dict(**stats_for(a),days=a['n'],events=a['total'],exposed=a['n1'],reference=a['n0'])

def wild(a,side,seed=947213,reps=39999):
    q=a['q0'][a['active']].copy();b=a['b']; rng=np.random.default_rng(seed)
    assert np.isclose(q.sum(),b,atol=1e-8)
    if len(q)<=16:
        z=(2*((np.arange(2**len(q))[:,None]>>np.arange(len(q)))&1)-1)@q
        return np.mean(side*z>=side*b-1e-10) if side else np.mean(abs(z)>=abs(b)-1e-10)
    extreme=0
    for i in range(0,reps,2000):
        z=(2*rng.integers(0,2,(min(reps-i,2000),len(q)),dtype=np.int8)-1)@q
        extreme+=int(np.sum(side*z>=side*b-1e-10)) if side else int(np.sum(abs(z)>=abs(b)-1e-10))
    return (extreme+1)/(reps+1)

def adjust(p,method='BH'):
    a=np.asarray(p,dtype=float);t=np.isfinite(a);out=np.full(len(a),np.nan)
    order=np.argsort(a[t]);b=a[t][order];k=len(b)
    if k:
        if method=='BH':u=np.minimum.accumulate((b*k/np.arange(1,k+1))[::-1])[::-1]
        else:u=np.maximum.accumulate(b*np.arange(k,0,-1))
        out[t]=np.minimum(1,u[np.argsort(order)])
    return out

def phasefit(c,s):
    b=np.array([c['b'],s['b']]);q=np.stack([c['q'],s['q']])
    g=len(c['active']);V=q@q.T*g/(g-1)
    F=float(b@np.linalg.pinv(V)@b)/2
    per=29.530589;peak=(23+np.arctan2(b[1],b[0])*per/(2*np.pi))%per
    return dict(semirange=float(np.linalg.norm(b)),peak_day=float(peak),joint_p=float(stats.f.sf(F,2,g-1)))

def era(idx):
    return np.where(idx<'2015-01-01',1,np.where(idx<'2020-03-01',2,np.where(idx>='2021-07-01',3,0)))
