"""Secondary diagnostics: synchronous calendar rotations, whole-profile comparison,
increment over a smooth clock, and explicable changes between earlier cohorts."""
from model import *
from contour1 import REG,eligible,family_data,covariates,fitset,PRIMARY,INLAND,WATER
from contour2 import ready,periods

N=19999
ORDER=['PROPERTY','VIOLENT','CRIME','CALLS','INJURY','CRASH']
TOP=[('VIOLENT','H6'),('CALLS','H6'),('INJURY','H6'),('PROPERTY','H7'),('CRIME','H7'),
     ('PROPERTY','H8'),('VIOLENT','H2c'),('PROPERTY','BQ'),('PROPERTY','BQ3')]
KEYS=WINS+['H6','H7','H8','H2c','BQ','BQ3']
SETS=['core','extra','external'];YRS=np.arange(1979,2026)
def emp(obs,arr):return (1+(np.asarray(arr)>=obs-1e-12).sum(axis=0))/(len(arr)+1)

def rotate():
    # Scores rather than effect sizes: residual count sums per year at 30 phase offsets.
    # A shared offset in each year for every city even in the transfer null.
    raw=np.zeros((2,len(SETS),len(ORDER),len(YRS),30,len(KEYS)))
    partial=np.zeros((2,len(SETS),len(ORDER),len(YRS),len(KEYS)))
    lookup={};cover={}
    for db,meta in REG.items():
        t=frame(db);a=t[t.use==1];y=family_data(db,a)
        cols=[k for k in y if eligible(db,k)]
        if not cols:continue
        z=meta['tz']
        if z not in lookup:
            e=expos(z);lookup[z]=np.column_stack([e.H6a-e.H6b if k=='H6' else e[k] for k in KEYS])
        d=Design(a.index,**covariates(meta,'full'))
        rawres=d.remove(y[cols].values)
        L=d.E[['P23c','P23s','c2','s2']].values
        Q=projmat(d.remove(L))
        smooth=rawres-Q@(Q.T@rawres)
        resid=np.column_stack((rawres,smooth))
        yrs=a.index.year.to_numpy()
        i0=cal(z).index.get_indexer(a.index)
        mx=d.remove(lookup[z][i0])
        sx=mx-Q@(Q.T@mx)
        setid=SETS.index(meta['collection'])
        for yr in np.unique(yrs):
            m=(yrs==yr);it=yr-YRS[0];ii=i0[m]
            tens=lookup[z][ii[:,None]+np.arange(30)]
            v=resid[m].T@tens.reshape(len(ii),-1)
            val=v.reshape(2,len(cols),30,len(KEYS))
            cross=np.stack([rawres[m].T@mx[m],smooth[m].T@sx[m]])
            for ci,k in enumerate(cols):
                raw[:,setid,ORDER.index(k),it]+=val[:,ci]
                partial[:,setid,ORDER.index(k),it]+=cross[:,ci]
        for k in cols:cover.setdefault((setid,ORDER.index(k)),[]).append(db)
    rng=np.random.default_rng(600521)
    # Draw one number 0..29 per calendar year, not per city, record or outcome.
    draw=rng.integers(0,30,size=(N+1,len(YRS)));draw[0]=0
    sets={'core':[0],'extra':[1],'archive':[0,1],'external':[2],'all':[0,1,2]}
    outputs=[];signals=[];transfers=[];winrows=[]
    # The smooth trend is tied to the real calendar. For the incremental test we must NOT
    # compare its residuals with unrelated phase offsets. Instead use a fixed-design
    # joint year-score sign test after partialling out the true first two harmonics.
    signs=(2*rng.integers(0,2,size=(N+1,len(YRS)),dtype=np.int8)-1).astype(float);signs[0]=1
    for b,mode in [(0,'matched'),(0,'year_sign'),(1,'after_smooth')]:
        Z={}
        for name,pick in sets.items():
            Z[name]={}
            for i,f in enumerate(ORDER):
                v=raw[b,pick,i].sum(axis=0)
                if not np.any(v):continue
                m=np.flatnonzero(v.any(axis=(1,2)))
                # First dimension of scores is observed calendar (all offsets zero).
                if mode=='matched':
                    S=np.zeros((N+1,len(KEYS)))
                    for yr in m:S+=v[yr,draw[:,yr]]
                else:
                    S=signs@partial[b,pick,i].sum(axis=0)
                Z[name][f]=(S-S[1:].mean(0))/S[1:].std(0,ddof=1)
            stack=np.column_stack([a[:,:16] for a in Z[name].values()])
            peak=np.max(np.abs(stack),axis=1)
            for f,a in list(Z[name].items())+[('omnibus',stack)]:
                x=a[:,:16] if f!='omnibus' else stack
                e=np.sum(x**2,axis=1);s=np.abs(x).max(axis=1)
                outputs.append(dict(collection=name,mode=mode,series=f,cells=x.shape[1],energy=e[0],p_energy=emp(e[0],e[1:]),max_abs=s[0],p_max=emp(s[0],s[1:])))
                if f!='omnibus':
                    for j,k in enumerate(WINS):
                        zz=abs(x[0,j])
                        winrows.append(dict(collection=name,mode=mode,series=f,test=k,z=x[0,j],p=emp(zz,np.abs(x[1:,j])),
                                   p_max_in_family=emp(zz,s[1:]),p_max_all=emp(zz,peak[1:])))
            labels=[(f,k) for f,k in TOP if f in Z[name]]
            z=np.column_stack([Z[name][f][:,KEYS.index(k)] for f,k in labels])
            peaks=np.max(np.abs(z),axis=1)
            for j,(f,k) in enumerate(labels):
                zz=abs(z[0,j]);signals.append(dict(collection=name,mode=mode,series=f,test=k,z=z[0,j],
                    p_rotation=emp(zz,abs(z[1:,j])),p_max_in_list=emp(zz,peaks[1:]),tests=len(labels)))
        for left,right in [('core','extra'),('archive','external')]:
            fs=[f for f in ['PROPERTY','VIOLENT','CRIME','CALLS','INJURY'] if f in Z[left] and f in Z[right]]
            for key in fs+['combined']:
                these=[key] if key!='combined' else fs
                a=np.column_stack([Z[left][f][:,:16] for f in these])
                c=np.column_stack([Z[right][f][:,:16] for f in these])
                s=(a*c).sum(1)
                cosine=s/np.sqrt((a*a).sum(1)*(c*c).sum(1))
                transfers.append(dict(left=left,right=right,mode=mode,series=key,ncells=a.shape[1],same=int(np.sum(a[0]*c[0]>0)),
                        dot=s[0],p_transfer=emp(s[0],s[1:]),cosine=cosine[0],p_cosine=emp(cosine[0],cosine[1:])))
    table(pd.DataFrame(outputs),'whole_profile')
    table(pd.DataFrame(signals),'rotations')
    table(pd.DataFrame(transfers),'transfer')
    table(pd.DataFrame(winrows),'rotation_windows')
    print('rotations',N,flush=True)

def disparity():
    # Paired estimates in counts and in scene-specific shares. Epochs are disjoint.
    y=ready(frame('nyc911'),'nyc911');pr={};rows=[]
    for e,tag in [('pre','before'),('post','after')]:
        t=y[periods(y.index)[e]]
        d=Design(t.index,-5,'US','nyc')
        values={}
        for s in ['TRANSIT','INSIDE','OUTSIDE']:
            a=t['RAW_EDP_'+s];den=a+t['RAW_NONEDP_'+s]
            assert (den>0).all()
            values['count_'+s]=a;values['share_'+s]=100*a/den
        a=pd.DataFrame(values)
        res=d.regress(a,['BQ','BQ3','PRE_Q','W4','W10','H8'])
        for k in res:
            for j,p in enumerate(['count','share']):
                v=[elem(res,k,h,d,a.iloc[:,h].sum()) for h in [j,2+j,4+j]]
                for s,item in [('transit',v[0]),('inside',v[1]),('outside',v[2]),('transit_inside',diff(v[0],v[1])),('outside_inside',diff(v[2],v[1]))]:
                    pr[(e,p,s,k)]=item
    for (ep,p,s,k),v in pr.items():
        if ep!='pre':continue
        t=diff(pr['post',p,s,k],v)
        rows.append(dict(metric=p,series=s,test=k,before=v['b'],after=pr['post',p,s,k]['b'],**stats_for(t)))
    a=pd.DataFrame(rows);a['q']=adjust(a.p);table(a,'edp_period_change')
    # Leave-quarter-out diagnostic for the pre-period contrast most directly predicted by SGR.
    pieces=[]
    for ep in ['pre','post']:
        t=y[periods(y.index)[ep]]
        for dropped in np.unique(t.index.to_period('Q')):
            b=t[t.index.to_period('Q')!=dropped]
            d=Design(b.index,-5,'US','nyc')
            v=d.regress(b[['RAW_EDP_TRANSIT','RAW_EDP_INSIDE']],['BQ'])
            a=v['BQ'][0];pieces.append(dict(epoch=ep,drop=str(dropped),transit=a[0],inside=a[1],delta=a[0]-a[1]))
    table(pd.DataFrame(pieces),'edp_leave_quarter')

def decomposition():
    # Exact-day matched sensitivity and event/equal reweighting isolate the effect of weighting.
    by={}; rows=[]; originals=[]
    for db,m in REG.items():
        if m['kind']!='crime' or not eligible(db,'PROPERTY'):continue
        t=frame(db);a=t[t.use==1];y=family_data(db,t)
        x=fitset(db,y[['PROPERTY']],a.index,['H8','H7','BQ','BQ3','PRE_Q'])
        for (_,k),v in x.items():by.setdefault(k,{})[db]=v
    for k,t in by.items():
        core={db for db in t if REG[db]['collection']=='core'}
        extra={db for db in t if REG[db]['collection']=='extra'}
        fresh={db for db in t if REG[db]['collection']=='external'}
        for name,a,b in [('core_to_extra',core,extra),('water_to_inland',WATER,INLAND),('extra_water_to_inland',WATER&extra,INLAND&extra),
                    ('coast_plus_new_to_inland',WATER|fresh,INLAND)]:
            for shape in ['events','equal']:
                def combine(sub):
                    v=[t[n] for n in sorted(sub) if n in t]
                    return pool(v) if shape=='events' else pool(v,np.ones(len(v))/len(v))
                u=combine(a);v=combine(b)
                rows.append(dict(test=k,comparison=name,weight=shape,first=u['b'],second=v['b'],**stats_for(diff(v,u))))
    tab=pd.DataFrame(rows);tab['q']=adjust(tab.p);table(tab,'geography_weights')

def calendar_audit():
    cycles=[]
    for tz in [2,-5]:
        a=cal(tz).loc['2001':'2025']
        for key in ['bq','aq','bs','as_']:
            f=a[a[key].astype(bool)].copy()
            offset=f.off.astype(int)%7-3
            for j,n in offset.value_counts().items():
                cycles.append(dict(tz=tz,trigger=key,offset=int(j),days=int(n),total=len(f)))
    table(pd.DataFrame(cycles),'wave_offsets')

if __name__=='__main__':
    calendar_audit();disparity();decomposition();rotate()
