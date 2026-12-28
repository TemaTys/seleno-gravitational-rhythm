"""Process the six new sources without sending or exporting individual records."""
import sys,json,glob,re
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[1]
IN=R/'_download';D=R/'data'/'external_daily';D.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'_lib'))

def counts(d,h,values):
    n=pd.DataFrame(index=d)
    for nm,v in values.items():
        v=np.asarray(v,dtype=np.int32)
        n[nm]=v
        if h is not None:
            n[nm+'_DAY']=v*np.asarray((h>=10)&(h<=16))
            n[nm+'_NIGHT']=v*np.asarray(((h>=19)&(h<=23))|((h>=0)&(h<=3)))
    if h is not None:n['with_hour']=np.asarray((h>=0)&(h<=23),dtype=np.int32)
    return n.groupby(level=0).sum()

def save(db,a,meta):
    f=a.sort_index().astype('int64')
    assert f.index.is_unique and f.index.notna().all()
    f.index.name='date'
    meta.update(first=str(f.index.min().date()),last=str(f.index.max().date()),days=len(f),rows_by_year={int(k):int(v) for k,v in f['ALL'].groupby(f.index.year).sum().items()},days_missing=len(pd.date_range(f.index.min(),f.index.max()).difference(f.index)))
    f.to_csv(D/(db+'.csv'))
    (D/(db+'.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2,default=int),encoding='utf8')
    print(db,f.shape,meta['first'],meta['last'],meta['days_missing'],'missing',f.ALL.sum(),flush=True)

def toronto():
    def part(y):
        d=json.loads((IN/f'tor{y}.json').read_bytes())
        assert not d.get('exceededTransferLimit')
        t=pd.DataFrame([f['attributes'] for f in d['features']])
        assert (t.OCC_YEAR.astype(int)==y).all()
        t['date']=pd.Timestamp(y,1,1)+pd.to_timedelta(t.OCC_DOY.astype(int)-1,'D')
        assert (t.date.dt.year==y).all()
        return t.pivot(index='date',columns='CSI_CATEGORY',values='n').fillna(0)
    a=pd.concat([part(y) for y in range(2014,2026)])
    assert len(a.columns)==5
    b=pd.DataFrame(dict(ALL=a.sum(axis=1),VIOLENT=a.Assault,PROPERTY=a['Break and Enter']+a['Theft Over'],BURGLARY=a['Break and Enter'],CAR=a['Auto Theft'],ROBBERY=a.Robbery))
    save('toronto',b,dict(unit='CSI rows by OCC_YEAR + OCC_DOY; no report-date filter in query, archive defined by reports; ALL limited to five CSI, not H7a.',labels=list(a.columns)))

def boston():
    cols=['INCIDENT_NUMBER','OCCURRED_ON_DATE','OFFENSE_CODE','OFFENSE_DESCRIPTION','HOUR']
    ts=[pd.read_csv(f,encoding='latin1',dtype=str,usecols=cols) for f in sorted(IN.glob('bos*.csv'))]
    assert len(ts)==9
    t=pd.concat(ts,ignore_index=True);n=len(t)
    t['date']=pd.to_datetime(t.OCCURRED_ON_DATE.str[:10],format='%Y-%m-%d',errors='coerce')
    t=t.loc[t.date.dt.year.between(2016,2025)].copy()
    raw=len(t)
    t=t.drop_duplicates(subset=['INCIDENT_NUMBER','OCCURRED_ON_DATE','OFFENSE_CODE'])
    co=t.OFFENSE_DESCRIPTION.fillna('').str.strip().str.upper()
    prop=co.str.match(r'^(LARCENY|BURGLARY|VANDALISM|BREAKING AND ENTERING|SHOPLIFTING)')
    viol=co.str.match(r'^(ASSAULT|MURDER|HOMICIDE|A&B|ASSLT)')&~co.str.contains('SEXUAL')
    # ALL is the broad police incident stream, includes non-penal calls.
    a=counts(t.date,pd.to_numeric(t.HOUR,errors='coerce'),dict(ALL=np.ones(len(t)),VIOLENT=viol,PROPERTY=prop,BURGLARY=co.str.startswith('BURGLARY')))
    save('boston',a,dict(unit='Incident number x OCCURRED_ON_DATE x offense code; local date and HOUR exactly as recorded',read=n,full_years=raw,duplicates=raw-len(t),property=sorted(set(co[prop])),violent=sorted(set(co[viol]))))

def sd():
    def part(y):
        t=pd.read_csv(IN/f'sd{y}.csv',dtype=str,usecols=['occured_on','approved_on','ibr_offense','nibrs_uniq'])
        assert t.nibrs_uniq.nunique()==len(t)
        d=pd.to_datetime(t.occured_on,format='%Y-%m-%d'); assert (d.dt.year==y).all()
        c=t.ibr_offense.fillna('')
        prop=c.str.startswith('23')|c.isin(['220','290']);viol=c.isin(['13A','13B','09A'])
        b=dict(ALL=np.ones(len(t)),PROPERTY=prop,VIOLENT=viol,BURGLARY=c=='220',CAR=c=='240',ROBBERY=c=='120')
        return counts(d,None,b)
    # Approval is a different clock. Reindex all years together for inter-year approvals.
    years=range(2021,2026); a=pd.concat([part(y) for y in years])
    aux=[]
    for y in years:
        t=pd.read_csv(IN/f'sd{y}.csv',dtype=str,usecols=['approved_on','ibr_offense'])
        c=t.ibr_offense.fillna('');rp=pd.to_datetime(t.approved_on.str[:10],errors='coerce')
        aux.append(counts(rp,None,dict(ALL=np.ones(len(t)),PROPERTY=c.str.startswith('23')|c.isin(['220','290']),VIOLENT=c.isin(['13A','13B','09A']))))
    a=a.join(pd.concat(aux).groupby(level=0).sum().add_suffix('_APPROVED'),how='left').fillna(0)
    save('sandiego',a,dict(unit='nibrs_uniq / occured_on, not approved_on',property='220 23A-H 290',violent='09A 13A 13B'))

def sdfire():
    def part(y):
        a=pd.read_csv(IN/f'fire{y}.csv',usecols=['date_response','call_category'],dtype=str)
        dt=pd.to_datetime(a.date_response,errors='raise')
        assert (dt.dt.year==y).all()
        return counts(dt.dt.normalize(),dt.dt.hour,dict(ALL=np.ones(len(a))))
    a=pd.concat([part(y) for y in range(2021,2026)])
    save('sd_fire',a,dict(unit='published rows by date_response; no call ID in public file, no inferred deduplication'))

def fr():
    logs=[]; parts=[]
    for y in range(2005,2026):
        t=pd.read_csv(IN/f'fr{y}.csv',sep=';' if y>=2019 else ('\t' if y==2009 else ','),dtype=str,encoding='latin1')
        t.columns=[k.lstrip('ï»¿').strip().strip('"') for k in t]
        idcol=t.columns[0]
        n=len(t)
        t=t.drop_duplicates(idcol)
        # Historical DEPs add trailing digit for metropolitan departments. Corsica kept.
        dep=t.dep.str.strip().str.upper()
        m=~dep.str.startswith(('97','98'))
        assert (pd.to_numeric(t.an)%100==y%100).all()
        t=t[m].copy()
        dd=pd.to_datetime(dict(year=np.full(len(t),y),month=t.mois.astype(int),day=t.jour.astype(int)),errors='raise')
        hr=pd.to_numeric(t.hrmn.str.split(':').str[0] if y>=2019 else t.hrmn,errors='coerce')
        if y<2019:hr=hr//100
        lum=pd.to_numeric(t.lum,errors='coerce')
        vals=counts(dd,hr,dict(ALL=np.ones(len(t))))
        z=counts(dd,None,dict(DAYLIGHT=lum==1,LIT=lum==5,UNLIT=lum.isin([3,4]),URBAN=t['agg'].eq('2'),RURAL=t['agg'].eq('1')))
        logs.append(dict(year=y,read=n,duplicates=n-len(m),overseas=int((~m).sum()),invalid_hour=int((~hr.between(0,23)).sum()),metropolitan=len(t)))
        parts.append(vals.join(z))
    a=pd.concat(parts).rename(columns={'ALL_DAY':'INJURY_DAY','ALL_NIGHT':'INJURY_NIGHT'});a['INJURY']=a.ALL
    save('france',a,dict(unit='metropolitan BAAC collision, Num_Acc or Accident_Id; lum=1/5/(3,4), agg=2/1; yr,month,day are local',years=logs))

def gb():
    import duckdb
    con=duckdb.connect()
    con.execute("set memory_limit='4GB';set threads=3;set preserve_insertion_order=false")
    p=(IN/'gb.csv').as_posix().replace("'","''")
    con.execute(f"""create table t as select collision_index as k,try_strptime(date,'%d/%m/%Y')::date as d,
        try_cast(left(time,2) as int) as h,try_cast(light_conditions as int) as l,
        try_cast(urban_or_rural_area as int) as u,try_cast(collision_year as int) as y,
        try_cast(day_of_week as int) as weekday
        from read_csv('{p}',header=true,all_varchar=true,delim=',')""")
    n,u,b,w,h=con.sql("select count(*),count(distinct k),count(*) filter(where d is null or year(d)<>y),count(*) filter(where dayofweek(d)+1<>weekday),count(*) filter(where h is null or h not between 0 and 23) from t").fetchone()
    print('GB rows,distinct,bad date,weekday disagreement,bad hour',n,u,b,w,h,flush=True)
    assert n==u and b==con.sql("select count(*) from t where d is null").fetchone()[0]
    a=con.sql("""select d as date,count(*) as "ALL",count(*) as INJURY,
             count(*) filter(where h between 10 and 16) as INJURY_DAY,
             count(*) filter(where h between 19 and 23 or h between 0 and 3) as INJURY_NIGHT,
             count(*) filter(where h between 0 and 23) as with_hour,
             count(*) filter(where l=1) as DAYLIGHT,count(*) filter(where l=4) as LIT,
             count(*) filter(where l in (5,6)) as UNLIT,
             count(*) filter(where u=1) as URBAN,count(*) filter(where u=2) as RURAL
          from t where y between 1979 and 2025 and year(d)=y group by d order by d""").df().set_index('date')
    save('britain',a,dict(unit='STATS19 collision_index; local date; light=1/4/(5,6); urban_or_rural_area=1/2',rows=n,distinct=u,bad_date=b,bad_hour=h,weekday_disagreement=w))

if __name__=='__main__':
    for fn in (sys.argv[1:] or ['toronto','boston','sd','sdfire','fr','gb']):
        globals()[fn]()
