# -*- coding: utf-8 -*-
"""caldays.py — календарные признаки для модели шума: праздники (включая «лунные» культурные), день месяца и т.п.
Цель — убрать из рядов всё, что объясняется обычным календарём, чтобы слабый лунный сигнал не тонул в шуме
и чтобы культурные праздники, привязанные к Луне (Пасха, Песах, Рош ха-Шана, Лунный Новый год, Дивали, Ид),
нельзя было принять за физический эффект."""
import os
import datetime as dt
import numpy as np
import pandas as pd


def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4
    f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19 * a + b - d - g + 15) % 30
    i = c // 4; k = c % 4; l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31; day = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(y, month, day)


# --- еврейский календарь (Dershowitz & Reingold) ---
_HEBREW_EPOCH = -1373427


def _heb_elapsed(y):
    months = (235 * y - 234) // 19
    parts = 12084 + 13753 * months
    day = 29 * months + parts // 25920
    if (3 * (day + 1)) % 7 < 3:
        day += 1
    return day


def _heb_delay(y):
    ny0, ny1, ny2 = _heb_elapsed(y - 1), _heb_elapsed(y), _heb_elapsed(y + 1)
    if ny2 - ny1 == 356:
        return 2
    if ny1 - ny0 == 382:
        return 1
    return 0


def rosh_hashanah(gy):
    """1 Тишрея, приходящееся на григорианский год gy."""
    hy = gy + 3761
    return dt.date.fromordinal(_HEBREW_EPOCH + _heb_elapsed(hy) + _heb_delay(hy))


def passover(gy):
    """15 Нисана григорианского года gy (всегда за 163 дня до следующего Рош ха-Шана)."""
    return rosh_hashanah(gy) - dt.timedelta(days=163)


# --- табличный исламский календарь (точность ±1 день относительно наблюдаемого) ---
_ISL_EPOCH = 227015


def _islamic(y, m, d):
    return dt.date.fromordinal(_ISL_EPOCH - 1 + (y - 1) * 354 + (3 + 11 * y) // 30 + 29 * (m - 1) + m // 2 + d)


def islamic_days(gy):
    out = {'eid_fitr': [], 'eid_adha': []}
    for hy in range(gy - 580, gy - 576):
        for nm, (m, d) in (('eid_fitr', (10, 1)), ('eid_adha', (12, 10))):
            x = _islamic(hy, m, d)
            if x.year == gy:
                out[nm].append(x)
    return out


SUPER_BOWL = ['2001-01-28', '2002-02-03', '2003-01-26', '2004-02-01', '2005-02-06', '2006-02-05', '2007-02-04', '2008-02-03',
              '2009-02-01', '2010-02-07', '2011-02-06', '2012-02-05', '2013-02-03', '2014-02-02', '2015-02-01', '2016-02-07',
              '2017-02-05', '2018-02-04', '2019-02-03', '2020-02-02', '2021-02-07', '2022-02-13', '2023-02-12', '2024-02-11',
              '2025-02-09', '2026-02-08']


def _nth_weekday(y, month, weekday, n):
    """n-й (1..) weekday (0=пн) месяца; n=-1 — последний."""
    if n > 0:
        d = dt.date(y, month, 1)
        off = (weekday - d.weekday()) % 7
        return d + dt.timedelta(days=off + 7 * (n - 1))
    d = dt.date(y + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def lunar_new_year_and_diwali(years):
    """Лунный Новый год — новолуние с 21 января по 20 февраля (дата по Пекину);
    Дивали — новолуние с 15 октября по 15 ноября (дата по Индии). Точность ±1 день."""
    import moon
    E = moon.ephem()
    new_h = E['ph_hours'][E['ph_type'] == 0]
    lny, diw = {}, {}
    for h in new_h:
        t = moon.T0 + dt.timedelta(hours=float(h))
        cn = (t + dt.timedelta(hours=8)).date(); ind = (t + dt.timedelta(hours=5.5 - 18)).date()
        if dt.date(cn.year, 1, 21) <= cn <= dt.date(cn.year, 2, 20) and cn.year not in lny:
            lny[cn.year] = cn          # первое новолуние в окне (второе после зимнего солнцестояния)
        if dt.date(ind.year, 10, 14) <= ind <= dt.date(ind.year, 11, 14):
            diw[ind.year] = ind        # вечер амавасьи: примерно за 18 ч до момента новолуния
    return {y: lny.get(y) for y in years}, {y: diw.get(y) for y in years}


EXTENDED = os.environ.get('SGR_HOLIDAYS', 'extended') != 'basic'     # SGR_HOLIDAYS=basic — прежний, короткий список


def named_days(years):
    """dict: имя -> список дат. Каждое имя получит свой коэффициент (общий для всех лет)."""
    D = {}

    def add(name, d):
        if d is not None:
            D.setdefault(name, []).append(d)

    lny, diw = lunar_new_year_and_diwali(years)
    one = dt.timedelta(days=1)
    for y in years:
        fixed = {'newyear': (1, 1), 'jan2': (1, 2), 'valentine': (2, 14), 'stpatrick': (3, 17), 'cinco': (5, 5),
                 'jul3': (7, 3), 'jul4': (7, 4), 'jul5': (7, 5), 'halloween': (10, 31), 'nov1': (11, 1), 'veterans': (11, 11),
                 'dec23': (12, 23), 'xmas_eve': (12, 24), 'xmas': (12, 25), 'dec26': (12, 26), 'dec30': (12, 30), 'nye': (12, 31)}
        for k, (m, d) in fixed.items():
            add(k, dt.date(y, m, d))
        mlk = _nth_weekday(y, 1, 0, 3); pres = _nth_weekday(y, 2, 0, 3); mem = _nth_weekday(y, 5, 0, -1)
        lab = _nth_weekday(y, 9, 0, 1); col = _nth_weekday(y, 10, 0, 2); thx = _nth_weekday(y, 11, 3, 4)
        for k, d in (('mlk', mlk), ('presidents', pres), ('memorial', mem), ('labor', lab), ('columbus', col), ('thanksgiving', thx)):
            add(k, d)
        for k, d in (('memorial', mem), ('labor', lab), ('thanksgiving', thx)):
            add(k + '_m1', d - one); add(k + '_p1', d + one)
        add('memorial_m2', mem - 2 * one); add('labor_m2', lab - 2 * one)
        add('thanksgiving_p2', thx + 2 * one); add('thanksgiving_p3', thx + 3 * one)
        add('mothers', _nth_weekday(y, 5, 6, 2)); add('fathers', _nth_weekday(y, 6, 6, 3))
        if y >= 2007:
            add('dst_spring', _nth_weekday(y, 3, 6, 2)); add('dst_fall', _nth_weekday(y, 11, 6, 1))
        else:
            add('dst_spring', _nth_weekday(y, 4, 6, 1)); add('dst_fall', _nth_weekday(y, 10, 6, -1))
        add('dst_spring_p1', D['dst_spring'][-1] + one)
        # праздники, привязанные к Луне
        e = easter(y)
        add('good_friday', e - 2 * one); add('easter_sat', e - one); add('easter', e); add('easter_mon', e + one)
        # Марди Гра (вторник за 47 дней до Пасхи) и сезон парадов перед ним — тоже привязаны к Луне (всегда около новолуния)
        for k in range(46, 59):
            add(f'carnival_{k}', e - k * one)
        p = passover(y)
        add('passover_eve', p - one); add('passover_1', p); add('passover_2', p + one)
        if EXTENDED:
            # расширенный список дней, привязанных к Луне через церковный, еврейский, исламский и китайский календари:
            # Страстная и Пасхальная недели (весенние каникулы), остальные дни Песаха, Пурим, Шавуот, Суккот, Ханука,
            # неделя Лунного Нового года, начало Рамадана. Нужен, чтобы культурный календарь нельзя было принять за лунный ритм.
            for k in range(3, 8):
                add(f'holyweek_{k}', e - k * one)
            for k in range(2, 8):
                add(f'easterweek_{k}', e + k * one)
            add('pentecost', e + 49 * one)
            for k in range(2, 8):
                add(f'passover_{k + 1}', p + k * one)
            add('purim', p - 30 * one); add('shavuot', p + 50 * one)
        r = rosh_hashanah(y)
        add('rosh_eve', r - one); add('rosh_1', r); add('rosh_2', r + one)
        add('kippur_eve', r + 8 * one); add('kippur', r + 9 * one)
        if EXTENDED:
            for k in range(13, 23):
                add(f'sukkot_{k}', r + k * one)
            ylen = (rosh_hashanah(y + 1) - r).days
            h0 = r + (30 + (30 if ylen % 10 == 5 else 29) + 24) * one        # 25 кислева
            for k in range(8):
                add('hanukkah', h0 + k * one)
            if lny.get(y):
                for k in range(2, 7):
                    add(f'lny_p{k}', lny[y] + k * one)
                add('lantern', lny[y] + 14 * one)
            for d in islamic_days(y)['eid_fitr']:
                add('ramadan_start_a', d - 30 * one); add('ramadan_start_b', d - 29 * one)
        if lny.get(y):
            add('lny_eve', lny[y] - one); add('lny', lny[y]); add('lny_p1', lny[y] + one)
        if diw.get(y):
            add('diwali_m1', diw[y] - one); add('diwali', diw[y]); add('diwali_p1', diw[y] + one)
        isl = islamic_days(y)
        for d in isl['eid_fitr']:
            add('eid_fitr', d); add('eid_fitr_p1', d + one)
        for d in isl['eid_adha']:
            add('eid_adha', d)
    for s in SUPER_BOWL:
        add('superbowl', dt.date.fromisoformat(s))
    return D


def selfcheck():
    assert rosh_hashanah(2024) == dt.date(2024, 10, 3), rosh_hashanah(2024)
    assert rosh_hashanah(2025) == dt.date(2025, 9, 23), rosh_hashanah(2025)
    assert rosh_hashanah(2020) == dt.date(2020, 9, 19), rosh_hashanah(2020)
    assert rosh_hashanah(2001) == dt.date(2001, 9, 18), rosh_hashanah(2001)
    assert passover(2024) == dt.date(2024, 4, 23), passover(2024)
    assert passover(2019) == dt.date(2019, 4, 20), passover(2019)
    assert easter(2024) == dt.date(2024, 3, 31) and easter(2019) == dt.date(2019, 4, 21)
    f = islamic_days(2024)
    assert abs((f['eid_fitr'][0] - dt.date(2024, 4, 10)).days) <= 1, f
    lny, diw = lunar_new_year_and_diwali(range(2001, 2027))
    known = {2001: (1, 24), 2002: (2, 12), 2003: (2, 1), 2004: (1, 22), 2005: (2, 9), 2006: (1, 29), 2007: (2, 18), 2008: (2, 7),
             2009: (1, 26), 2010: (2, 14), 2011: (2, 3), 2012: (1, 23), 2013: (2, 10), 2014: (1, 31), 2015: (2, 19), 2016: (2, 8),
             2017: (1, 28), 2018: (2, 16), 2019: (2, 5), 2020: (1, 25), 2021: (2, 12), 2022: (2, 1), 2023: (1, 22), 2024: (2, 10),
             2025: (1, 29), 2026: (2, 17)}
    bad = [y for y, (m, d) in known.items() if lny[y] != dt.date(y, m, d)]
    assert not bad, ('LNY', bad, [str(lny[y]) for y in bad])
    kd = {2019: (10, 27), 2021: (11, 4), 2022: (10, 24), 2023: (11, 12), 2025: (10, 20), 2016: (10, 30), 2012: (11, 13)}
    badd = [y for y, (m, d) in kd.items() if abs((diw[y] - dt.date(y, m, d)).days) > 1]
    assert not badd, ('Diwali', badd, [str(diw[y]) for y in badd])
    return True


if __name__ == '__main__':
    print('selfcheck:', selfcheck())
    D = named_days(range(2001, 2027))
    print(len(D), 'named day types;', sum(len(v) for v in D.values()), 'dates')
    for k in ('passover_1', 'rosh_1', 'lny', 'diwali', 'eid_fitr', 'easter'):
        print(k, [str(x) for x in D[k][-6:]])
