"""Build the independent daily panel. Source files and calendars are never overwritten."""
from pathlib import Path
import pandas as pd,numpy as np,sys,os,re,json,ast,shutil,importlib.util
R=Path(__file__).resolve().parents[1];P=R.parent
D=R/'data';A=D/'daily'; A.mkdir(parents=True,exist_ok=True)
OUT=R/'outputs';OUT.mkdir(exist_ok=True)
RAW=D/'raw_daily';EXT=D/'external_daily'
OLD=P/'data'/'interim';EX=P/'signal'/'cache'/'extra'
GD=P/'results'/'google'/'google_trends_output'
B=Path(os.environ.get('SGR_BASES',P/'BASES'))

def writej(file,v):
    file.write_text(json.dumps(v,ensure_ascii=False,indent=1,default=str,allow_nan=False),encoding='utf8')
def readj(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def load(f):return pd.read_csv(f,index_col=0,parse_dates=[0]).sort_index()
def literal(path,name):
    src=ast.parse(path.read_text(encoding='utf-8-sig'))
    return ast.literal_eval(next(node.value for node in src.body if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')==name))

def qcmask(df,db,collection):
    idx=df.index
    cnt=df.RAW_ALL if collection=='core' and 'RAW_ALL' in df else df.ALL
    ym=idx.to_period('M')
    yr=idx.year
    month=cnt.groupby(ym).agg(['size','count','sum','mean'])
    month['expected']=month.index.days_in_month
    med=month['mean'].rolling(13,center=True,min_periods=4).median()
    month['relative']=month['mean']/med
    # Data-level failures, not days with unusually high outcomes or lunar dates.
    short=cnt<.15*cnt.rolling(61,center=True,min_periods=15).median()
    outage=(short&(short.shift(1,fill_value=False)|short.shift(-1,fill_value=False))).groupby(ym).any()
    month['missing']=month['count']!=month['expected']
    month['outage']=outage
    month['volume']=(month.relative<.5)|(month.relative>2)|(month['mean']<=0)
    ymean=cnt.groupby(yr).mean(); toy=ymean[ymean<.3*ymean.median()].index
    month['sparse_year']=month.index.year.isin(toy)
    month['edge']=(month.index.year.isin([2008,2023]) if db=='nyc' else False)
    month['pause']=(month.index>=pd.Period('2020-03'))&(month.index<=pd.Period('2021-06'))
    month['ok']=~month[['missing','outage','volume','sparse_year','edge','pause']].any(axis=1)
    month['db']=db
    return month.reset_index(names='month'),month.ok.reindex(ym).to_numpy()

def save(db,df,collection,kind,tz,weather,country,what,datefield,**extra):
    assert df.index.is_unique and df.columns.is_unique
    end=min(pd.Timestamp('2025-12-31'),df.index.max()+pd.offsets.MonthEnd(0))
    idx=pd.date_range(df.index.min().replace(day=1),end)
    df=df.reindex(idx).copy()
    m,good=qcmask(df,db,collection)
    if collection=='external':
        annual=df.ALL.groupby(idx.year).count()
        # 31 December missing in every SD dispatch year: five almost-full years, December removed.
        assert (annual>=360).sum()>=3
    df.insert(0,'use',good.astype(int))
    df.index.name='date';df.to_csv(A/(db+'.csv'),float_format='%.9g')
    md=dict(db=db,collection=collection,kind=kind,tz=tz,weather=weather,country=country,unit=what,date_field=datefield,
      first=idx[good].min().strftime('%Y-%m-%d'),last=idx[good].max().strftime('%Y-%m-%d'),days=int(good.sum()),
      n=int((df.RAW_ALL if collection=='core' and 'RAW_ALL' in df else df.ALL)[good].sum()),n_months_excluded=int((~m.ok&~m.pause).sum()),series=df.columns[1:].tolist(),**extra)
    REG[db]=md;MONTHS.append(m)

def core():
    sem=literal(P/'src'/'verdict.py','SEMANTIC_MAP')
    police=literal(P/'signal'/'panel.py','POLICE_INITIATED')
    codes=pd.read_csv(P/'docs'/'semantic_map_single.tsv',sep='\t',encoding='utf-8-sig').drop(columns='emoji')
    codes.to_csv(D/'dictionary_single.csv',index=False)
    writej(D/'dictionary_crime.json',sem)
    details=readj(P/'results'/'table.json')
    oldrows=[{k:r.get(k) for k in ('id','source','code','label_ru','family_ru','epoch','trigger','lag','tier','value','effect_type')} for r in details]
    for r in oldrows:
        if r['source']=='single_db' and r['code'].endswith('...'):
            keys=pd.read_csv(OLD/'nyc_911_daily.csv',nrows=0).columns
            match=[k for k in keys if k.startswith(r['code'][:-3])]
            assert len(match)==1
            r['short_code']=r['code'];r['code']=match[0]
    writej(D/'reference_rows.json',oldrows)
    assert len({r['id'] for r in oldrows})==len(oldrows)
    for db,f,city,tz,w,unit in [
         ('chicago','chicago','Chicago',-6,'chicago','Police case'),
         ('la','la','LA',-8,'la','Recorded offence'),
         ('nyc','nyc_crime','NYC',-5,'nyc','Complaint, earliest possible date'),
         ('philly','philly','Philly',-5,'philly','Police dispatch'),
         ('sf','sf','SF',-8,'sf','Historical offence, not a merged SF series'),
         ('nyc911','nyc_911',None,-5,'nyc','Filtered CAD events; distinct event ID per day'),
         ('nycems','nyc_ems',None,-5,'nyc','Dispatch; final call type')]:
        a=load(OLD/(f+'_daily.csv'));meta=readj(RAW/(db+'.json'))
        raw=load(RAW/(db+'.csv')).reindex(a.index)
        cols={}; G={'ALL':list(a.columns)}
        if city:
            for fn,mp in sem.items():
                k={'PROPERTY_CRIME':'PROPERTY','AGGRESSION_TOTAL':'VIOLENT'}.get(fn,fn)
                use=[c for c in mp.get(city,[]) if c in a]
                if use:G[k]=use
        elif db=='nyc911':
            G['ALL']=[c for c in a if not c.startswith(police)]
        else:
            G['PSYCH']=[c for c in ['EDP','EDPC','EDPE','EDPM','EDPT','T-EDP'] if c in a]
        for k,v in G.items():cols[k]=a[v].sum(axis=1,min_count=1)
        if not city:
            labels=codes[codes.db_name==f.upper()]
            for row in labels.itertuples():
                if row.code in a:cols[row.code]=a[row.code]
            for row in oldrows:
                if row['source']=='single_db' and row['code'] in a:cols[row['code']]=a[row['code']]
        df=pd.DataFrame(cols)
        for key in ('ALL','PROPERTY','VIOLENT','PSYCH'):
            if key in df and key in raw:
                diff=raw[key]-df[key]
                COMP.append(dict(db=db,series=key,from_date=a.index.min().date(),to_date=a.index.max().date(),
                       old=int(df[key].sum()),rebuilt=int(raw[key].sum()),days_different=int((diff!=0).sum()),net=int(diff.sum())))
        if db=='nyc911':
            df['OLD_ALL']=df.ALL
            df['ALL']=raw.ALL
            for c in ('INSIDE','TRANSIT','OUTSIDE'):
                k='AMBULANCE CASE: EDP/'+c
                COMP.append(dict(db=db,series=k,from_date=a.index.min().date(),to_date=a.index.max().date(),old=int(df[k].sum()),rebuilt=int(raw['EDP_'+c].sum()),days_different=int((df[k]!=raw['EDP_'+c]).sum()),net=int(raw['EDP_'+c].sum()-df[k].sum())))
        for k in raw:
            if k=='with_hour':continue
            name='RAW_'+k if k in df or k.startswith(('NONEDP','EDP_','ASSAULT_')) else k
            df[name]=raw[k]
            if k.endswith(('_DAY','_NIGHT')):
                # Some exports encode an entire year as 00:00. Do not let that year enter clock tests.
                bad=(raw.with_hour<.97*raw.ALL)|(raw.ALL_NIGHT>.95*raw.ALL)
                if db=='nyc911':bad|=df.index.year==2020
                df.loc[bad,name]=np.nan
        save(db,df,'core','crime' if city else 'calls',tz,w,'US',unit,meta['fields'][0],groups=G)

def previous():
    reg=readj(EX/'registry.json')
    # Read the trusted local downloader's registry declarations; it has no calls on import.
    src=(P/'signal'/'fetch_extra.py').read_text(encoding='utf8')
    decl=src[src.index('NOLA_IDS ='):src.index('PROP_KW =')]
    env={};exec(decl,env); specs=env['SRC']
    # Preserve earlier series eligibility separately from the current completeness rule.
    used=set(re.findall(r'^([a-z0-9_]+\|[A-Z_]+)\s+', (P/'signal'/'cache'/'run_panel.log').read_text(encoding='utf8',errors='replace'),flags=re.M))
    writej(D/'previous_eligibility.json',sorted(used))
    writej(D/'previous_queries.json',specs)
    for db,cfg in reg.items():
        a=load(EX/cfg['file']); spec=specs[db];g=cfg['groups']
        df=pd.DataFrame({k:a[v if v!='*' else list(a)].sum(axis=1,min_count=1) for k,v in g.items() if v})
        if cfg['kind']=='crime':
            # Sensitivity: narrow theft/burglary without damage, plus variant retaining theft FROM vehicle.
            p=[c for c in g['PROPERTY'] if not re.search(r'DAMAGE|VANDAL|MISCHIEF|DESTRUCTION|STOLEN',c)]
            if p:df['THEFT_ENTRY']=a[p].sum(axis=1,min_count=1)
            add=[c for c in a if re.search(r'THEFT FROM (?:MOTOR )?(?:VEH|AUTO)|THEFT OF (?:MOTOR )?VEHICLE PARTS|BURGLARY OF (?:MOTOR )?VEH|THEFT/PROPERTY FROM AUTO|THEFT FROM MV',c) and c not in g['PROPERTY']]
            if add:df['PROP_INCL_FROM_CAR']=df.PROPERTY+a[add].sum(axis=1,min_count=1)
            if 'PROPERTY' in df and not add:df['PROP_INCL_FROM_CAR']=df.PROPERTY
            g['added_from_car']=add;g['theft_entry']=p
        if db in ('sf_fire','sf2018'):
            v=load(RAW/(db+'.csv')).reindex(df.index)
            for k in ['ALL','PROPERTY','VIOLENT']:
                if k in v and k in df:
                    common=(df.index<'2026-01-01')&v.ALL.notna()
                    COMP.append(dict(db=db,series=k,from_date=v.index[common].min().date(),to_date=v.index[common].max().date(),old=int(df[k][common].sum()),rebuilt=int(v[k][common].sum()),days_different=int((v[k][common]!=df[k][common]).sum()),net=int((v[k]-df[k])[common].sum())))
            for k in v:
                if k!='with_hour':df['RAW_'+k if k in df else k]=v[k]
        save(db,df,'extra',cfg['kind'],cfg['tz'],cfg['weather'],'US','Previously downloaded daily category counts, not re-deduplicated',spec['date'],groups=g)

def new():
    for db,kind,tz,co,date in [('toronto','crime',-5,'CA','OCC_YEAR + OCC_DOY'),('boston','crime',-5,'US','OCCURRED_ON_DATE'),
          ('sandiego','crime',-8,'US','occured_on'),('sd_fire','calls',-8,'US','date_response'),('france','crash',1,'FR','an + mois + jour'),('britain','crash',0,'GB','date')]:
        a=load(EXT/(db+'.csv'))
        md=readj(EXT/(db+'.json'))
        save(db,a,'external',kind,tz,None,co,md['unit'],date)

def aux():
    sub=D/'weather';sub.mkdir(exist_ok=True)
    for p in (P/'signal'/'cache').glob('weather_*.csv'):
        shutil.copyfile(p,sub/p.name)
    k=pd.read_csv(B/'Kp_ap_Ap_SN_F107_since_1932.txt',sep=r'\s+',header=None,comment='#')
    idx=pd.to_datetime(dict(year=k[0],month=k[1],day=k[2]))
    x=pd.DataFrame(dict(date=idx,Ap=k[23],Kp_mean=k.iloc[:,7:15].where(k.iloc[:,7:15]>=0).mean(axis=1)))
    x[x.date>='1979-01-01'].to_csv(sub/'geomagnetic.csv',index=False,float_format='%.4f')

def google():
    meta=pd.read_csv(GD/'keywords_metadata.csv')
    assert len(meta)==meta.keyword.nunique()
    conf=readj(GD/'download_state.json')['config']
    assert conf['geo']=='US-NY'
    writej(D/'trends_config.json',conf)
    vals={}; independent={}; info=[]
    for row in meta.itertuples():
        f=GD/'keyword_series'/row.file_name
        t=pd.read_csv(f,parse_dates=['date']).set_index('date').sort_index()
        assert t.index.is_unique and set(t.keyword)=={row.keyword}
        vals[row.keyword]=t.value
        raw=GD/'raw_window_cache'/(f.stem+'.cache.json')
        scores=[];bad=0
        if raw.exists():
            w=readj(raw)
            for name,entry in w.items():
                if entry.get('status')!='ok' or len(entry.get('dates',[]))<10:bad+=1;continue
                v=pd.Series(entry['values'],index=pd.to_datetime(entry['dates']),dtype='float64')
                if v.std()>0:scores.append((v-v.mean())/v.std())
                else:bad+=1
            if scores:
                z=pd.concat(scores).groupby(level=0).mean()
                independent[row.keyword]=z
        info.append(dict(keyword=row.keyword,group=row.group,n=len(t),first=str(t.index[0].date()),last=str(t.index[-1].date()),zero=float(t.value.eq(0).mean()),original_keep=bool(row.kept_by_mean_filter),
                         cache=raw.exists(),segments_ok=len(scores),segments_bad=bad,alt_days=len(independent.get(row.keyword,[]))))
    g=pd.DataFrame(vals);g.index.name='date';g.to_csv(A/'google.csv',float_format='%.7g')
    z=pd.DataFrame(independent);z.index.name='date';z.to_csv(A/'google_unlinked.csv',float_format='%.7g')
    pd.DataFrame(info).to_csv(D/'google_inventory.csv',index=False,float_format='%.6f')
    print('google',g.shape,z.shape,flush=True)

REG={};MONTHS=[];COMP=[]
if __name__=='__main__':
    core();previous();new();aux();google()
    writej(D/'registry.json',REG)
    pd.DataFrame([{k:v for k,v in m.items() if k not in ('series','groups')} for m in REG.values()]).to_csv(OUT/'coverage.csv',index=False)
    pd.concat(MONTHS,ignore_index=True).to_csv(OUT/'coverage_months.csv',index=False,float_format='%.4f')
    pd.DataFrame(COMP).to_csv(OUT/'raw_vs_previous.csv',index=False)
    print('databases:',len(REG),'previous eligibility:',len(readj(D/'previous_eligibility.json')))
