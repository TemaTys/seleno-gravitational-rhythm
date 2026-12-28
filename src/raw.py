"""Read-only audit of BASES. Only nonidentifying daily tables are persisted."""
import os,sys,csv,ast,json,time,datetime as dt
from pathlib import Path
import pandas as pd, numpy as np
R=Path(__file__).resolve().parents[1]; P=R.parent
sys.path.insert(0,str(R/'_lib'))
import duckdb
B=Path(os.environ.get('SGR_BASES',P/'BASES'))
O=R/'data'/'raw_daily';O.mkdir(parents=True,exist_ok=True)
W=R/'_work';W.mkdir(exist_ok=True)

def const(path,name):
    src=ast.parse(path.read_text(encoding='utf-8-sig'))
    return ast.literal_eval(next(node.value for node in src.body if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')==name))

def q(s):return "'"+str(s).replace("'","''")+"'"
def ls(names):return '('+', '.join(q(n.upper()) for n in names)+')'
def log(*a):print(dt.datetime.now().strftime('%H:%M:%S'),*a,flush=True)
def cases(conds):
    return 'case '+' '.join(f'when {w} then {i}' for i,w in enumerate(conds,1))+' else 0 end'

# glob, date field, format, code, identifier, date of report/creation (if present), time, semantic map
F={
 'chicago':('chicago_base*.csv','date','%Y-%m-%d','primary_type','case_number','','date','Chicago'),
 'la':('LA_Raw*.csv','DATE OCC','%m/%d/%Y','Crm Cd Desc','DR_NO','Date Rptd','TIME OCC','LA'),
 'nyc':('NYC_Raw.csv','CMPLNT_FR_DT','%m/%d/%Y','OFNS_DESC','CMPLNT_NUM','RPT_DT','CMPLNT_FR_TM','NYC'),
 'philly':('Philly_*.csv','dispatch_date','%Y-%m-%d','text_general_code','dc_key','','dispatch_time','Philly'),
 'sf':('SF_base_historical.csv','Date','%m/%d/%Y','Category','PdId','','Time','SF'),
 'sf2018':('SF_base.csv','Incident Date','%Y/%m/%d','Incident Category','Row ID','Report Datetime','Incident Time',''),
 'sf_fire':('Fire_Department*.csv','Call Date','%m/%d/%Y','Call Type','Call Number','','Received DtTm',''),
 'nycems':('EMS_Incident*.csv','INCIDENT_DATETIME','%m/%d/%Y','FINAL_CALL_TYPE','CAD_INCIDENT_ID','','INCIDENT_DATETIME',''),
 'nyc911':('NYPD_Calls*.csv','INCIDENT_DATE','%m/%d/%Y','TYP_DESC','CAD_EVNT_ID','CREATE_DATE','INCIDENT_TIME',''),
}

def sql_for(db,p,j,sm,pol):
    patt,df,fmt,lab,rid,rep,hr,sem=F[db]
    with p.open(encoding='utf-8-sig',newline='') as f:cols=[s.strip() for s in next(csv.reader(f))]
    f=lambda s:'c'+str(cols.index(s))
    names='{'+','.join(f"'c{i}':'VARCHAR'" for i in range(len(cols)))+'}'
    src=f"""read_csv({q(p.as_posix())}, auto_detect=false, header=true, delim=',', quote='"',escape='"',
           columns={names},parallel=true,store_rejects=true,rejects_limit=20000,
           rejects_table='errors{j}',rejects_scan='scans{j}')"""
    date=lambda s:f'try_strptime(left({f(s)},10),{q(fmt)})::date'
    d=date(df); r=date(rep) if rep else 'null::date'
    code=f'upper(trim({f(lab)}))'
    if db=='la':code=f"replace(replace({code},',',''),';','')"
    hh=f"try_cast(split_part({f(hr)},':',1) as int)"
    if db=='nyc911':hh=f"if(contains({f(hr)},'T'),try_cast(substr({f(hr)},12,2) as int),{hh})"
    if db=='chicago':hh=f'try_cast(substr({f(hr)},12,2) as int)'
    if db=='la':hh=f'try_cast({f(hr)} as int)//100'
    if db=='nycems':hh=f"hour(try_strptime({f(hr)},'%m/%d/%Y %I:%M:%S %p'))"
    if db=='sf_fire':hh=f"hour(try_strptime({f(hr)},'%Y %b %d %I:%M:%S %p'))"
    flag='true'; othercol=''
    if sem:
        c=cases(['lbl in '+ls(sm[k][sem]) for k in ('PROPERTY_CRIME','AGGRESSION_TOTAL')])
    elif db=='sf2018':
        othercol=', '+f('Report Type Description')+' as rpt'
        flag="coalesce(upper(rpt) not like '%SUPPLEMENT%',true)"
        c=cases(["lbl in ('LARCENY THEFT','BURGLARY','MALICIOUS MISCHIEF','VANDALISM')","lbl in ('ASSAULT','HOMICIDE')"])
    elif db=='sf_fire': c=cases(["lbl='MEDICAL INCIDENT'","lbl='TRAFFIC COLLISION'","lbl='ALARMS'"])
    elif db=='nycems': c=cases(["lbl in ('EDP','EDPC','EDPE','EDPM','EDPT','T-EDP')","lbl='ARREST'","lbl='HYPTN'","lbl='OTHER'"])
    else:
        flag='not ('+' or '.join('starts_with(lbl,'+q(v)+')' for v in pol)+')'
        c=cases(["lbl='AMBULANCE CASE: EDP/"+x+"'" for x in ('INSIDE','OUTSIDE','TRANSIT')]+
                ["starts_with(lbl,'AMBULANCE CASE:') and ends_with(lbl,'/"+x+"')" for x in ('INSIDE','OUTSIDE','TRANSIT')]+
                ["starts_with(lbl,'ASSAULT') and ends_with(lbl,'/"+x+"')" for x in ('INSIDE','OUTSIDE','TRANSIT')])
    key=f"nullif(trim({f(rid)}),'')"
    if db=='philly':key=f"split_part({key},'.',1)"
    # Hash only to reduce RAM for de-duplication; no keys are exported.
    return f"""select {j}::tinyint as srcnum,d,r,case when h between 0 and 23 then h end::tinyint as hh,
                if(ky is null,null,hash(ky)) as rid,({c})::tinyint as cat,
                coalesce(({flag}),false) as selected, (lbl is not null and lbl!='') as labelled
              from (select {d} as d,{r} as r, {hh} as h, {key} as ky,{code} as lbl{othercol} from {src})"""

def one(db,force=False):
    dest=O/(db+'.csv')
    if dest.exists() and (O/(db+'.json')).exists() and not force:
        log(db,'cached');return
    sm=const(P/'src'/'verdict.py','SEMANTIC_MAP')
    pol=const(P/'signal'/'panel.py','POLICE_INITIATED')
    files=sorted(B.glob(F[db][0]));assert files,db
    con=duckdb.connect()
    con.execute("set threads=3; set memory_limit='7GB';set preserve_insertion_order=false;set temp_directory="+q((W/('temp_'+db)).as_posix()))
    def rows(s):return con.execute(s).fetchall()
    def table(s):return con.execute(s).df()
    meta=dict(name=db,fields=F[db][1:],files=[],read_only=True)
    log(db,'begin',len(files))
    for j,p in enumerate(files):
        query=sql_for(db,p,j,sm,pol)
        con.execute(('create table t as ' if not j else 'insert into t ')+query)
        nr=rows(f'select count(distinct line) from errors{j}')[0][0]
        if nr>100: raise ValueError((db,p.name,nr,'parser rejects; inspect before continuing'))
        meta['files'].append(dict(name=p.name,bytes=p.stat().st_size,rejected_lines=nr,
               reject_types=dict(rows(f'select error_type::varchar,count(*) from errors{j} group by 1')),
               modified=p.stat().st_mtime_ns))
        if len(files)<5:log(db,p.name,'read',nr,'parser rejects')
    byfile=rows("select srcnum,count(*),min(d)::varchar,max(d)::varchar,count(*)-count(d),count(*)-count(rid),count(*)-count(hh),count(*) filter(where not labelled),count(*) filter(where not selected),count(r),count(*) filter(where r=d),count(*) filter(where r<d),count(*) filter(where r-d>30) from t group by 1 order by 1")
    for i,*a in byfile:
        meta['files'][i].update(dict(zip(['rows','first','last','bad_date','bad_id','bad_hour','unlabelled','outside_selection','reported','same_date','report_before','delay_over_30'],a)))
    n=sum(x[1] for x in byfile)
    log(db,'rows',n)
    table("select year(d) as year,count(*) as rows,count(distinct d) as days,count(hh) as with_hour,count(*) filter (where hh=0) as midnight_hour,count(r) as with_report,count(*) filter(where r=d) as same_day from t group by 1 order by 1").to_csv(O/(db+'_years.csv'),index=False)
    # IDs may be recycled across years. Check explicitly. Event-day+ID is independent of file and chunk boundaries.
    ndiv=max(1,int(np.ceil(n/4_000_000)))
    multi=multi_dates=dup_conflict=0
    for part in range(ndiv):
        a,b,c=rows(f"""select coalesce(sum(n-1),0),count(*) filter(where d1!=d2),
                      count(*) filter(where c1!=c2 and d1=d2) from
                      (select rid,count(*) n,min(d) d1,max(d) d2,min(cat) c1,max(cat) c2
                       from t where rid is not null and rid%{ndiv}={part} group by rid having count(*)>1)""")[0]
        multi+=a;multi_dates+=b;dup_conflict+=c
    meta.update(repeat_id_rows=multi,ids_on_multiple_dates=multi_dates,ids_with_different_family_same_date=dup_conflict)
    log(db,'id repeats',multi,'distinct dates',multi_dates,'conflicts',dup_conflict)
    filt="rid is not null and d between date '1990-01-01' and date '2026-12-31' and labelled and selected"
    if multi:
        con.execute('create table u as select d,r,hh,cat from t where false')
        for part in range(ndiv):
            # One record per selected key, prefer lowest file index and deterministic tie-break.
            con.execute(f"""insert into u select d,r,hh,cat from t where {filt} and rid%{ndiv}={part}
             qualify row_number() over(partition by d,rid order by srcnum,cat desc,hh,r)=1""")
    else:
        con.execute(f'create view u as select d,r,hh,cat from t where {filt}')
    meta['rows_selected']=int(rows('select count(*) from u')[0][0])
    meta['eligible_before_dedup']=int(rows('select count(*) from t where '+filt)[0][0])
    types={'sf_fire':['MEDICAL','CRASH','ALARM'],'nycems':['PSYCH','ARREST','HYPTN','OTHER'],
           'nyc911':['EDP_INSIDE','EDP_OUTSIDE','EDP_TRANSIT','NONEDP_INSIDE','NONEDP_OUTSIDE','NONEDP_TRANSIT','ASSAULT_INSIDE','ASSAULT_OUTSIDE','ASSAULT_TRANSIT']}
    cats=types.get(db,['PROPERTY','VIOLENT'])
    gs={'ALL':'true',**{nm:f'cat={i+1}' for i,nm in enumerate(cats)}}
    if db=='nyc911':gs.update(EDP='cat in (1,2,3)',ASSAULT='cat in (7,8,9)')
    fields={'':'true','_DAY':'hh between 10 and 16','_NIGHT':'(hh between 19 and 23 or hh between 0 and 3)'}
    if F[db][5]:fields.update(_SAME='d=r',_LATE='r>d')
    expr=', '.join(f'count(*) filter(where ({v}) and ({w})) as "{key}{s}"' for key,v in gs.items() for s,w in fields.items())
    out=table(f"select d as date, {expr},count(hh) as with_hour from u group by d order by d").set_index('date')
    if F[db][5]:
        expr=', '.join(f'count(*) filter(where {gs[k]}) as "{k}_REPORT"' for k in gs)
        y=table(f"select r as date,{expr} from u where r between date '1990-01-01' and date '2026-12-31' group by r order by r").set_index('date')
        out=out.join(y,how='outer').fillna(0).astype(int)
    assert out.ALL.sum()==meta['rows_selected']
    out.to_csv(dest)
    (O/(db+'.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    log(db,'saved',out.shape,meta['rows_selected'])
    con.close()

if __name__=='__main__':
    import traceback
    keys=[v for v in sys.argv[1:] if not v.startswith('-')] or list(F)
    failures=[]
    for k in keys:
        try:one(k,'--force' in sys.argv)
        except Exception:
            traceback.print_exc(); failures.append(k)
    if failures:sys.exit('Failures: '+','.join(failures))
