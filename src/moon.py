# -*- coding: utf-8 -*-
"""
moon.py — лунный календарь для поиска сигнала.

Что делает:
  1. Один раз считает почасовую таблицу приливного скаляра F (формула из src/gen.py, эфемериды DE421)
     и моменты четырёх фаз; кладёт в локальную папку _work.
  2. По таблице строит календарь для любого часового пояса: dF, d2F в местный полдень,
     фазовые метки и волновые флаги ДЕТЕКТОРОМ ИЗ gen.py (логика перенесена без изменений).
  3. Раскладывает каждый день в систему «12 окон + 4 промежутка» по правилу из
     «Влияние Луны — версия 2» (раздел «Что происходит между сигналами»).
  4. Умеет строить «ложную луну»: то же самое, но время эфемерид растянуто/сжато (c) и сдвинуто (offset).
     c = 1, offset = 0 — настоящая Луна.

Самопроверка:  python moon.py   (сверяет флаги с data/waves/*.csv)
"""
import os, sys, datetime
from datetime import timezone, timedelta
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(ROOT, '_work')
os.makedirs(CACHE, exist_ok=True)
EPH_PATH = os.path.join(os.path.dirname(ROOT), 'data', 'external', 'de421.bsp')
if not os.path.isfile(EPH_PATH):
    EPH_PATH = os.path.join(ROOT, 'data', 'external', 'de421.bsp')
EPH_NPZ = os.path.join(CACHE, 'ephem_anchor1992.npz')

# --- константы из src/gen.py (без изменений) ---
MOON_MASS = 7.342e22
SUN_MASS = 1.989e30
THR_BASE = 0.035
THR_STEP = 0.020
LOOKBACK_START = 4
COOLDOWN = 2

T0 = datetime.datetime(1977, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
T1 = datetime.datetime(2029, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
T_REF = datetime.datetime(2013, 7, 1, 12, 0, 0, tzinfo=timezone.utc)  # неподвижная точка растяжения времени (середина данных)
SYNODIC = 29.530589

# коды состояний: окна 1..12 -> 0..11, промежутки A..D -> 12..15
STATE_NAMES = ['1 волна до Новолуния', '2 Новолуние', '3 волна после Новолуния',
               '4 волна до Первой четв.', '5 Первая четверть', '6 волна после Первой четв.',
               '7 волна до Полнолуния', '8 Полнолуние', '9 волна после Полнолуния',
               '10 волна до Последней четв.', '11 Последняя четверть', '12 волна после Последней четв.',
               'A промежуток (после Новолуния)', 'B промежуток (после Первой четв.)',
               'C промежуток (после Полнолуния)', 'D промежуток (после Последней четв.)']
STATE_SHORT = ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7', 'W8', 'W9', 'W10', 'W11', 'W12', 'gA', 'gB', 'gC', 'gD']
NS = 16


def build_ephem():
    """Почасовая таблица F, расстояния до Луны, склонения, угла Луна–Солнце + моменты фаз."""
    from skyfield.api import load as sf_load
    from skyfield import almanac
    eph = sf_load(EPH_PATH)
    ts = sf_load.timescale()
    earth, moon, sun = eph['earth'], eph['moon'], eph['sun']
    nh = int((T1 - T0).total_seconds() // 3600) + 1
    F = np.empty(nh); R = np.empty(nh); DEC = np.empty(nh); ANG = np.empty(nh)
    step = 40000
    for a in range(0, nh, step):
        b = min(nh, a + step)
        # Same anchor as signal/moon.py, including the exact convention for leap seconds.
        offset = (datetime.datetime(1992,1,1,tzinfo=timezone.utc)-T0).days*24
        t = ts.utc(1992,1,1,np.arange(a,b)-offset)
        e = earth.at(t)
        om, os_ = e.observe(moon), e.observe(sun)
        r_m = om.distance().km; r_s = os_.distance().km
        ang = om.apparent().separation_from(os_.apparent()).degrees
        ph = (3.0 * np.cos(np.radians(ang)) ** 2 - 1.0) / 2.0
        F[a:b] = MOON_MASS / ((r_m * 1000.0) ** 3) + SUN_MASS / ((r_s * 1000.0) ** 3) * ph
        R[a:b] = r_m
        DEC[a:b] = om.radec()[1].degrees
        ANG[a:b] = ang
    times, ph = almanac.find_discrete(ts.from_datetime(T0), ts.from_datetime(T1), almanac.moon_phases(eph))
    ph_hours = np.array([(t.utc_datetime() - T0).total_seconds() / 3600.0 for t in times])
    np.savez_compressed(EPH_NPZ, F=F, R=R, DEC=DEC, ANG=ANG, ph_hours=ph_hours, ph_type=np.asarray(ph, dtype=np.int8))
    return np.load(EPH_NPZ)


_E = {}


def ephem():
    if not _E:
        d = np.load(EPH_NPZ) if os.path.exists(EPH_NPZ) else build_ephem()
        for k in d.files:
            _E[k] = d[k]
        from scipy.interpolate import CubicSpline
        x = np.arange(len(_E['F']), dtype=float)
        _E['sF'] = CubicSpline(x, _E['F'])
        _E['sR'] = CubicSpline(x, _E['R'])
        _E['sDEC'] = CubicSpline(x, _E['DEC'])
        _E['tref_h'] = (T_REF - T0).total_seconds() / 3600.0
    return _E


def detect_waves(dF, d2F, noon_h, syz_h, quad_h):
    """Детектор из gen.detect_local_waves, перенесён один в один.
    dF, d2F — округлённые ряды (как в файле волн); noon_h — время местного полудня (часы, в шкале эфемерид);
    syz_h / quad_h — отсортированные моменты сизигий / квадратур в той же шкале.
    Возвращает 4 булевых ряда: before_syz, after_syz, before_quad, after_quad."""
    n = len(d2F)
    x = d2F
    down = np.zeros(n, dtype=bool); up = np.zeros(n, dtype=bool)
    down[2:] = (x[:-2] > -THR_BASE) & (x[1:-1] <= -THR_BASE) & (x[2:] <= x[1:-1] - THR_STEP)
    up[2:] = (x[:-2] < THR_BASE) & (x[1:-1] >= THR_BASE) & (x[2:] >= x[1:-1] + THR_STEP)
    fall3 = np.zeros(n, dtype=bool); rise3 = np.zeros(n, dtype=bool)
    fall3[2:] = (dF[:-2] > dF[1:-1]) & (dF[1:-1] > dF[2:])
    rise3[2:] = (dF[:-2] < dF[1:-1]) & (dF[1:-1] < dF[2:])
    cd = np.concatenate([[0], np.cumsum(down)]); cu = np.concatenate([[0], np.cumsum(up)])
    lo = np.maximum(2, np.arange(n) - LOOKBACK_START)
    rec_down = (cd[np.arange(n) + 1] - cd[lo]) > 0
    rec_up = (cu[np.arange(n) + 1] - cu[lo]) > 0
    down_l = down.tolist(); up_l = up.tolist(); rd = rec_down.tolist(); ru = rec_up.tolist()
    f3 = fall3.tolist(); r3 = rise3.tolist()
    bs = np.zeros(n, dtype=bool); as_ = np.zeros(n, dtype=bool); bq = np.zeros(n, dtype=bool); aq = np.zeros(n, dtype=bool)
    last_up = -999; last_down = -999
    md_idx = []; mu_idx = []
    for i in range(2, n):
        mark_down = down_l[i] or (rd[i] and f3[i] and (i - last_down > COOLDOWN))
        mark_up = up_l[i] or (ru[i] and r3[i] and (i - last_up > COOLDOWN))
        if mark_down and not mark_up:
            md_idx.append(i); last_down = i
        elif mark_up and not mark_down:
            mu_idx.append(i); last_up = i
    for idx, ph_h, b_arr, a_arr in ((md_idx, syz_h, bs, as_), (mu_idx, quad_h, bq, aq)):
        if not idx:
            continue
        idx = np.asarray(idx); t = noon_h[idx]
        j = np.searchsorted(ph_h, t)
        j0 = np.clip(j - 1, 0, len(ph_h) - 1); j1 = np.clip(j, 0, len(ph_h) - 1)
        nearest = np.where(np.abs(ph_h[j1] - t) < np.abs(ph_h[j0] - t), ph_h[j1], ph_h[j0])
        before = (nearest - t) > 0
        b_arr[idx[before]] = True; a_arr[idx[~before]] = True
    return bs, as_, bq, aq


def assign_states(phase, bs, as_, bq, aq):
    """Система «12 окон + 4 промежутка». phase: 0 нет, 1 New, 2 FirstQ, 3 Full, 4 LastQ (по местной дате).
    Правило из «Влияние Луны — версия 2»: фаза -> окно фазы; флаг «до»/«после» -> волновое окно;
    непомеченный день между флагом «до» и фазой -> то же окно «до»; между фазой и флагом «после» -> окно «после»;
    всё остальное -> промежуток по последней прошедшей фазе (New->A, FirstQ->B, Full->C, LastQ->D)."""
    n = len(phase)
    st = np.full(n, -1, dtype=np.int8)
    pidx = np.nonzero(phase)[0]
    base = {1: 0, 2: 3, 3: 6, 4: 9}            # код окна «до» для каждой фазы
    for ip in pidx:
        st[ip] = base[int(phase[ip])] + 1
    for ip in pidx:
        ty = int(phase[ip]); b0 = base[ty]
        bf, af = (bs, as_) if ty in (1, 3) else (bq, aq)
        lo = max(0, ip - 4)
        jb = np.nonzero(bf[lo:ip])[0]
        if len(jb):
            j = lo + jb[-1]
            seg = st[j:ip]; seg[seg == -1] = b0
        hi = min(n, ip + 5)
        ja = np.nonzero(af[ip + 1:hi])[0]
        if len(ja):
            j = ip + 1 + ja[0]
            seg = st[ip + 1:j + 1]; seg[seg == -1] = b0 + 2
    last = np.zeros(n, dtype=np.int8)
    cur = 0
    ph_l = phase.tolist()
    for i in range(n):
        if ph_l[i]:
            cur = ph_l[i]
        last[i] = cur
    gap = (st == -1) & (last > 0)
    st[gap] = 11 + last[gap]
    return st


def calendar(tz, start, end, c=1.0, offset_days=0.0, pad=45):
    """Календарь для часового пояса tz (целое смещение от UTC, как в gen.py) на даты start..end включительно.
    Возвращает dict с массивами длины n (по дням): dF, d2F, F, phase (0..4), bs/as/bq/aq, state (0..15, -1 если не определено),
    perigee (0..1), dec, theta (синодический угол 0..2π от новолуния), anom (угол аномалистического месяца, 0 = перигей)."""
    E = ephem()
    d0 = datetime.date.fromisoformat(start) - timedelta(days=pad)
    d1 = datetime.date.fromisoformat(end) + timedelta(days=pad)
    n = (d1 - d0).days + 1
    noon0 = datetime.datetime(d0.year, d0.month, d0.day, 12, tzinfo=timezone(timedelta(hours=tz))).astimezone(timezone.utc)
    noon_real = (noon0 - T0).total_seconds() / 3600.0 + 24.0 * np.arange(n)          # часы от T0, реальное время
    tau = E['tref_h'] + (noon_real - E['tref_h']) * c + offset_days * 24.0           # «время эфемерид»
    if c == 1.0 and offset_days == 0.0:
        k = np.rint(tau).astype(int)
        F0, F1, F2 = E['F'][k], E['F'][k - 1], E['F'][k - 2]
        R = E['R'][k]; DEC = E['DEC'][k]
    else:
        F0, F1, F2 = E['sF'](tau), E['sF'](tau - 1.0), E['sF'](tau - 2.0)
        R = E['sR'](tau); DEC = E['sDEC'](tau)
    dF = np.round((F0 - F1) * 1e6, 3)
    d2F = np.round(((F0 - F1) - (F1 - F2)) * 1e6, 4)
    ph_h, ph_t = E['ph_hours'], E['ph_type']
    syz_h = ph_h[(ph_t == 0) | (ph_t == 2)]; quad_h = ph_h[(ph_t == 1) | (ph_t == 3)]
    bs, as_, bq, aq = detect_waves(dF, d2F, tau, syz_h, quad_h)
    # фазовая метка: местная дата момента фазы (момент переводится из шкалы эфемерид в реальное время)
    ph_real = E['tref_h'] + (ph_h - offset_days * 24.0 - E['tref_h']) / c
    day_idx = np.floor((ph_real - (noon_real[0] - 12.0)) / 24.0).astype(int)        # местные сутки начинаются за 12 ч до полудня
    phase = np.zeros(n, dtype=np.int8)
    ok = (day_idx >= 0) & (day_idx < n)
    code = np.array([1, 2, 3, 4], dtype=np.int8)[ph_t]
    for di, cd_ in zip(day_idx[ok][::-1], code[ok][::-1]):     # при двух фазах в один день остаётся первая (как в gen.py)
        phase[di] = cd_
    st = assign_states(phase, bs, as_, bq, aq)
    # синодический угол: линейная интерполяция между новолуниями (0 в новолуние, π в «середине» цикла по времени)
    new_h = ph_h[ph_t == 0]
    j = np.clip(np.searchsorted(new_h, tau) - 1, 0, len(new_h) - 2)
    theta = 2 * np.pi * (tau - new_h[j]) / (new_h[j + 1] - new_h[j])
    per = 1.0 - np.clip((R - 356500.0) / (406700.0 - 356500.0), 0.0, 1.0)
    lun = np.cumsum(phase == 1)                                  # номер лунации (для разбиения на чётные/нечётные)
    # профиль «день относительно ближайшей фазы» (−3…+3), не зависит от детектора волн: метка = (тип фазы−1)*7 + (сдвиг+3)
    pidx = np.nonzero(phase)[0]
    off = np.full(n, -1, dtype=np.int16)
    if len(pidx) > 1:
        ii = np.arange(n)
        j = np.clip(np.searchsorted(pidx, ii), 1, len(pidx) - 1)
        prev_, next_ = pidx[j - 1], pidx[j]
        near = np.where((ii - prev_) <= (next_ - ii), prev_, next_)
        d = ii - near
        okd = np.abs(d) <= 3
        off[okd] = ((phase[near[okd]].astype(np.int16) - 1) * 7 + (d[okd] + 3)).astype(np.int16)
    sl = slice(pad, n - pad)
    dates = np.array([d0 + timedelta(days=int(i)) for i in range(n)])[sl]
    return dict(dates=dates, dF=dF[sl], d2F=d2F[sl], F=F0[sl] * 1e6, phase=phase[sl], bs=bs[sl], as_=as_[sl], bq=bq[sl], aq=aq[sl],
                state=st[sl], perigee=per[sl], R=R[sl], dec=DEC[sl], theta=theta[sl], lun=lun[sl], off=off[sl])


if __name__ == '__main__':
    import pandas as pd, time
    t0 = time.time(); ephem(); print(f'ephem ready in {time.time() - t0:.1f}s, hours={len(_E["F"])}, phases={len(_E["ph_hours"])}')
    W = os.path.join(ROOT, 'data', 'waves')
    names = {1: 'New Moon', 2: 'First Quarter', 3: 'Full Moon', 4: 'Last Quarter'}
    for fn, tz, s, e in [('waves_chicago_2001_2026.csv', -6, '2001-01-01', '2026-02-20'), ('waves_la_2010_2022.csv', -8, '2010-01-01', '2022-12-31'),
                         ('waves_nyc_2005_2025.csv', -5, '2005-01-01', '2025-12-31'), ('waves_philly_2006_2026.csv', -5, '2006-01-01', '2026-02-26'),
                         ('waves_sf_2003_2017.csv', -8, '2003-01-01', '2017-12-31')]:
        t0 = time.time(); cal = calendar(tz, s, e); dt = time.time() - t0
        o = pd.read_csv(os.path.join(W, fn))
        mis = {}
        for col, key in [('wave_before_syzygy', 'bs'), ('wave_after_syzygy', 'as_'), ('wave_before_quadrature', 'bq'), ('wave_after_quadrature', 'aq')]:
            mis[key] = int(((o[col].fillna(0).values > 0) != cal[key]).sum())
        phn = o['lunar_phase'].fillna('').values
        mine = np.array([names.get(int(p), '') for p in cal['phase']])
        # первые 2 дня файла: детектор gen.py стартует с i=2 без предыстории, здесь — с запасом pad
        print(f'{fn}: n={len(o)} t={dt:.2f}s  max|d2F diff|={np.abs(o.d2F_dt2_micro.values - cal["d2F"]).max():.5f} '
              f'max|dF diff|={np.abs(o.dF_dt_micro.values - cal["dF"]).max():.4f} phase mismatches={int((phn != mine).sum())} flag mismatches={mis} '
              f'unassigned={int((cal["state"] < 0).sum())}')
        cnt = np.bincount(cal['state'][cal['state'] >= 0], minlength=NS)
        print('   days per state:', dict(zip(STATE_SHORT, cnt.tolist())))
    # ложная луна: скорость
    t0 = time.time()
    for k in range(20):
        calendar(-5, '2001-01-01', '2026-02-26', c=SYNODIC / 26.3, offset_days=3.3 + k)
    print(f'fake calendar: {(time.time() - t0) / 20 * 1000:.0f} ms each')
