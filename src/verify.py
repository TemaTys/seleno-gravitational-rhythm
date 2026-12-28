"""Release checks. Run on the supplied daily files, not on private source data."""
from pathlib import Path
import hashlib, json, sys
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]

def hashes():
    count=0
    lines=(ROOT/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines()
    for row in lines:
        digest,rel=row.split('  ',1)
        p=(ROOT/rel).resolve()
        assert p.is_relative_to(ROOT) and p.is_file(),rel
        assert hashlib.sha256(p.read_bytes()).hexdigest()==digest,rel
        count+=1
    assert count>150
    print('SHA256 OK:',count,'files')

def verify():
    import numpy as np,pandas as pd
    from model import D,O,R,cal,frame,jread,Design,holidays,WINNUM,WINS,adjust
    from contour1 import REG,TESTS,eligible,family_data
    def read(k):
        f=O/(k+'.csv')
        return pd.read_csv(f if f.exists() else str(f)+'.gz')
    def eq(a,b,eps=1e-7):
        assert np.allclose(a,b,rtol=0,atol=eps,equal_nan=False),(a,b)
    def one(t,**sel):
        for k,v in sel.items():t=t[t[k]==v]
        assert len(t)==1,sel
        return t.iloc[0]
    cov=read('coverage');mo=read('coverage_months')
    assert len(REG)==len(cov)==42 and cov.db.is_unique
    assert cov.groupby('collection').n.sum().to_dict()=={'core':74950036,'extra':52957294,'external':12506925}
    assert cov.n.sum()==140414255 and cov.days.sum()==198363
    assert len(jread(D/'portal_checked.json')['records'])==89
    assert set(jread(D/'sources_ru.json'))==set(REG)
    assert cov.set_index('db').loc['sf','last']<cov.set_index('db').loc['sf2018','first']
    for db,m in REG.items():
        t=frame(db); a=t[t.use==1]
        assert t.index.is_unique and (t.index.to_series().diff().dropna()==pd.Timedelta('1d')).all(),db
        assert len(a)==m['days']==one(cov,db=db).days
        assert (~((a.index>='2020-03-01')&(a.index<'2021-07-01'))).all() and a.index.max()<=pd.Timestamp('2025-12-31')
        assert (a.groupby(a.index.to_period('M')).size().index.days_in_month==a.groupby(a.index.to_period('M')).size()).all()
        assert set(a.index.strftime('%Y-%m'))==set(mo[(mo.db==db)&mo.ok].month)
        k='RAW_ALL' if m['collection']=='core' and 'RAW_ALL' in a else 'ALL'
        assert a[k].sum()==m['n']==one(cov,db=db).n
        y=family_data(db,a)
        for k in y:
            if eligible(db,k):assert y[k].notna().all() and y[k].min()>=0
    for tz in [-8,-7,-6,-5,-3,0,1,2]:
        t=cal(tz)
        assert len(t)==len(pd.date_range('1979-01-01','2026-12-31'))
        assert t.state.between(1,16).all() and t.state_civil.between(1,16).all()
        assert (t.window.str.removeprefix('g').map(WINNUM)==t.state).all()
        for phase,st in enumerate([2,5,8,11],1):assert ((t.phase==phase)==(t.state==st)).all()
    old=sorted((D/'raw_daily').glob('*.json'))
    meta=[jread(p) for p in old];inputs=[a for m in meta for a in m['files']]
    assert len(inputs)==33 and sum(f['rows'] for f in inputs)==114654965
    assert sum(f['rows'] for m in meta if REG[m['name']]['collection']=='core' for f in m['files'])==106397182
    assert jread(D/'raw_daily'/'sf_fire.json')['rows_selected']==3362792
    s=read('sf_fire')
    assert len(s)==390 and one(s,epoch='full',series='RAW_ALL',test='H6').events==3071887
    eq(one(s,epoch='full',series='CRASH',test='W10').effect,5.49065832)
    hist=jread(D/'v1_evidence.json')
    oldnull=pd.read_csv(D/'v1_calendar_controls.csv')
    f=oldnull[oldnull.kind=='fake']
    assert len(f)==192 and f.c1_hits_p05.ge(5).sum()==68
    nonres=f[~f.synodic_period_days.isin([25.2,31.8])]
    assert len(nonres)==176 and nonres.c1_hits_p05.ge(5).sum()==53
    assert hist['tiers']=={'NULL':1139,'TIER3_SIGNAL':5} and hist['single_fdr_pass']==0
    assert len(hist['property_rows'])==21 and len(hist['single_tier1'])==14
    assert abs(hist['property_pre2014']['equal_mean']+.584209)<1e-5
    assert len(hist['property_periods'])==3
    eq(one(read('legacy_cross'),id='cc_4',epoch='full').effect,-.082125,1e-6)
    eq(one(read('legacy_cross_expanded'),id='cc_4',epoch='full').effect,-.07737,1e-5)
    print('Coverage, exclusions, calendars, SF file and raw audit OK',flush=True)

    # Independent normal-equation check with explicit fixed effects, not the FWL implementation.
    base=frame('boston');a=base.loc[(base.use==1)&(base.index.year<=2018)]
    idx=a.index;d=Design(idx,-5,'US');yy=a.VIOLENT.to_numpy()
    st=cal(-5).loc[idx].state
    x=np.column_stack([st.isin([10,11,12,16]),st.isin([4,5,6,14])])
    fixed=pd.get_dummies(idx.strftime('%Y-%m-%w'),dtype=float).to_numpy()
    h=holidays('US').loc[idx];h=h.loc[:,h.sum()>=3].values
    full=np.column_stack([x,fixed,np.eye(31)[idx.day-1,1:],idx.is_month_end,h])
    b=np.linalg.lstsq(full,yy,rcond=1e-10)[0]
    eq((b[0]-b[1])*100/yy.mean(),d.regress(yy,['H6'])['H6'][0][0],1e-8)
    eq(adjust([.03,.01,.008,.60],'holm'),[.06,.032,.032,.6])
    eq(adjust([.03,.01,.008,.60]),[.04,.02,.02,.6])
    z=read('filter_sources')
    assert len(z)==580 and z.identified.sum()==543
    eq(z[z.identified].recovered.values,.50,1e-8)
    src=read('sources');src=src[src.variant=='main'];inc=read('eligibility')
    use=src.merge(inc[['db','series','eligible']],on=['db','series'],validate='many_to_one')
    use=use[use.eligible]
    cn=read('contrasts');allmain=cn[(cn.variant=='main')&(cn.collection=='all')]
    for (f,k),rows in use.groupby(['series','test']):
        row=one(allmain,series=f,test=k)
        eq(row.effect,np.average(rows.effect,weights=rows.events))
        assert row.k==len(rows) and row.positive==(rows.effect>0).sum()
    c=read('confirm');e=c[c.collection=='external']
    assert len(e)==6 and (e.holm6>.05).all() and not e.dbs.str.contains('sd_fire').any()
    for name,fs,k,sign in TESTS:
        r=one(e,test=name)
        t=use[(use.collection=='external')&use.series.isin(fs)&(use.test==k)&(use.db!='sd_fire')]
        assert set(t.db)==set(r.dbs.split(';')) and t.events.sum()==r.events and len(t)==r.k
        eq(np.average(t.effect,weights=t.events),r.effect)
    eq(e.holm6,adjust(e.one_sided,'holm'))
    for f,k,b in [('VIOLENT','H6',.75175),('PROPERTY','H7',.45721),('PROPERTY','H8',-.32724),('PROPERTY','BQ3',-.05508)]:
        v=one(allmain,series=f,test=k)
        eq(v.effect,b,1e-5)
        eq(one(read('filter_check'),series=f,test=k,spec='main',collection='all').effect,v.effect)
        eq(one(read('poisson'),series=f,test=k,collection='all').linear,v.effect)
    ec=read('edp_period_change')
    e=one(ec,series='transit_inside',metric='count',test='BQ')
    eq(e.after-e.before,e.effect);eq(e.effect,-22.7597,1e-4);eq(e.q,.01709,1e-5)
    assert len(ec)==60
    for tag,eff in [('pre',e.before),('post',e.after)]:
        eq(one(read('edp_scenes'),epoch=tag,test='BQ',clock='ALL',series='count_TRANSIT_minus_INSIDE').effect,eff)
    q=read('whole_profile');eq(one(q,collection='all',series='omnibus',mode='matched').p_energy,.36595)
    eq(one(q,collection='all',series='omnibus',mode='after_smooth').p_energy,.64205)
    print('OLS, 543 injected shifts, event weighting, Holm, EDP and profile tests OK',flush=True)

    inv=pd.read_csv(D/'google_inventory.csv')
    assert len(inv)==139 and (inv.zero>.30).sum()==60
    plan=pd.read_csv(D/'google_next.csv')
    assert len(plan)==plan.keyword.nunique()==8 and not set(plan.keyword)&set(inv.keyword)
    ctl=read('google_controls_primary')
    content=set(plan[plan.role!='календарный контроль'].keyword)
    assert set(ctl.keyword)<=set(plan.keyword) and not ctl.duplicated(['region','keyword']).any()
    assert set(ctl[ctl.region=='US'].keyword)==set(plan.keyword)
    for _,part in ctl.groupby('region'):assert part.holm6.count()==part.keyword.isin(content).sum()
    assert jread(D/'trends_config.json')['geo']=='US-NY'
    sl=read('sleep');ss=read('sleep_coverage')
    assert ss.unique_nights.sum()==12566 and ss.participants.sum()==201 and ss.repeated_rows.sum()==31
    assert sl.holm4.count()==4 and sl.holm4.min()>.05
    assert sl.q_followup.count()==18 and sl.q_windows.count()==96
    assert pd.read_csv(D/'sleep_daily_n5.csv').n.min()>=5
    def strict(path):
        def bad(k):raise ValueError('Non JSON number: '+k)
        return json.loads(path.read_text(encoding='utf-8-sig'),parse_constant=bad)
    public=R/'results'
    for f in [*public.glob('*.json'),*D.rglob('*.json')]:
        if f.name!='portal_metadata.json': strict(f)
    rows=strict(public/'table.json');info=strict(public/'study.json')
    ids=Counter(a['id'] for a in rows)
    assert len(rows)==len(ids)==info['table_rows']==5024
    assert Counter(x['db'] for x in rows)=={'google':2224,'google_groups':240,'cities':96,'sleep':32,'nyc911':1632,'nycems':800}
    assert set(x['trigger'] for x in rows)==set(WINS)
    assert all(x['ci_low']<=x['value']<=x['ci_high'] and 0<=x['p_value']<=1 and not x['is_confirmation'] for x in rows)
    assert len({(x['db'],x['code'],x['trigger']) for x in rows})==len(rows)
    assert info['external_transfer']['tests']==6 and info['old_rows']==dict(n=218,same_period_same_sign=206,full_same_sign=188,post_same_sign=100)
    by=strict(public/'by_source.json')
    assert set(by['sources'])==set(REG)=={r['db'] for r in by['estimates']}
    assert info['source_rows']==len(by['estimates'])
    assert len(strict(public/'legacy_218.json'))==218
    from PIL import Image
    figs=list((R/'figures').glob('*.png'))
    assert len(figs)==12 and {f.stem[-2:] for f in figs}=={'ru','en'}
    for f in figs:
        with Image.open(f) as img:img.verify()
    print('JSON, legacy rows, Google, sleep and 12 images OK',flush=True)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Turn off Python optimization for validation.')
    if '--hashes-only' in sys.argv:hashes()
    else:verify()
