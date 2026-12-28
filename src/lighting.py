"""Exploratory test of timing vs road lighting. No precise geocodes or vehicle-level data retained."""
from model import *
import moon
sys.path.insert(0,str(R/'_lib'))
BASE=R/'_download'
COORD={'britain':(52.5,-1.5,'Europe/London'),'france':(46.6,2.5,'Europe/Paris')}
def traffic():
    import duckdb
    con=duckdb.connect()
    con.execute("set threads=3;set memory_limit='3GB';pragma disable_progress_bar")
    path=(BASE/'gb.csv').as_posix().replace("'","''")
    t=con.sql(f"""select try_strptime(date,'%d/%m/%Y')::date as d, try_cast(left(time,2) as int) as h,
       try_cast(light_conditions as int) l, count(*) n from read_csv('{path}',header=true,all_varchar=true,delim=',')
       where date is not null group by 1,2,3""").df()
    pivot('britain',t,4,[5,6])
    parts=[]
    for y in range(2005,2026):
        t=pd.read_csv(BASE/f'fr{y}.csv',sep=';' if y>=2019 else ('\t' if y==2009 else ','),dtype=str,encoding='latin1')
        t=t.drop_duplicates(t.columns[0])
        t=t.loc[~t.dep.str.strip().str.startswith(('97','98'))]
        d=pd.to_datetime(dict(year=np.full(len(t),y),month=t.mois.astype(int),day=t.jour.astype(int)),errors='raise')
        hr=pd.to_numeric(t.hrmn.str.split(':').str[0] if y>=2019 else t.hrmn,errors='coerce')
        if y<2019:hr=hr//100
        parts.append(pd.DataFrame(dict(d=d,h=hr,l=pd.to_numeric(t.lum,errors='coerce'),n=1)))
    pivot('france',pd.concat(parts),5,[3,4])

def pivot(db,t,on,off):
    a=frame(db)
    out=pd.DataFrame(index=a.index)
    for label,mask in [('lit',t.l==on),('unlit',t.l.isin(off))]:
        assert t.loc[mask,'n'].sum()==a[label.upper()].sum()
        for tag,k in [('ev',t.h.between(19,23)),('am',t.h.between(0,3)),('allhr',t.h.between(0,23))]:
            sub=t[mask&k].groupby('d').n.sum()
            out[label+'_'+tag]=sub.reindex(out.index,fill_value=0)
    out.to_csv(D/(db+'_road_light.csv'))

def sky(db):
    from skyfield.api import load,wgs84
    la,lo,zone=COORD[db]
    idx=frame(db).index;ep=load(moon.EPH_PATH); ts=load.timescale(builtin=True)
    site=ep['earth']+wgs84.latlon(la,lo)
    # A country-level optical opportunity index, not light measured on the road.
    times=np.arange(24)[np.r_[0:4,19:24]]
    stamp=pd.DatetimeIndex(np.repeat(idx.values,len(times)))+pd.to_timedelta(np.tile(times,len(idx))*60+30,unit='m')
    stamp=stamp.tz_localize(zone,ambiguous=False,nonexistent='shift_forward').tz_convert('UTC')
    light=[];dark=[]
    for i in range(0,len(stamp),10000):
        tm=ts.from_datetimes(stamp[i:i+10000].to_pydatetime())
        e=site.at(tm);m=e.observe(ep['moon']).apparent()
        alt=m.altaz()[0].radians;fr=m.fraction_illuminated(ep['sun'])
        night=e.observe(ep['sun']).apparent().altaz()[0].degrees < -6
        light.extend((fr*np.maximum(np.sin(alt),0)*night).tolist());dark.extend(night.tolist())
    l=np.array(light).reshape(len(idx),-1);g=np.array(dark).reshape(len(idx),-1)
    out=pd.DataFrame(index=idx)
    for tag,s in [('ev',slice(4,9)),('am',slice(0,4))]:
        out['proxy_'+tag]=l[:,s].mean(1)
        out['dark_'+tag]=g[:,s].mean(1)
    out.to_csv(D/(db+'_sky.csv'),float_format='%.9f')
    print(db,'sky',out.shape,flush=True)

def fit():
    result=[]; proxy=[];pooling={}
    for db in COORD:
        meta=jread(D/'registry.json')[db]
        t=frame(db)
        light=ld(D/(db+'_road_light.csv')); x=ld(D/(db+'_sky.csv'))
        for ep,flag in [('main',t.use==1),('2005plus',(t.index.year>=2005)&(t.use==1)),('early',(t.index.year<2015)&(t.use==1)),('recent',(t.index.year>=2015)&(t.use==1))]:
            if ep=='2005plus' and db=='france':continue
            a=light.loc[flag]; sky=x.loc[flag]
            L=['ev','am','allhr']
            d=Design(a.index,meta['tz'],meta['country'])
            sub=sky.proxy_ev-sky.proxy_am
            # Remove linearly dependent constant terms if all selected nights are dark.
            q=np.column_stack([scale(sub)]+[sky[k].values for k in ['dark_ev','dark_am'] if sky[k].std()>1e-7])
            extra={'proxy':(q,np.r_[1.,np.zeros(q.shape[1]-1)])}
            fit=d.regress(a,['H6','proxy'],extra=extra)
            E=d.E
            for sg in ('H6a','H6b'):
                proxy.append(dict(db=db,epoch=ep,sector=sg,**sky.loc[E[sg]==1].mean().to_dict()))
            for k in fit:
                vals={c:elem(fit,k,i,d,a[c].sum()) for i,c in enumerate(a)}
                for clock in L:vals['gap_'+clock]=diff(vals['unlit_'+clock],vals['lit_'+clock])
                vals['difference']=diff(vals['gap_ev'],vals['gap_am'])
                for nm,v in vals.items():
                    result.append(dict(db=db,epoch=ep,test=k,metric=nm,**stats_for(v),days=len(a)))
                    if ep=='main':pooling.setdefault((k,nm),[]).append(v)
    for (k,nm),v in pooling.items():
        result.append(dict(db='equal_countries',epoch='main',test=k,metric=nm,**stats_for(pool(v,[.5,.5])),days=np.nan))
    tab=pd.DataFrame(result);tab['q_diagnostics']=adjust(tab.p)
    table(tab,'lighting');table(pd.DataFrame(proxy),'light_opportunity')
    print(tab[(tab.metric.isin(['gap_ev','gap_am','difference','gap_allhr']))&(tab.epoch=='main')].round(3).to_string(index=False))

if __name__=='__main__':
    if '--fit' not in sys.argv:
        traffic()
        for name in COORD:sky(name)
    fit()
