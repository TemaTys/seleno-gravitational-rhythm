"""Figures of the SGR 2 article in Russian and English, drawn from the released tables only.

  python src/figures.py        # writes figures/fig1..fig6 with the suffixes _ru and _en
"""
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as colors
from matplotlib.patches import Wedge, Circle, Rectangle
from model import *

BASE = R / 'figures'; BASE.mkdir(exist_ok=True)
INK = '#142d41'; SOFT = '#435e6c'; LINE = '#d8e2e4'; PALE = '#eef3f3'
TEAL = '#00736e'; BLUE = '#2f608e'; RUST = '#b34725'
mpl.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK, 'font.size': 10, 'axes.edgecolor': 'none', 'xtick.color': SOFT,
                     'ytick.color': SOFT, 'axes.facecolor': 'white', 'figure.facecolor': 'white', 'savefig.facecolor': 'white',
                     'axes.unicode_minus': True})
CMAP = colors.LinearSegmentedColormap.from_list('paired', [BLUE, '#f9faf8', '#b74922'])
PER = 29.530589

CITY = {
 'ru': dict(chicago='Чикаго', la='Лос-Анджелес', nyc='Нью-Йорк', philly='Филадельфия', sf='Сан-Франциско (2003–2017)', seattle='Сиэтл',
            austin='Остин', buffalo='Буффало', sf2018='Сан-Франциско (с 2018)', batonrouge='Батон-Руж', montgomery='Округ Монтгомери',
            cincinnati='Цинциннати', norfolk='Норфолк', cosprings='Колорадо-Спрингс', kansascity='Канзас-Сити', nola_crime='Новый Орлеан',
            dallas='Даллас', oakland='Окленд', toronto='Торонто', boston='Бостон', sandiego='Сан-Диего'),
 'en': dict(chicago='Chicago', la='Los Angeles', nyc='New York', philly='Philadelphia', sf='San Francisco (2003–2017)', seattle='Seattle',
            austin='Austin', buffalo='Buffalo', sf2018='San Francisco (2018+)', batonrouge='Baton Rouge', montgomery='Montgomery County',
            cincinnati='Cincinnati', norfolk='Norfolk', cosprings='Colorado Springs', kansascity='Kansas City', nola_crime='New Orleans',
            dallas='Dallas', oakland='Oakland', toronto='Toronto', boston='Boston', sandiego='San Diego')}

T = {
 'ru': dict(
  dec=',', ci='95% ДИ', est='Оценка  [95% ДИ]', n_series='Рядов',
  phases=['Новолуние', 'Первая четверть', 'Полнолуние', 'Последняя четверть'],
  f1_title='Лунный цикл SGR: двенадцать окон и четыре промежутка',
  f1_sub='Сдвиг числа событий в каждом состоянии цикла относительно остальных дней, % от среднего за день.',
  f1_outer='Внешнее кольцо: нападения, 16 рядов', f1_inner='Внутреннее кольцо: имущественные события, 21 ряд',
  f1_center='29,5\nсуток', f1_scale_lo='ниже', f1_scale_hi='выше',
  f1_k1='Сектор последней четверти', f1_k1b='W10, W11, W12 и D: нападений больше\nна 0,75%, чем в секторе первой четверти',
  f1_k2='Сектор первой четверти', f1_k2b='W4, W5, W6 и B: самый спокойный\nучасток цикла по нападениям',
  f1_k3='От новолуния к первой четверти', f1_k3b='W2, W3, W4: имущественных событий\nбольше на 0,46%',
  f1_foot='42 ряда, 140 млн записей, 1979–2025. Ширина сектора соответствует средней длительности состояния.',
  f2_title='Город за городом: одно направление сдвига',
  f2_sub='Каждая строка показывает отдельный ряд данных, % от среднего за день. Квадрат обозначает оценку, линия показывает 95% ДИ, ромб даёт сводную оценку.',
  f2_left='Нападения: сектор последней четверти\nотносительно сектора первой четверти',
  f2_right='Имущественные события: окна W2, W3, W4\nотносительно остальных дней',
  f2_groups=['Исходные города', 'Дополнительные города США', 'Новые города'], f2_all='Все ряды', f2_x='% от среднего за день',
  f2_foot='Положительное направление: 12 из 16 рядов по нападениям и 16 из 21 по имущественным событиям. Размер квадрата отражает объём ряда.',
  f3_title='Карта цикла по шести видам событий',
  f3_sub='Каждая ячейка сравнивает одно состояние цикла со всеми остальными днями, % от среднего за день.',
  f3_rows=['Нападения', 'Имущественные', 'Полиция: все записи', 'Вызовы служб', 'ДТП: все¹', 'ДТП с травмами¹'],
  f3_lo='Синий: ниже, чем в остальные дни', f3_hi='Терракотовый: выше',
  f3_note='¹ Все ДТП: семь рядов США. ДТП с травмами: пять рядов США, Великобритания и Франция.',
  f3_note2='Сводные оценки по всем рядам семейства. Интервалы для каждой ячейки приведены в таблице результатов.',
  f4_title='Месячная волна: максимум в секторе последней четверти',
  f4_sub='Три вида событий, плавная кривая с периодом в один синодический месяц, % от среднего за день. Точки: нападения по 16 состояниям цикла.',
  f4_x='Дней после новолуния', f4_series=['Нападения, 16 рядов', 'Вызовы служб, 11 рядов', 'ДТП с травмами, 5 рядов США'],
  f4_peak='пик: день {d}', f4_s1='сектор первой четверти', f4_s2='сектор последней четверти',
  f4_foot='Кривые получены из одной пары гармоник на ряд. Совместная значимость: нападения p = 0,013, вызовы p = 0,048, ДТП с травмами в США p = 0,012.',
  f5_title='Перед четвертью сильнее всего откликается транспорт',
  f5_sub='Нью-Йорк, служба 911, январь 2018 – февраль 2020. Вызовы категории EDP (человек в остром эмоциональном кризисе), % от среднего за день.',
  f5_blocks=['День волнового флага перед четвертью', 'Окна W4 и W10 целиком'], f5_rows=['Транспорт', 'Улица', 'Помещение'],
  f5_diff='Разность «транспорт минус помещение»: {a} п. п. в день флага (p = 0,008) и {b} п. п. в окнах W4 и W10 (p = 0,035).',
  f5_foot='Каждое событие учтено один раз. Сравнение внутри одного города и одной службы.',
  f6_title='Поиск и сон: тот же календарь в других данных',
  f6_sub='Слева и в центре: Google Trends, штат Нью-Йорк, 2015–2026, единицы остаточного стандартного отклонения. Справа: актиграфия, 12 566 ночей, минуты.',
  f6_a='Практики: meditation, guided meditation,\nmanifestation', f6_b='Запрос «panic attack»', f6_c='Продолжительность сна',
  f6_foot='Выделены состояния, о которых идёт речь в тексте: новолуние и полнолуние для практик, окна перед четвертями для тревоги и сна, день последней четверти для сна.',
 ),
 'en': dict(
  dec='.', ci='95% CI', est='Estimate  [95% CI]', n_series='Series',
  phases=['New Moon', 'First Quarter', 'Full Moon', 'Last Quarter'],
  f1_title='The SGR lunar cycle: twelve windows and four gaps',
  f1_sub='Shift in the number of events in each state of the cycle relative to all other days, % of the daily mean.',
  f1_outer='Outer ring: assaults, 16 series', f1_inner='Inner ring: property events, 21 series',
  f1_center='29.5\ndays', f1_scale_lo='lower', f1_scale_hi='higher',
  f1_k1='Last-quarter sector', f1_k1b='W10, W11, W12 and D: 0.75% more assaults\nthan in the first-quarter sector',
  f1_k2='First-quarter sector', f1_k2b='W4, W5, W6 and B: the calmest part\nof the cycle for assaults',
  f1_k3='From New Moon to First Quarter', f1_k3b='W2, W3, W4: 0.46% more\nproperty events',
  f1_foot='42 series, 140 million records, 1979–2025. The width of a sector matches the mean duration of the state.',
  f2_title='City by city: the same direction of shift',
  f2_sub='Each row is a separate data series, % of the daily mean. The square marks the estimate, the line shows the 95% CI, the diamond gives the pooled estimate.',
  f2_left='Assaults: last-quarter sector\nrelative to the first-quarter sector',
  f2_right='Property events: windows W2, W3, W4\nrelative to all other days',
  f2_groups=['Original cities', 'Additional US cities', 'New cities'], f2_all='All series', f2_x='% of the daily mean',
  f2_foot='Positive direction: 12 of 16 series for assaults and 16 of 21 for property events. Square size reflects the volume of the series.',
  f3_title='Map of the cycle for six kinds of events',
  f3_sub='Each cell compares one state of the cycle with all other days, % of the daily mean.',
  f3_rows=['Assaults', 'Property', 'Police: all records', 'Emergency calls', 'Crashes: all¹', 'Injury crashes¹'],
  f3_lo='Blue: lower than on other days', f3_hi='Terracotta: higher',
  f3_note='¹ All crashes: seven US series. Injury crashes: five US series, Great Britain and France.',
  f3_note2='Pooled estimates across all series of a family. Intervals for every cell are given in the results table.',
  f4_title='The monthly wave crests in the last-quarter sector',
  f4_sub='Three kinds of events, a smooth curve with a period of one synodic month, % of the daily mean. Dots: assaults in the 16 states of the cycle.',
  f4_x='Days after New Moon', f4_series=['Assaults, 16 series', 'Emergency calls, 11 series', 'Injury crashes, 5 US series'],
  f4_peak='peak: day {d}', f4_s1='first-quarter sector', f4_s2='last-quarter sector',
  f4_foot='Curves come from one pair of harmonics per series. Joint significance: assaults p = 0.013, calls p = 0.048, US injury crashes p = 0.012.',
  f5_title='Before a quarter, public transit responds most strongly',
  f5_sub='New York City 911, January 2018 – February 2020. Calls coded EDP (a person in acute emotional crisis), % of the daily mean.',
  f5_blocks=['Day of the wave flag before a quarter', 'Windows W4 and W10 as a whole'], f5_rows=['Transit', 'Street', 'Indoors'],
  f5_diff='Difference “transit minus indoors”: {a} pp on the flag day (p = 0.008) and {b} pp in windows W4 and W10 (p = 0.035).',
  f5_foot='Each event is counted once. The comparison stays within one city and one service.',
  f6_title='Search and sleep: the same calendar in other data',
  f6_sub='Left and centre: Google Trends, New York State, 2015–2026, units of residual standard deviation. Right: actigraphy, 12,566 nights, minutes.',
  f6_a='Practices: meditation, guided meditation,\nmanifestation', f6_b='Query “panic attack”', f6_c='Sleep duration',
  f6_foot='Highlighted states are those discussed in the text: New and Full Moon for practices, the windows before the quarters for anxiety and sleep, the Last Quarter day for sleep.',
 )}


def num(x, precision=2, sign=True, lang='ru'):
    s = format(x, ('+' if sign else '') + '.' + str(precision) + 'f').replace('-', '−')
    return s.replace('.', ',') if lang == 'ru' else s


def head(fig, t, sub, y=.953):
    fig.text(.045, y, t, fontsize=16.5, fontweight='bold', va='top')
    fig.text(.045, y - .062, sub, fontsize=10.4, color=SOFT, va='top')


def save(fig, name, lang):
    fig.savefig(BASE / f'{name}_{lang}.png', dpi=164)
    plt.close(fig)


def pooled():
    z = pd.read_csv(O / 'contrasts.csv')
    return z[(z.variant == 'main')]


def widths():
    c = cal(-5).loc['2001':'2025']
    n = c.groupby('state').size() / (len(c) / PER)
    return np.array([n[WINNUM[k]] for k in WINS])


def moon_icon(ax, x, y, r, kind):
    """0 new, 1 first quarter, 2 full, 3 last quarter (northern-hemisphere view)."""
    dark = '#1d3345'; light = '#f4f1e4'
    ax.add_patch(Circle((x, y), r, fc=dark if kind == 0 else light, ec=INK, lw=.9, zorder=5))
    if kind == 1: ax.add_patch(Wedge((x, y), r, 90, 270, fc=dark, ec='none', zorder=6))
    if kind == 3: ax.add_patch(Wedge((x, y), r, 270, 90, fc=dark, ec='none', zorder=6))
    ax.add_patch(Circle((x, y), r, fc='none', ec=INK, lw=.9, zorder=7))


def ring(lang):
    t = T[lang]; z = pooled(); z = z[(z.collection == 'all') & z.test.isin(WINS)].pivot(index='series', columns='test', values='effect')
    w = widths() / PER * 360
    fig = plt.figure(figsize=(12.4, 8.3)); head(fig, t['f1_title'], t['f1_sub'], .962)
    ax = fig.add_axes([.0, .05, .60, .82]); ax.set_xlim(-2.0, 2.0); ax.set_ylim(-1.98, 1.98); ax.set_aspect('equal'); ax.axis('off')
    # New Moon day (W2) is centred at the top; time runs clockwise.
    start = 90 + w[1] / 2 + w[0]
    norm = colors.Normalize(-1.2, 1.2); edges = []
    for i, k in enumerate(WINS):
        a1 = start - w[:i].sum(); a0 = a1 - w[i]; mid = np.deg2rad((a0 + a1) / 2); edges.append((a0, a1))
        for fam, r0, r1 in [('VIOLENT', 1.0, 1.36), ('PROPERTY', .62, .98)]:
            v = z.at[fam, k]
            ax.add_patch(Wedge((0, 0), r1, a0, a1, width=r1 - r0, fc=CMAP(norm(v)), ec='white', lw=1.6))
            rr = (r0 + r1) / 2
            ax.text(rr * np.cos(mid), rr * np.sin(mid), num(v, 2, True, lang), ha='center', va='center', fontsize=7.6 if w[i] > 14 else 6.9,
                    color='white' if abs(v) > .62 else INK)
        ax.text(1.475 * np.cos(mid), 1.475 * np.sin(mid), k, ha='center', va='center', fontsize=10.2 if k.startswith('W') else 10.8,
                fontweight='bold', color=INK if k.startswith('W') else SOFT)
    # sector arcs
    def arc(first, last, col, r=.555):
        a1 = edges[WINS.index(first)][1]; a0 = edges[WINS.index(last)][0]
        ax.add_patch(Wedge((0, 0), r, a0, a1, width=.05, fc=col, ec='none'))
    arc('W10', 'D', RUST); arc('W4', 'B', BLUE); arc('W2', 'W4', TEAL, .49)
    ax.text(0, 0, t['f1_center'], ha='center', va='center', fontsize=12.5, fontweight='bold', color=SOFT, linespacing=1.25)
    for j, k in enumerate(['W2', 'W5', 'W8', 'W11']):
        a0, a1 = edges[WINS.index(k)]; m = np.deg2rad((a0 + a1) / 2)
        x, y = 1.67 * np.cos(m), 1.67 * np.sin(m)
        moon_icon(ax, x, y, .075, j)
    ax.text(0, 1.67 + .11, t['phases'][0], ha='center', va='bottom', fontsize=9.6, fontweight='bold')
    ax.text(0, -1.67 - .11, t['phases'][2], ha='center', va='top', fontsize=9.6, fontweight='bold')
    # legend column
    x0 = .602
    fig.text(x0, .79, t['f1_outer'], fontsize=10.3, fontweight='bold'); fig.text(x0, .755, t['f1_inner'], fontsize=10.3, fontweight='bold')
    cax = fig.add_axes([x0, .675, .25, .022]); cax.imshow(np.linspace(-1.2, 1.2, 256)[None, :], aspect='auto', cmap=CMAP, vmin=-1.2, vmax=1.2)
    cax.set_yticks([]); cax.set_xticks([0, 127.5, 255]); cax.set_xticklabels([num(-1.2, 1, True, lang) + '%', '0', num(1.2, 1, True, lang) + '%'], fontsize=9.2)
    cax.tick_params(length=0, pad=4)
    fig.text(x0, .705, t['f1_scale_lo'], fontsize=9.2, color=BLUE, fontweight='bold'); fig.text(x0 + .25, .705, t['f1_scale_hi'], fontsize=9.2, color=RUST, fontweight='bold', ha='right')
    y = .555
    for col, a, b in [(RUST, t['f1_k1'], t['f1_k1b']), (BLUE, t['f1_k2'], t['f1_k2b']), (TEAL, t['f1_k3'], t['f1_k3b'])]:
        fig.patches.append(Rectangle((x0, y - .008), .011, .036, transform=fig.transFigure, fc=col, ec='none'))
        fig.text(x0 + .024, y + .012, a, fontsize=11.2, fontweight='bold', color=col, va='center')
        fig.text(x0 + .024, y - .022, b, fontsize=9.9, color=INK, va='top', linespacing=1.4)
        y -= .148
    fig.text(x0, .135, t['phases'][0] + ': W2   ·   ' + t['phases'][1] + ': W5', fontsize=9.6, color=SOFT)
    fig.text(x0, .103, t['phases'][2] + ': W8   ·   ' + t['phases'][3] + ': W11', fontsize=9.6, color=SOFT)
    fig.text(.045, .022, t['f1_foot'], fontsize=9.4, color=SOFT)
    save(fig, 'fig1_cycle', lang)


def series(lang):
    t = T[lang]; src = pd.read_csv(O / 'sources.csv'); el = pd.read_csv(O / 'eligibility.csv'); z = pooled()
    src = src[src.variant == 'main'].merge(el[['db', 'series', 'eligible']], on=['db', 'series'])
    src = src[src.eligible]
    fig = plt.figure(figsize=(13.2, 9.6)); head(fig, t['f2_title'], t['f2_sub'], .962)
    for j, (fam, test, ttl) in enumerate([('VIOLENT', 'H6', t['f2_left']), ('PROPERTY', 'H7', t['f2_right'])]):
        a = src[(src.series == fam) & (src.test == test)]
        left = .045 + j * .487
        fig.text(left, .868, ttl, fontsize=11.4, fontweight='bold', va='top', linespacing=1.35)
        ax = fig.add_axes([left + .19, .125, .21, .665]); rows = 27.2
        ax.set_ylim(-.6, rows); ax.set_xlim(-5.6, 7.6); ax.set_yticks([]); ax.set_xticks([-4, -2, 0, 2, 4, 6])
        ax.set_xticklabels([num(v, 0, True, lang) if v else '0' for v in [-4, -2, 0, 2, 4, 6]], fontsize=9.2); ax.tick_params(length=0, pad=6)
        for v in [-4, -2, 0, 2, 4, 6]: ax.axvline(v, color=SOFT if v == 0 else LINE, lw=1.15 if v == 0 else .8, zorder=0)
        yy = lambda y: .125 + .665 * (y + .6) / (rows + .6)
        y = rows - .9; smax = np.sqrt(a.events.max())
        for g, (tag, col) in enumerate([('core', SOFT), ('extra', BLUE), ('external', RUST)]):
            sub = a[a.collection == tag].sort_values('effect', ascending=False)
            fig.text(left, yy(y), t['f2_groups'][g], fontsize=10.2, fontweight='bold', color=col, va='center'); y -= 1
            for r in sub.itertuples():
                fig.text(left + .012, yy(y), CITY[lang][r.db], fontsize=9.5, color=INK, va='center')
                ax.plot([max(r.low, -5.6), min(r.high, 7.6)], [y, y], color=col, lw=1.35, solid_capstyle='round')
                ax.plot([r.effect], [y], marker='s', color=col, ms=3.6 + 5.2 * np.sqrt(r.events) / smax, mec='white', mew=.6)
                fig.text(left + .44, yy(y), num(r.effect, 2, True, lang), fontsize=9.2, family='DejaVu Sans Mono', va='center', ha='right', color=col)
                y -= 1
            y -= .55
        p = z[(z.collection == 'all') & (z.series == fam) & (z.test == test)].iloc[0]
        y = .25
        ax.axhline(y + .95, color=LINE, lw=.9)
        fig.text(left, yy(y), t['f2_all'] + ' (' + str(int(p.k)) + ')', fontsize=10.6, fontweight='bold', color=TEAL, va='center')
        ax.plot([p.low, p.high], [y, y], color=TEAL, lw=2.2, solid_capstyle='round'); ax.plot([p.effect], [y], marker='D', color=TEAL, ms=8.5, mec='white', mew=.7)
        fig.text(left + .44, yy(y), num(p.effect, 2, True, lang), fontsize=9.8, family='DejaVu Sans Mono', va='center', ha='right', color=TEAL, fontweight='bold')
        fig.text(left + .19, .078, num(p.effect, 2, True, lang) + '%  [' + num(p.low, 2, True, lang) + '; ' + num(p.high, 2, True, lang) + ']   p = ' + num(p.p, 4, False, lang),
                 fontsize=9.6, color=TEAL, fontweight='bold', va='center')
    fig.text(.045, .034, t['f2_foot'], fontsize=9.4, color=SOFT)
    save(fig, 'fig2_series', lang)


def grid(lang):
    t = T[lang]; z = pooled()
    fig = plt.figure(figsize=(12.9, 6.5)); head(fig, t['f3_title'], t['f3_sub'])
    ax = fig.add_axes([.19, .235, .771, .525])
    a = z[(z.collection == 'all') & z.test.isin(WINS)].pivot(index='series', columns='test', values='effect')
    order = ['VIOLENT', 'PROPERTY', 'CRIME', 'CALLS', 'CRASH', 'INJURY']; vls = a.loc[order, WINS].values
    ax.imshow(vls, aspect='auto', cmap=CMAP, vmin=-1.2, vmax=1.2)
    ax.set_yticks(range(6)); ax.set_yticklabels(t['f3_rows'], fontsize=10)
    ax.set_xticks(range(16)); ax.set_xticklabels(WINS, fontsize=10, weight='bold'); ax.xaxis.tick_top(); ax.tick_params(length=0, pad=7)
    for i in range(6):
        for j in range(16):
            x = vls[i, j]; ax.text(j, i, num(x, 2, True, lang), ha='center', va='center', color='white' if abs(x) > .68 else INK, fontsize=8.8)
    for k in range(1, 16): ax.axvline(k - .5, color='white', lw=3.1 if k % 4 == 0 else .9)
    for k in range(1, 6): ax.axhline(k - .5, color='white', lw=1.4)
    for i, name in enumerate(t['phases']):
        fig.text(.19 + .771 * (i + .5) / 4, .838, name, fontsize=10.8, weight='bold', ha='center')
    fig.text(.045, .152, t['f3_lo'], color=BLUE, weight='bold'); fig.text(.385, .152, t['f3_hi'], color=RUST, weight='bold')
    fig.text(.045, .094, t['f3_note'], color=SOFT, fontsize=9.6); fig.text(.045, .05, t['f3_note2'], color=SOFT, fontsize=9.6)
    save(fig, 'fig4_windows', lang)


def wave(lang):
    t = T[lang]; h = pd.read_csv(O / 'harmonics.csv'); z = pooled()
    c = cal(-5).loc['2001':'2025']; w = widths()
    # mean position of every state, in days after New Moon
    pos = {}
    for k in WINS:
        th = c.theta[c.state == WINNUM[k]].values
        pos[k] = (np.angle(np.mean(np.exp(1j * th))) % (2 * np.pi)) / (2 * np.pi) * PER
    start = -(w[1] / 2 + w[0]); bounds = start + np.r_[0, np.cumsum(w)]      # W1 begins before the New Moon
    fig = plt.figure(figsize=(12.4, 6.9)); head(fig, t['f4_title'], t['f4_sub'])
    ax = fig.add_axes([.075, .175, .885, .575]); ax.set_xlim(-2.45, PER - 2.45); ax.set_ylim(-1.05, 1.05)
    for a, b, col, lab in [(bounds[4], bounds[8], BLUE, t['f4_s1']), (bounds[12], bounds[16], RUST, t['f4_s2'])]:
        ax.axvspan(a, b, color=col, alpha=.085, lw=0)
        ax.text((a + b) / 2, .965, lab, ha='center', va='top', fontsize=9.6, color=col, fontweight='bold')
    ax.axhline(0, color=SOFT, lw=1.1)
    for v in [-1, -.5, .5, 1]: ax.axhline(v, color=LINE, lw=.8, zorder=0)
    d = np.linspace(-2.45, PER - 2.45, 500)
    spec = [('all', 'VIOLENT', RUST, '-', 2.6), ('all', 'CALLS', BLUE, '-', 2.0), ('extra', 'INJURY', TEAL, (0, (5, 2)), 2.0)]
    for (coll, fam, col, ls, lw), lab in zip(spec, t['f4_series']):
        r = h[(h.collection == coll) & (h.series == fam)].iloc[0]
        ax.plot(d, r.semirange * np.cos(2 * np.pi * (d - r.peak_day) / PER), color=col, lw=lw, ls=ls,
                label=lab + ' · ' + t['f4_peak'].format(d=num(r.peak_day, 1, False, lang)))
        ax.plot([r.peak_day], [r.semirange], marker='v', color=col, ms=7, mec='white', mew=.8, zorder=6)
    a = z[(z.collection == 'all') & (z.series == 'VIOLENT') & z.test.isin(WINS)].set_index('test')
    for k in WINS:
        x = pos[k] if pos[k] < PER - 2.45 else pos[k] - PER
        ax.plot([x], [a.at[k, 'effect']], marker='o', ms=5.6, color='white', mec=RUST, mew=1.5, zorder=7)
        ax.text(x, a.at[k, 'effect'] + (.075 if a.at[k, 'effect'] >= 0 else -.075), k, ha='center', va='bottom' if a.at[k, 'effect'] >= 0 else 'top', fontsize=7.8, color=INK,
                bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=.8), zorder=6)
    ax.set_yticks([-1, -.5, 0, .5, 1]); ax.set_yticklabels([num(v, 1, True, lang) + '%' if v else '0' for v in [-1, -.5, 0, .5, 1]], fontsize=9.4)
    ticks = [0, PER / 4, PER / 2, 3 * PER / 4]
    ax.set_xticks(ticks); ax.set_xticklabels([p + '\n' + num(v, 1, False, lang) for p, v in zip(t['phases'], ticks)], fontsize=9.6); ax.tick_params(length=0, pad=8)
    for v in ticks: ax.axvline(v, color=SOFT, lw=.8, ls=(0, (2, 3)), zorder=0)
    ax.legend(loc='lower left', bbox_to_anchor=(-.012, 1.005), ncol=3, frameon=False, fontsize=9.7, handlelength=2.6, columnspacing=2.2)
    fig.text(.045, .036, t['f4_foot'], fontsize=9.4, color=SOFT)
    save(fig, 'fig3_wave', lang)


def scene(lang):
    t = T[lang]; df = pd.read_csv(O / 'edp_scenes.csv'); df = df[(df.epoch == 'pre') & (df.clock == 'ALL')]
    fig = plt.figure(figsize=(12.1, 6.5)); head(fig, t['f5_title'], t['f5_sub'])
    ax = fig.add_axes([.34, .245, .40, .53]); ax.set_ylim(-.45, 8.15); ax.set_xlim(-12, 31)
    for x in [-10, 0, 10, 20, 30]: ax.axvline(x, color=LINE if x else SOFT, lw=.8 if x else 1.2, zorder=0)
    ax.set_xticks([-10, 0, 10, 20, 30]); ax.set_xticklabels([num(v, 0, True, lang) + '%' if v else '0' for v in [-10, 0, 10, 20, 30]]); ax.set_yticks([]); ax.tick_params(length=0, pad=8)
    yy = lambda y: .245 + .53 * (y + .45) / 8.6
    fig.text(.765, .8, t['est'], color=SOFT, weight='bold')
    for j, (test, label) in enumerate(zip(['BQ', 'PRE_Q'], t['f5_blocks'])):
        top = 7.8 - j * 4.36
        fig.text(.045, yy(top), label, fontsize=11.2, weight='bold', va='center')
        for i, (loc, name, col) in enumerate(zip(['TRANSIT', 'OUTSIDE', 'INSIDE'], t['f5_rows'], [RUST, SOFT, BLUE])):
            z = df[(df.test == test) & (df.series == 'count_' + loc)].iloc[0]; y = top - (i + 1)
            fig.text(.058, yy(y), name, color=col, va='center', fontsize=10.8, fontweight='bold' if i == 0 else 'normal')
            ax.plot([z.low, z.high], [y, y], c=col, lw=2.1, solid_capstyle='round'); ax.plot([z.effect], [y], marker='o', ms=7.5, c=col, mec='white', mew=.7)
            fig.text(.765, yy(y), num(z.effect, 1, True, lang) + '  [' + num(z.low, 1, True, lang) + '; ' + num(z.high, 1, True, lang) + ']', fontsize=10.1,
                     family='DejaVu Sans Mono', va='center', color=col)
    d1 = df[(df.test == 'BQ') & (df.series == 'count_TRANSIT_minus_INSIDE')].effect.iloc[0]; d2 = df[(df.test == 'PRE_Q') & (df.series == 'count_TRANSIT_minus_INSIDE')].effect.iloc[0]
    fig.text(.045, .118, t['f5_diff'].format(a=num(d1, 1, True, lang), b=num(d2, 1, True, lang)), color=INK, weight='bold', fontsize=10.3)
    fig.text(.045, .058, t['f5_foot'], color=SOFT, fontsize=9.5)
    save(fig, 'fig5_scenes', lang)


def search_sleep(lang):
    t = T[lang]; g = pd.read_csv(O / 'profiles_16.csv.gz'); s = pd.read_csv(O / 'sleep.csv')
    s = s[(s.variant == 'main') & (s.site == 'both') & (s.outcome == 'duration_min')].set_index('test')
    fig = plt.figure(figsize=(13.2, 6.6)); head(fig, t['f6_title'], t['f6_sub'])
    panels = [(g[g.code == 'practice_all'].set_index('test'), t['f6_a'], {'W2', 'W8'}, TEAL, (-.75, .85), [-.5, 0, .5], 1),
              (g[g.code == 'panic attack'].set_index('test'), t['f6_b'], {'W4', 'W10'}, RUST, (-.75, .85), [-.5, 0, .5], 1),
              (s, t['f6_c'], {'W4', 'W10', 'W11'}, BLUE, (-27, 31), [-20, -10, 0, 10, 20], 0)]
    for j, (a, ttl, hot, col, ylim, ticks, prec) in enumerate(panels):
        ax = fig.add_axes([.06 + j * .318, .2, .27, .5]); ax.set_ylim(*ylim); ax.set_xlim(-.7, 15.7)
        fig.text(.06 + j * .318, .79, ttl, fontsize=10.8, fontweight='bold', va='top', linespacing=1.35)
        ax.axhline(0, color=SOFT, lw=1.1)
        for v in ticks:
            if v: ax.axhline(v, color=LINE, lw=.8, zorder=0)
        for k in (3.5, 7.5, 11.5): ax.axvline(k, color=LINE, lw=.8, ls=(0, (2, 3)), zorder=0)
        for i, k in enumerate(WINS):
            r = a.loc[k]; c = col if k in hot else '#9fb0b8'
            ax.bar(i, r.effect, width=.66, color=c, zorder=3)
            ax.plot([i, i], [r.low, r.high], color=INK if k in hot else SOFT, lw=1.0, zorder=4, alpha=.9 if k in hot else .55)
            if k in hot:
                ax.text(i, (r.high if r.effect > 0 else r.low) + (ylim[1] - ylim[0]) * (.03 if r.effect > 0 else -.03), num(r.effect, 2 if prec else 0, True, lang),
                        ha='center', va='bottom' if r.effect > 0 else 'top', fontsize=8.8, color=col, fontweight='bold')
        ax.set_xticks(range(16)); ax.set_xticklabels([k.replace('W', '') for k in WINS], fontsize=8.4); ax.tick_params(length=0, pad=5)
        for lab, k in zip(ax.get_xticklabels(), WINS):
            if k in hot: lab.set_color(col); lab.set_fontweight('bold')
        ax.set_yticks(ticks); ax.set_yticklabels([num(v, prec, True, lang) if v else '0' for v in ticks], fontsize=9)
    fig.text(.045, .095, ' · '.join(p + ': ' + w for p, w in zip(t['phases'], ['1–3', '4–6', '7–9', '10–12'])) + ' · A, B, C, D', fontsize=9.4, color=SOFT)
    fig.text(.045, .045, t['f6_foot'], fontsize=9.4, color=SOFT)
    save(fig, 'fig6_search_sleep', lang)


if __name__ == '__main__':
    for lang in ('ru', 'en'):
        ring(lang); series(lang); grid(lang); wave(lang); scene(lang); search_sleep(lang)
    print('figures:', len(list(BASE.glob('*.png'))))
