"""Cross-source estimates, tests fixed before new outcomes, and sensitivity experiments."""
from model import *
REG=jread(D/'registry.json')
WAS=set(jread(D/'previous_eligibility.json'))
FAMILIES=['PROPERTY','VIOLENT','CRIME','CALLS','INJURY','CRASH']
ENDPOINT={'PROPERTY':'PROPERTY','VIOLENT':'VIOLENT','CRIME':'ALL','CALLS':'ALL','INJURY':'INJURY','CRASH':'ALL'}
PRIMARY=['H6','H7','H8','H2c','BQ','BQ3','PRE_Q','H1','ACTIVE','P23','P23SIN']
SETS=['core','extra','archive','external','all']
WATER=set('chicago la nyc sf sf2018 seattle buffalo oakland norfolk'.split())
INLAND=set('austin dallas kansascity cincinnati cosprings'.split())
COHORTS={'core':{'core'},'extra':{'extra'},'archive':{'core','extra'},'external':{'external'},'all':{'core','extra','external'}}
TESTS=[('H6',['VIOLENT','CALLS','INJURY'],'H6',1),('H7p',['PROPERTY'],'H7',1),('H7a',['CRIME'],'H7',1),('H8',['PROPERTY'],'H8',-1),('H2c',['VIOLENT'],'H2c',1),('BQ',['PROPERTY'],'BQ',-1)]

def names(db):
    return {'crime':['PROPERTY','VIOLENT','CRIME'],'calls':['CALLS'],'crash':['INJURY','CRASH']}[REG[db]['kind']]
def eligible(db,fam):
    return REG[db]['collection']=='external' or db+'|'+ENDPOINT[fam] in WAS
def family_data(db,t,legacy=False):
    ans={}
    for f in names(db):
        if f=='CRIME' and db=='toronto':continue
        if f=='CRASH' and db in ('france','britain'):continue
        k=ENDPOINT[f]
        if k not in t:continue
        if REG[db]['collection']=='core':
            if not legacy and 'RAW_'+k in t:k='RAW_'+k
            if legacy and db=='nyc911' and f=='CALLS':k='OLD_ALL'
        ans[f]=t[k]
    return pd.DataFrame(ans)

def covariates(meta,mode):
    return dict(tz=meta['tz'],country=meta['country'],weather=meta['weather'] if mode not in ('drymodel','bare','external','short0','nodom0') else None,
                mode={'short0':'short','nodom0':'no_dom'}.get(mode,mode),civil=mode=='civil',kp=mode=='geo')

def fitset(db,y,idx,keys,mode='full',rain=False):
    meta=REG[db];data=y.loc[idx]
    if len(data)<300 or len(set(data.index.to_period('Q')))<5:return {}
    data=data.loc[:,data.notna().all()&(data.sum()>0)]
    if data.shape[1]==0:return {}
    d=Design(idx,**covariates(meta,mode))
    if rain:
        # Main exposure + exposure-by-precipitation. H6 has two sector indicators.
        extra={}
        for k in keys:
            x,h=d.features(k);joint=x*d.rain[:,None]
            extra[k]=(np.column_stack((x,joint)),np.r_[np.zeros(len(h)),h])
        fit=d.regress(data,keys,extra=extra)
    else:fit=d.regress(data,keys)
    totals=data.sum().to_numpy()
    return {(f,k):elem(fit,k,j,d,totals[j]) for j,f in enumerate(data) for k in fit}

def summarize(dct,cut,with_pooled=True):
    items=[a for db,a in dct.items() if db in cut]
    if not items:return None
    return pool(items) if with_pooled else pool(items,np.repeat(1/len(items),len(items)))

def calc():
    bag={}; rows=[]; panel={}; singles=[];geodata=[]; audits=[]
    for db,m in REG.items():
        t=frame(db); y=family_data(db,t);use=t.use.eq(1).to_numpy()
        idx=t.index; ei=era(idx);dates=idx[use]
        assert int(use.sum())==m['days']
        clock=(idx.year!=2020) if db=='nyc911' else np.ones(len(idx),dtype=bool)
        base=fitset(db,y,dates,FLAGS+WINS)
        assert all((f,'H6') in base for f in y if eligible(db,f)),db
        for f in y:
            audits.append(dict(db=db,series=f,mean=y.loc[dates,f].mean(),eligible=eligible(db,f),days=len(dates),sum=y.loc[dates,f].sum(),
                         valid_days=y.loc[dates,f].count(),eligible_primary=(m['collection']=='external' and db!='sd_fire' and y.loc[dates,f].mean()>=5)))
        def put(mode,est,extras=False):
            for (f,k),a in est.items():
                if not np.isfinite(a['b']):continue
                row=dict(db=db,collection=m['collection'],series=f,variant=mode,test=k,**detail(a))
                if extras:
                    singles.append(row);continue
                rows.append(row)
                bag.setdefault((mode,f,k),{})[db]=a
        put('main',base)
        if m['collection']!='external':
            for mode in ['drymodel','geo','short','bare','civil']:
                put(mode,fitset(db,y,dates,PRIMARY,mode))
            put('rain_delta',fitset(db,y,dates,['H6','H8','BQ','H2c','H7','BQ3'],'full',True))
        else:
            for mode in ['civil','short0','bare','nodom0']:
                put(mode,fitset(db,y,dates,PRIMARY,mode))
        if m['collection']=='core':
            put('legacy_units',fitset(db,family_data(db,t,legacy=True),dates,PRIMARY))
        if m['kind']=='crime' and m['collection']=='extra':
            yalt=pd.DataFrame({'PROPERTY':t.PROP_INCL_FROM_CAR},index=idx)
            put('from_car',fitset(db,yalt,dates,PRIMARY))
            if 'THEFT_ENTRY' in t:put('narrow',fitset(db,pd.DataFrame({'PROPERTY':t.THEFT_ENTRY}),dates,PRIMARY))
        for e in [1,2,3]:
            put('era'+str(e),fitset(db,y,idx[use&(ei==e)],PRIMARY))
        if db in ('britain','france'):
            if db=='britain':
                for tag,mask in [('earlyGB',idx.year<2001),('lateGB',idx.year>=2001)]:
                    put(tag,fitset(db,y,idx[use&mask],PRIMARY))
            for tag,mask in [('non_easter',~idx.month.isin([3,4,5])),('from2005',idx.year>=2005)]:
                put(tag,fitset(db,y,idx[use&mask],PRIMARY))
        if db=='nyc':
            a=fitset(db,y,idx[ei!=0],PRIMARY)
            put('nyc_edges',a)
        if db=='la':
            put('la_skip_2015',fitset(db,y,idx[use&(idx.year!=2015)],PRIMARY))
        if db in ('nyc','la','sf2018','sandiego'):
            suffix=['_SAME','_LATE','_REPORT'] if db!='sandiego' else ['_APPROVED']
            aux={f+sf:t[f+sf] for f in ('PROPERTY','VIOLENT') for sf in suffix if f+sf in t}
            z=fitset(db,pd.DataFrame(aux),dates,PRIMARY)
            put('record_clock',z,True)
            for f in ('PROPERTY','VIOLENT'):
                for k in PRIMARY:
                    for sf in ('_REPORT','_APPROVED'):
                        if (f+sf,k) in z:
                            put('record_clock',{(f+sf+'_minus_occurrence',k):diff(z[(f+sf,k)],base[(f,k)])},True)
        for f in y:
            cols=[ENDPOINT[f]+s for s in ('_DAY','_NIGHT')]
            if not all(c in t for c in cols):continue
            chosen=idx[use&clock&t[cols].notna().all(axis=1)]
            temp=pd.DataFrame({'day':t[cols[0]],'night':t[cols[1]]})
            z=fitset(db,temp,chosen,PRIMARY)
            for k in PRIMARY:
                if ('day',k) not in z or ('night',k) not in z: continue
                dy,ni=z['day',k],z['night',k]
                for name,a in [('day',dy),('night',ni),('night_day',diff(ni,dy))]:
                    if name=='night_day':a.update(n=dy['n'],n1=dy['n1'],n0=dy['n0'])
                    put(name,{(f,k):a})
        if db in ('britain','france'):
            cols=['DAYLIGHT','LIT','UNLIT','URBAN','RURAL']
            # Limit the scene contrasts to calendar years in which the numerator is actually coded.
            for tests in [cols[:3],cols[3:]]:
                legal=t[tests].groupby(idx.year).transform('sum').min(axis=1)>100
                valid=idx[use&legal]
                z=fitset(db,t[tests],valid,PRIMARY)
                put('scene',z,True)
                for k in PRIMARY:
                    for r,l in ([('UNLIT','LIT'),('LIT','DAYLIGHT'),('UNLIT','DAYLIGHT')] if len(tests)==3 else [('URBAN','RURAL')]):
                        if (r,k) in z and (l,k) in z:put('scene',{(r+'_minus_'+l,k):diff(z[r,k],z[l,k])},True)
        if m['kind']=='crime' and m['collection']!='external' and 'PROPERTY' in y and eligible(db,'PROPERTY'):
            panel[db]=(m,y,dates)
        print('fitted',db,len(dates),flush=True)

    # Freeze identical dates across every pair of old and additional cities with >= 730 overlap days.
    # This is a sensitivity paired comparison, not 65 independent replications.
    matched={}; matchpairs=[]
    for a,(ma,ya,da) in panel.items():
        if ma['collection']!='core':continue
        for b,(mb,yb,dbi) in panel.items():
            if mb['collection']!='extra':continue
            ii=da.intersection(dbi)
            if len(ii)<730:continue
            f1=fitset(a,ya[['PROPERTY']],ii,['H8','BQ','BQ3','PRE_Q','H7'])
            f2=fitset(b,yb[['PROPERTY']],ii,['H8','BQ','BQ3','PRE_Q','H7'])
            for (f,k),o in f1.items():
                u=f2[(f,k)]
                matchpairs.append(dict(core=a,extra=b,test=k,days=len(ii),core_effect=o['b'],extra_effect=u['b'],delta=u['b']-o['b']))
                matched.setdefault(k,[]).append((o,u))
    out=[]; joint=[]
    def roll(label,mode,f,k,bag1):
        if not bag1:return
        aa=list(bag1.values());p=pool(aa);eq=pool(aa,np.ones(len(aa))/len(aa))
        leave=[pool(aa[:j]+aa[j+1:])['b'] for j in range(len(aa))] if len(aa)>1 else [np.nan]
        out.append(dict(collection=label,variant=mode,series=f,test=k,k=len(aa),positive=sum(v['b']>0 for v in aa),negative=sum(v['b']<0 for v in aa),
                  **detail(p),equal_effect=eq['b'],equal_p=stats_for(eq)['p'],drop_min=min(leave),drop_max=max(leave),year_p=stats_for(p,True)['p']))
        if k=='P23' and mode=='main':
            ss=bag[mode,f,'P23SIN'];aa=[ss[j] for j in bag1]
            joint.append(dict(collection=label,variant=mode,series=f,**phasefit(p,pool(aa))))
    for (mode,f,k),a in bag.items():
        for label,types in COHORTS.items():
            if label=='all' and mode not in ['main','day','night','night_day','civil','bare','era1','era2','era3']:continue
            sub={db:v for db,v in a.items() if REG[db]['collection'] in types and eligible(db,f)}
            if mode not in ('nyc_edges','la_skip_2015') and sub:roll(label,mode,f,k,sub)
        if mode=='main':
            roll('extra_all_means',mode,f,k,{db:v for db,v in a.items() if REG[db]['collection']=='extra'})
            if f=='PROPERTY':
                for label,region in [('water_proxy',WATER),('inland_proxy',INLAND)]:
                    roll(label,mode,f,k,{db:v for db,v in a.items() if db in region and eligible(db,f)})
                if k in PRIMARY:
                    for tag in ['nyc_edges','la_skip_2015']:
                        b={db:v for db,v in a.items() if REG[db]['collection']=='core'}
                        b.update(bag[tag,f,k]);roll('core',tag,f,k,b)
    for k,pairs in matched.items():
        av=[pool(list(ele),np.ones(len(ele))/len(ele)) for ele in zip(*pairs)]
        for name,p in zip(['matched_core','matched_extra','matched_delta'],[*av,diff(av[1],av[0])]):
            out.append(dict(collection=name,variant='main',series='PROPERTY',test=k,k=len(pairs),**detail(p)))
    for f in ('PROPERTY','VIOLENT','CRIME','CALLS'):
        for k in PRIMARY:
            a=bag['main',f,k]
            for label,r0,r1 in [('extra_minus_core',{j for j in a if REG[j]['collection']=='core'},{j for j in a if REG[j]['collection']=='extra'}),
                     ('water_minus_inland',INLAND,WATER)]:
                if f!='PROPERTY' and label=='water_minus_inland':continue
                v=[summarize(a,{db for db in cut if eligible(db,f)}) for cut in (r0,r1)]
                if all(v):
                    u=diff(v[1],v[0])
                    out.append(dict(collection=label,variant='main',series=f,test=k,k=len(r0)+len(r1),**detail(u)))
    # Directional tests on independent material; rows for the archive are replications of the analysis, not confirmations.
    main=[]
    for tag in ['external','ext_with_fire','ext_short','ext_civil','ext_no_dom','ext_equal','core','extra','archive','archive_nowx','all']:
        mode={'ext_short':'short0','ext_civil':'civil','ext_no_dom':'nodom0','archive_nowx':'drymodel'}.get(tag,'main')
        sources=COHORTS[tag] if tag in COHORTS else (COHORTS['archive'] if tag=='archive_nowx' else COHORTS['external'])
        group=[]
        for name,fs,k,sign in TESTS:
            a={db:v for f in fs for db,v in bag[mode,f,k].items()
               if REG[db]['collection'] in sources and eligible(db,f) and (tag!='external' or db!='sd_fire')
               and (not tag.startswith('ext_') or db!='sd_fire' or tag=='ext_with_fire') and v['total']/v['n']>=5}
            if not a:
                group.append(dict(collection=tag,test=name,k=0,one_sided=1.));continue
            items=list(a.values())
            p=pool(items,np.ones(len(a))/len(a)) if tag=='ext_equal' else pool(items)
            result=stats_for(p); ann=stats_for(p,True)
            one=stats.t.sf(sign*p['b']/result['se'],result['clusters']-1)
            group.append(dict(collection=tag,test=name,sign=sign,**detail(p),one_sided=float(one),
               annual_se=ann['se'],annual_p=float(stats.t.sf(sign*p['b']/ann['se'],ann['clusters']-1)),k=len(a),agree=sum(v['b']*sign>0 for v in items),
               wild_p=wild(p,sign) if tag in ('external','ext_with_fire','archive','all') else None,dbs=';'.join(a)))
        adj=adjust([v['one_sided'] for v in group],'holm')
        for u,v in zip(group,adj):u['holm6']=v
        main+=group
    table(pd.DataFrame(main),'confirm');table(pd.DataFrame(rows),'sources')
    table(pd.DataFrame(out),'contrasts');table(pd.DataFrame(joint),'harmonics')
    table(pd.DataFrame(singles),'scene_clocks');table(pd.DataFrame(audits),'eligibility')
    table(pd.DataFrame(matchpairs),'common_dates')
    print(pd.DataFrame(main).loc[lambda x:x.collection=='external',['test','effect','low','high','one_sided','holm6','wild_p','dbs']].round(5).to_string(index=False))

if __name__=='__main__':calc()
