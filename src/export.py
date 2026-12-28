"""JSON outputs for the SGR table reader: every estimate with its unit, interval and period check."""
from model import *
from collections import Counter
RES=R/'results'; RES.mkdir(exist_ok=True)
def read(n):
    f=O/(n+'.csv')
    if not f.is_file():f=O/(n+'.csv.gz')
    return pd.read_csv(f)
def records(a):return json.loads(a.to_json(orient='records',double_precision=10,force_ascii=False))
def val(k):
    if k is None or pd.isna(k):return None
    return float(k)
def cls(b,p,first,last,quality):
    if quality in ('sparse','rare'):return 'LOW_COVERAGE'
    if first is None or last is None:return 'DESCRIPTIVE'
    if first*b>0 and last*b>0:
        return 'SAME_SIGN_NOMINAL' if p<.05 else 'SAME_SIGN'
    return 'VARIABLE'

FAMILY={'PROPERTY':'Имущественные события','VIOLENT':'Нападения и убийства','CRIME':'Общий поток полицейских записей','CALLS':'Вызовы служб','CRASH':'ДТП, общий поток','INJURY':'ДТП с пострадавшими'}
SEARCH={'love_sex_social':'Отношения и общение','sales_marketing':'Покупки и цены','meditation_selfwork':'Практики и саморазвитие','stress_mental':'Психика и стресс'}
SOURCES={'google':'Google Trends, штат Нью-Йорк','google_groups':'Группы Google Trends, штат Нью-Йорк',
   'nycems':'Нью-Йорк, диспетчерская EMS','nyc911':'Нью-Йорк, 911','cities':'Сводка по рядам','sleep':'Актиграфия, Сиэтл и Тоба/Ком'}
LOCAL={'RAW_EDP_INSIDE':'EDP в помещении, уникальные события','RAW_EDP_TRANSIT':'EDP на транспорте, уникальные события',
       'RAW_EDP_OUTSIDE':'EDP снаружи, уникальные события','EDP':'EDP, три сцены, уникальные события','ASSAULT':'Нападения, три сцены, уникальные события',
       'ALL':'Весь аналитический поток','OLD_ALL':'Фильтрованный поток до повторного подсчёта','PSYCH':'Группа кодов EDP',
       'onset_min':'Время засыпания','duration_min':'Продолжительность сна'}
GROUPS={'sleep':'Сон','fatigue':'Усталость','low_drive':'Снижение побуждения','thoughts':'Повторяющиеся мысли и тревога','distress':'Дистресс',
        'attention':'Внимание','practice':'Практики','price':'Цены'}

def export():
    profiles=read('profiles_16');ls=read('legacy_218')
    search_all=profiles.db.isin(['google','google_groups'])
    profiles.loc[search_all,'q_search_combined']=adjust(profiles.loc[search_all,'p'])
    vocab=pd.read_csv(D/'dictionary_single.csv').set_index('code').to_dict('index')
    inv=pd.read_csv(D/'google_inventory.csv').set_index('keyword').to_dict('index')
    old=jread(D/'reference_rows.json')
    alt={v['code']:v for v in old if v['source']=='single_db'}
    out=[]
    def add(source,db,code,win,unit,b,lo,hi,p,days,n,q,scope,quality,early=None,late=None,other=None):
        first=val(early);last=val(late)
        kind=cls(b,p,first,last,quality)
        title=code;fam=SOURCES[db]
        if db in ['nycems','nyc911']:
            item=vocab.get(code,alt.get(code,{}));title=LOCAL.get(code,item.get('label_ru',code));fam=item.get('family_ru',fam)
            if db=='nycems' and code=='EDP':title='Вызовы EMS с итоговым кодом EDP'
        if db=='cities':title=FAMILY[code];fam='Сводная оценка'
        if db=='sleep':title=LOCAL[code];fam='Сон'
        if db=='google':fam=SEARCH[inv[code]['group']]
        if db=='google_groups':
            base,tag=code.rsplit('_',1);title=GROUPS[base]+(' (плотные ряды)' if tag=='dense' else ' (все запросы)');fam='Поисковые группы'
        a=dict(id='sgr2_'+db+'_'+str(len(out)+1).zfill(5),source=source,db=db,source_label_ru=SOURCES[db],source_label_en=db,
           sort_group=1 if db=='cities' else 2 if db.startswith('nyc') else 3 if db.startswith('google') else 4,
           date_added='2026-12-28',tier=kind,code=code.upper() if db=='google' else code,emoji='',label_ru=title,label_en=code,family_ru=fam,
           family_en=inv[code]['group'] if db=='google' else db,epoch='FULL',trigger=win,lag='0',effect_type=unit,value=b,ci_low=lo,ci_high=hi,
           p_value=p,p_type='two_sided_person_week' if db=='sleep' else 'two_sided_quarter_cluster',q_value=val(q),q_scope=scope,
           exposure_unit='person_nights' if db=='sleep' else ('series_days' if db=='cities' else 'days'),n=int(days),n_target=int(n),
           direction='up' if b>0 else 'down' if b<0 else 'zero',quality=quality,early=first,late=last,contour=2,
           is_confirmation=False,k_cities=None,contributions=None,secondary_label=None,secondary_value=None,perm=None,placebo=None,checks_passed=None,fail_reasons=[])
        if other:a.update(other)
        out.append(a)
    c=read('contrasts')
    cm=c[(c.collection=='all')&c.test.isin(WINS)]
    c9=cm.set_index(['variant','series','test'])
    eligible=read('eligibility');eligible=eligible[eligible.eligible]
    sub=cm[cm.variant=='main'].copy()
    sub['q']=adjust(sub.p)
    for r in sub.itertuples():
        get=lambda k: val(c9.at[(k,r.series,r.test),'effect']) if (k,r.series,r.test) in c9.index else None
        add('cross_city','cities',r.series,r.test,'pct_mean',r.effect,r.low,r.high,r.p,r.days,r.exposed,r.q,'96 pooled contrasts','aggregate',
            get('era1'),get('era3'),dict(middle=get('era2'),k_series=int(r.k),positive=int(r.positive),negative=int(r.negative),
                  event_sum=int(r.events),early_period='through_2014',late_period='2021-07_to_2025-12',contributions=eligible[eligible.series==r.series].db.to_list()))
    for r in profiles.itertuples():
        search=r.db.startswith('google')
        add('google_trends' if r.db=='google' else 'google_group' if search else 'single_db',r.db,r.code,r.test,r.unit,r.effect,r.low,r.high,r.p,r.days,r.exposed,r.q_family,
            '16 states x all series in '+r.db,r.quality,r.pre_effect,r.post_effect,
            dict(p_early=val(r.pre_p),p_late=val(r.post_p),early_period='through_2020-02',late_period='from_2021-07',event_sum=None if search else int(r.events),
                 q_all_single=val(r.q_full_panel),q_search_combined=val(r.q_search_combined),zero_share=float(inv[r.code]['zero']) if r.db=='google' else None,
                 analytical_unit=('event_date_and_id' if r.db=='nyc911' and (r.code.startswith('RAW_') or r.code in ('ALL','EDP','ASSAULT')) else
                          'legacy_counts' if r.db in ('nyc911','nycems') else 'search_index')))
    sl=read('sleep')
    for r in sl[(sl.variant=='main')&(sl.site=='both')&sl.test.isin(WINS)].itertuples():
        add('sleep','sleep',r.outcome,r.test,'minutes',r.effect,r.low,r.high,r.p,r.n,r.n1,r.q_windows,'96 sleep estimates','actigraphy',
            other=dict(people=int(r.people),unique_dates=int(r.dates)))
    out.sort(key=lambda r:(r['sort_group'],r['db'],r['code'],WINS.index(r['trigger'])))
    assert len(out)==len({r['id'] for r in out})==len({(r['db'],r['code'],r['trigger']) for r in out})
    jd(RES/'table.json',out)
    jd(RES/'legacy_218.json',records(ls))
    gate=read('confirm');gate=gate[gate.collection=='external']
    names=['coverage','confirm','geography_weights','whole_profile','transfer','poisson','edp_period_change','transit_exposure','sleep_coverage','lighting','quarter_distance',
           'filter_check','smooth_periods','sf_fire','harmonics','rotations','rain','edp_poisson','same_sources_time']
    by=read('sources')
    by=by[(by.variant=='main')&by.test.isin(WINS+['H6','H7','H8','H2c','BQ','BQ3','PRE_Q','POST_Q','PRE_S','POST_S','DvsGaps'])].copy()
    by=by.merge(read('eligibility')[['db','series','eligible','eligible_primary']],on=['db','series'],how='left',validate='many_to_one')
    assert by.eligible.notna().all()
    by['q_per_db']=by.groupby('db').p.transform(lambda y:adjust(y))
    by['q_diagnostic']=adjust(by.p)
    jd(RES/'by_source.json',dict(unit='pct_mean',p='two_sided_quarter_cluster',
            scope='Exploratory results, including rows not eligible for pooling; eligible_primary denotes source suitability, NOT test membership.',
            sources=jread(D/'sources_ru.json'),estimates=records(by)))
    gd=read('contour2')
    gcodes=['practice_all','practice_dense','thoughts_all','thoughts_dense','fatigue_all','low_drive_all','sleep_all','attention_all',
            'panic attack','panic attacks','nervous','anxiety','overthinking','fatigue','insomnia','meditation','manifestation','adhd','aggression']
    selected=gd[gd.code.isin(gcodes)&gd.db.str.startswith('google')&gd.test.isin(['PHASE_Syzygy','PRE_Q','H8','DvsGaps','H6','PHASE_LastQ:WIN3','W2','W4','W5','W8','W10','W11'])]
    ed=read('edp_scenes')
    es=ed[(ed.clock=='ALL')&ed.test.isin(['PRE_Q','BQ','BQ3','W4','W10'])&ed.series.str.startswith(('count_','share_'))]
    summary=dict(version='2.0.0',date='2026-12-28',
       title='Селено-гравитационный ритм 2 (SGR 2): двенадцать окон лунного цикла в 140 миллионах записей',
       title_en='Seleno-Gravitational Rhythm 2 (SGR 2): twelve windows of the lunar cycle in 140 million records',
       layout=WINS,external_transfer=dict(plan='docs/protocol/PROTOCOL.md',tests=len(gate),passed=int((gate.holm6<=.05).sum()),alpha=.05,adjustment='Holm, directional'),
       interpretation='Календарные связи с лунным циклом: сдвиг суточного числа событий в процентах от среднего уровня ряда.',
       unit={'pct_mean':'100 × adjusted count difference / outcome mean','residual_sd':'Google: units of residual SD; monthly standardization first','minutes':'sleep: minutes; positive onset = later'},
       labels={'SAME_SIGN_NOMINAL':'одно направление в обоих периодах и p<0,05 в полном ряду','SAME_SIGN':'одно направление в обоих периодах','VARIABLE':'направление различается между периодами','LOW_COVERAGE':'редкий показатель либо более 30% нулей в Trends','DESCRIPTIVE':'один период наблюдения'},
       table_rows=len(out),by_database=dict(Counter(v['db'] for v in out)),
       old_rows=dict(n=len(ls),same_period_same_sign=int(ls.same_period_same_sign.sum()),full_same_sign=int(ls.full_same_sign.sum()),post_same_sign=int(ls.post_same_sign.sum())),
       primary=records(gate),cross=records(c[(c.variant=='main')&c.test.isin(['H6','H8','H7','H2c','BQ','BQ3'])]),
       google=records(pd.read_csv(D/'google_inventory.csv')),google_examples=records(selected),
       google_region='US-NY',google_groups=jread(D/'trends_groups.json'),google_controls=records(read('google_controls_primary')),edp=records(es),
       sleep=records(sl[sl.variant=='main']),source_rows=len(by),
       **{name:records(read(name)) for name in names})
    jd(RES/'study.json',summary)
    print('Export',len(out),summary['by_database'],summary['external_transfer'])
if __name__=='__main__':export()
