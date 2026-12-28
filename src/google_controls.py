"""Add-on to contour 2: the eight search queries listed in data/google_next.csv before download.

Same estimator as contour2.google(): dates up to 2026-05-31, March 2020 - June 2021 excluded,
within-month standardisation, matched year x month x weekday strata, effect in residual SD,
quarter-clustered uncertainty. One primary contrast per query, fixed in google_next.csv.

  python src/google_controls.py --build   # read the collector folders and write portable daily files
  python src/google_controls.py           # fit from the portable daily files
"""
from model import *
from contour2 import greg, periods, ready, MAINKEYS

P = R.parent
REGIONS = {'ny': ('US-NY', 'google_trends_output_controls'), 'us': ('US', 'google_trends_output_controls_us')}
PLAN = pd.read_csv(D / 'google_next.csv')
CONTENT = PLAN[PLAN.role != 'календарный контроль'].keyword.tolist()
SUBSET = ['PHASE_FirstQ', 'PHASE_Quadrature', 'PHASE_LastQ:WIN3', 'PHASE_Quadrature:WIN3', 'PHASE_New', 'PHASE_Full',
          'PHASE_Syzygy', 'PHASE_Syzygy:WIN3', 'PRE_Q', 'DvsGaps', 'W2', 'W8']


def build():
    """Collector output -> data/daily/google_controls_<region>.csv (+ per-window z-scores, inventory)."""
    info = []
    for tag, (geo, folder) in REGIONS.items():
        src = P / 'results' / 'google' / folder
        if not (src / 'keywords_metadata.csv').is_file():
            print('skip', tag, '(no download)'); continue
        conf = jread(src / 'download_state.json')['config']
        assert conf['geo'] == geo, (conf['geo'], geo)
        meta = pd.read_csv(src / 'keywords_metadata.csv')
        assert meta.keyword.is_unique
        vals = {}; alt = {}
        for row in meta.itertuples():
            f = src / 'keyword_series' / row.file_name
            t = pd.read_csv(f, parse_dates=['date']).set_index('date').sort_index()
            assert t.index.is_unique and set(t.keyword) == {row.keyword}
            vals[row.keyword] = t.value
            raw = src / 'raw_window_cache' / (f.stem + '.cache.json')
            scores = []; bad = 0
            if raw.exists():
                for name, entry in jread(raw).items():
                    if entry.get('status') != 'ok' or len(entry.get('dates', [])) < 10: bad += 1; continue
                    v = pd.Series(entry['values'], index=pd.to_datetime(entry['dates']), dtype='float64')
                    if v.std() > 0: scores.append((v - v.mean()) / v.std())
                    else: bad += 1
                if scores: alt[row.keyword] = pd.concat(scores).groupby(level=0).mean()
            info.append(dict(region=geo, keyword=row.keyword, n=len(t), first=str(t.index[0].date()), last=str(t.index[-1].date()),
                             zero=float(t.value.eq(0).mean()), mean_index=float(t.value.mean()), segments_ok=len(scores), segments_bad=bad,
                             alt_days=len(alt.get(row.keyword, []))))
        g = pd.DataFrame(vals); g.index.name = 'date'; g.to_csv(D / 'daily' / f'google_controls_{tag}.csv', float_format='%.7g')
        z = pd.DataFrame(alt); z.index.name = 'date'; z.to_csv(D / 'daily' / f'google_controls_{tag}_unlinked.csv', float_format='%.7g')
        print('built', tag, g.shape, z.shape, flush=True)
    pd.DataFrame(info).to_csv(D / 'google_controls_inventory.csv', index=False, float_format='%.6f')


def monthly(a):
    gg = a.groupby(a.index.to_period('M'))
    return ((a - gg.transform('mean')) / gg.transform('std').replace(0, np.nan)).fillna(0.)


def fit():
    inv = pd.read_csv(D / 'google_controls_inventory.csv')
    rows = []; sens = []
    for tag, (geo, _) in REGIONS.items():
        f = D / 'daily' / f'google_controls_{tag}.csv'
        if not f.is_file(): continue
        w = ready(ld(f), 'google')
        w = w.loc[:, [k for k in PLAN.keyword if k in w]]
        assert w.notna().all().all()
        m = monthly(w); z = ready(ld(D / 'daily' / f'google_controls_{tag}_unlinked.csv'), 'google')
        db = 'google_controls_' + tag
        for epoch, mask in periods(w.index).items():
            if epoch not in ('pre', 'post', 'full'): continue
            idx = w.index[mask]
            rows += greg(m, list(m), idx, db, epoch, scale_by='sd')
            sens += greg(w, list(w), idx, db, epoch, SUBSET, 'sd', 'as_stored')
            sens += greg(z.reindex(idx), list(z), idx, db, epoch, SUBSET, 'sd', 'unlinked_complete')
    v = pd.DataFrame(rows); s = pd.DataFrame(sens)
    for t in (v, s):
        t['region'] = t.db.map({'google_controls_' + k: g for k, (g, _) in REGIONS.items()})
        zero = inv.set_index(['region', 'keyword']).zero
        t['nonzero'] = [1 - zero.get((r, c), np.nan) for r, c in zip(t.region, t.code)]
    v['quality'] = np.where(v.nonzero >= .7, 'dense', 'sparse')
    table(v, 'google_controls', True); table(s, 'google_controls_checks', True)
    # One primary contrast per query, as listed before the download.
    out = []
    for region, part in v.groupby('region'):
        for row in PLAN.itertuples():
            a = part[(part.code == row.keyword) & (part.test == row.primary_contrast)].set_index('epoch')
            if 'full' not in a.index: continue
            r = a.loc['full']
            line = dict(region=region, keyword=row.keyword, role=row.role, test=row.primary_contrast, zero_share=1 - r.nonzero, quality=r.quality,
                        effect=r.effect, low=r.low, high=r.high, p=r.p, days=r.days, exposed=r.exposed, clusters=r.clusters)
            for ep in ('pre', 'post'):
                line[ep + '_effect'] = a.effect.get(ep, np.nan); line[ep + '_p'] = a.p.get(ep, np.nan)
            line['same_sign'] = bool(line['pre_effect'] * line['post_effect'] > 0 and line['pre_effect'] * r.effect > 0)
            for var in ('as_stored', 'unlinked_complete'):
                u = s[(s.region == region) & (s.code == row.keyword) & (s.test == row.primary_contrast) & (s.epoch == 'full') & (s.variant == var)]
                line[var + '_effect'] = u.effect.iloc[0] if len(u) else np.nan
                line[var + '_p'] = u.p.iloc[0] if len(u) else np.nan
            out.append(line)
    o = pd.DataFrame(out)
    o['holm6'] = np.nan
    for region in o.region.unique():
        sel = (o.region == region) & o.keyword.isin(CONTENT)
        o.loc[sel, 'holm6'] = adjust(o.loc[sel, 'p'], 'holm')
    table(o, 'google_controls_primary')
    pd.set_option('display.width', 250)
    print(o[['region', 'keyword', 'test', 'zero_share', 'effect', 'low', 'high', 'p', 'holm6', 'pre_effect', 'post_effect', 'same_sign',
             'as_stored_effect', 'unlinked_complete_effect']].round(4).to_string(index=False))
    return o


if __name__ == '__main__':
    if '--build' in sys.argv: build()
    fit()
