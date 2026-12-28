"""Extract a compact, auditable v1.1 comparison from the parent project. Optional."""
from model import *
def snapshot():
    root=R.parent/'outputs'
    source=root/'verdicts'
    semantic=jread(D/'dictionary_crime.json')
    fam=pd.read_csv(source/'sgr_meta_family.csv',keep_default_na=False)
    relevant=fam.loc[fam.epoch.isin(['PRE2014','PRE']) & (fam.is_primary==True)]
    main=fam[(fam.family=='PROPERTY_CRIME') & (fam.trigger=='WAVE_before_quadrature') & (fam.lag=='WIN3')]
    single=pd.read_csv(source/'sgr_single_verdict_signals.csv',keep_default_na=False,low_memory=False)
    top=single[single.TIER=='TIER1_PUBLISH']
    assert len(relevant)==1144 and len(top)==14
    prop=[];missing={}
    for db,cats in semantic['PROPERTY_CRIME'].items():
        source_file=root/'correlations'/('sgr_'+db.lower()+'_results.csv')
        u=pd.read_csv(source_file)
        v=u[u.epoch.eq('PRE2014')&u.lag.eq('WIN3')&u.trigger.eq('WAVE_before_quadrature')&u.crime_type.isin(cats)]
        assert v.status_flag.eq('OK').all() and v.crime_type.is_unique
        absent=sorted(set(cats)-set(v.crime_type))
        if absent:missing[db]=absent
        prop.append(v)
        if db=='Philly':
            frame1=ld(R.parent/'data'/'interim'/'philly_daily.csv')
            a=frame1[sorted(v.crime_type)].sum(axis=1).to_frame('PROPERTY_V1')
            a['PROPERTY_EXPANDED']=frame1[cats].sum(axis=1)
            a.index.name='date'
            a.loc[:'2025'].to_csv(D/'philly_v1_property.csv')
    assert missing=={'Philly':['Burglary Non-Residential']}
    p=pd.concat(prop,ignore_index=True)
    ems=top[top.db_name.eq('NYC_EMS')]
    ctrl=pd.read_csv(R.parent/'audit_scripts'/'null_moons_summary.csv')
    use=ctrl[ctrl.kind=='fake']
    assert len(use)==192
    ctrl.to_csv(D/'v1_calendar_controls.csv',index=False)
    a=dict(original_version='1.1',publication='https://doi.org/10.5281/zenodo.20518660',
           original_outputs=['outputs/verdicts/sgr_meta_family.csv','outputs/verdicts/sgr_single_verdict_signals.csv',
                             'outputs/correlations/sgr_{city}_results.csv'],
           defined_families=len(semantic),families_found=fam.family.nunique(),excluded_property=missing,
           prior_calibration='v1_calendar_controls.csv, existing summary only, NOT the new 19999 random shifts',
           max_coverage=relevant.groupby('family').k_cities.max().to_dict(),
           primary_meta_rows=len(relevant),tiers=relevant.TIER.value_counts().to_dict(),
           single_rows=len(single),single_fdr_pass=int(single.fdr_pass.astype(str).str.lower().eq('true').sum()),
           tier1_ems_range=[ems.delta_pct.min(),ems.delta_pct.max()],
           property_pre2014=dict(k=len(p),min=p.delta_pct.min(),max=p.delta_pct.max(),
             equal_mean=p.delta_pct.mean(),weighted_by_daily_mean=np.average(p.delta_pct,weights=p.mean_raw)),
           property_periods=json.loads(main.to_json(orient='records',force_ascii=False,double_precision=12)),
           property_rows=json.loads(p.to_json(orient='records',force_ascii=False,double_precision=12)),
           single_tier1=json.loads(top.to_json(orient='records',force_ascii=False,double_precision=12)))
    jd(D/'v1_evidence.json',a)
    print(a['property_pre2014'],a['tiers'],a['tier1_ems_range'])

if __name__=='__main__':snapshot()
