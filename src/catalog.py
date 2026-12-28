"""Human-readable source register built from verified public metadata and measured coverage."""
from model import *
NAMES={'nyc':'Нью-Йорк, жалобы NYPD','nyc911':'Нью-Йорк, 911','nycems':'Нью-Йорк, EMS','la':'Лос-Анджелес','sf':'Сан-Франциско, история','philly':'Филадельфия','chicago':'Чикаго',
'seattle':'Сиэтл','austin':'Остин','buffalo':'Буффало','sf2018':'Сан-Франциско с 2018','batonrouge':'Батон-Руж','montgomery':'Округ Монтгомери','seattle_fire':'Сиэтл, пожарные','seattle_911':'Сиэтл, полиция',
'sf_fire':'Сан-Франциско, Fire/EMS','fdny':'Нью-Йорк, FDNY','nyc_crash':'Нью-Йорк','chicago_crash':'Чикаго','nola_911':'Новый Орлеан','cincy_911':'Цинциннати','cincinnati':'Цинциннати','cincy_crash':'Цинциннати',
'austin_crash':'Остин','mont_crash':'Округ Монтгомери','br_crash':'Батон-Руж','la_crash':'Лос-Анджелес','mont_911':'Округ Монтгомери','princegeorges':'Округ Принс-Джорджес','norfolk':'Норфолк',
'cosprings':'Колорадо-Спрингс','lapd_911':'Лос-Анджелес, LAPD','kansascity':'Канзас-Сити','nola_crime':'Новый Орлеан','dallas':'Даллас','oakland':'Окленд',
'toronto':'Торонто, MCI','boston':'Бостон, BPD','sandiego':'Сан-Диего, NIBRS','sd_fire':'Сан-Диего, Fire/EMS','france':'Франция, BAAC','britain':'Великобритания, STATS19'}
URLS={
'philly':'https://opendataphilly.org/datasets/crime-incidents/',
'toronto':'https://services.arcgis.com/S9th0jAJ7bqgIRjw/arcgis/rest/services/Major_Crime_Indicators_Open_Data/FeatureServer/0',
'boston':'https://data.boston.gov/dataset/6220d948-eae2-4e4b-8723-2dc8e67722a3/resource/b973d8cb-eeb2-4e7e-99da-c92938efc9c0',
'sandiego':'https://data.sandiego.gov/datasets/police-nibrs/',
'sd_fire':'https://data.sandiego.gov/datasets/fire-ems-incidents/',
'france':'https://www.data.gouv.fr/datasets/bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-2005-a-2025',
'britain':'https://www.gov.uk/government/statistical-data-sets/road-safety-open-data'}
NOTES={'chicago':'Дата происшествия, иногда оценочная. Номер дела + день.', 'nyc':'Начало возможного интервала, не RPT_DT.',
'nyc911':'Дата инцидента, не дата создания. Один ID за день после фильтра служебных категорий.', 'nycems':'Момент диспетчерского инцидента, классификация FINAL_CALL_TYPE. Не момент появления симптомов.',
'la':'Дата события, не Date Rptd. Час из TIME OCC. В источнике описан прежде всего формат поля.',
'sf':'Строки нарушений по PdId. Старая схема; в расчёте до конца 2017.',
'sf2018':'Ряд инцидентов новой схемы, без дополнений. Не склеен с историей.',
'philly':'Дата диспетчеризации, а не точный момент правонарушения. Час из dispatch_time.',
'sf_fire':'Дата приёма звонка. Число вызовов, а не выездов бригад.',
'nyc_crash':'Дата ДТП. С травмами: number_of_persons_injured > 0.',
'chicago_crash':'Дата ДТП по записи сотрудника. С травмами: injuries_total > 0.',
'cincy_crash':'Дата события. Показатели кроме «только ущерб» объединены; возможны неопределённые коды.',
'mont_crash':'Дата ДТП. Всё кроме Property Damage Crash в группе травм.',
'austin_crash':'Местное время ДТП. Включены раненые или погибшие.',
'br_crash':'Дата ДТП; признак INJURY = X. В сводке травм не проходит старый порог потока.',
'la_crash':'Дата по DATE_OCC. Категория травм отсутствует. Только общий поток.',
'nola_crime':'Поле начала события по запросу; публикация частями, возможен повтор между годовыми срезами.',
'nola_911':'Создание диспетчерской записи; только не инициированные самой службой.',
'lapd_911':'Дата диспетчеризации. Категории объединены из годовых выгрузок.',
'fdny':'Пожарные инциденты. Поле времени инцидента в диспетчерском реестре.',
'toronto':'Пять категорий Major Crime Indicators. Нападения; для имущества взлом и крупная кража. Не включён в H7a.',
'boston':'Инцидент × время × код. Весь поток полицейских записей шире подтверждённых преступлений.',
'sandiego':'Дата деяния, не утверждения. 09A/13A/13B; для имущества 220, 23A–H, 290.',
'sd_fire':'Дата реагирования. В файле нет идентификатора вызова. Только проверка чувствительности.',
'britain':'ДТП с пострадавшими, одно на collision_index. До 1994 нет классификации город/село.',
'france':'ДТП с пострадавшими, метрополия, одно на Num_Acc или Accident_Id. Разделитель в 2009 г. табуляция.'}

EN={'nyc':'New York, NYPD complaints','nyc911':'New York, 911 calls','nycems':'New York, EMS dispatch','la':'Los Angeles','sf':'San Francisco, historical series','philly':'Philadelphia','chicago':'Chicago',
'seattle':'Seattle','austin':'Austin','buffalo':'Buffalo','sf2018':'San Francisco, since 2018','batonrouge':'Baton Rouge','montgomery':'Montgomery County','seattle_fire':'Seattle, Fire','seattle_911':'Seattle, Police calls',
'sf_fire':'San Francisco, Fire/EMS','fdny':'New York, FDNY','nyc_crash':'New York','chicago_crash':'Chicago','nola_911':'New Orleans','cincy_911':'Cincinnati','cincinnati':'Cincinnati','cincy_crash':'Cincinnati',
'austin_crash':'Austin','mont_crash':'Montgomery County','br_crash':'Baton Rouge','la_crash':'Los Angeles','mont_911':'Montgomery County','princegeorges':"Prince George's County",'norfolk':'Norfolk',
'cosprings':'Colorado Springs','lapd_911':'Los Angeles, LAPD calls','kansascity':'Kansas City','nola_crime':'New Orleans','dallas':'Dallas','oakland':'Oakland',
'toronto':'Toronto, Major Crime Indicators','boston':'Boston, BPD','sandiego':'San Diego, NIBRS','sd_fire':'San Diego, Fire/EMS','france':'France, BAAC','britain':'Great Britain, STATS19'}

def english(reg,ids):
    """Compact English register: the same 42 series, links, dates and volumes."""
    assert reg.keys()==EN.keys()
    text=['# Data sources','',
      'SGR 2 uses 42 daily event series from open portals in the United States, Canada, Great Britain and France. '
      'The processed daily tables are in data/daily; the file name equals the code in the table. '
      'Dates are the first and the last day included; rows with use = 1 form the analysed sample. '
      'Together the series contain '+f"{sum(m['n'] for m in reg.values()):,}"+' records. '
      'A record is a police report, a dispatch call or a road crash, so one real-world event can appear in more than one series.','',
      'The full Russian register with field-level notes and raw-file checks is in docs/data_sources_RU.md. '
      'Every address that was read, with the fields and metadata excerpts, is listed in data/portal_checked.json; '
      'download addresses, sizes and checksums of the new sources are in data/external_sources.json.']
    for group,kind,h in [('core',None,'Seven original databases (SGR 1.1)'),('extra','crime','Additional police series'),('extra','calls','Additional dispatch series'),('extra','crash','Additional road-crash series'),('external',None,'New sources added in SGR 2')]:
        text+=['','## '+h,'','| Source and code | Dates | Days | Records | Date field |','|---|---|---:|---:|---|']
        for k,m in reg.items():
            if m['collection']!=group or (kind and m['kind']!=kind):continue
            text.append(f"| [{EN[k]}]({ids[k][0]}) · `{k}` | {m['first']}…{m['last']} | {m['days']:,} | {m['n']:,} | `{m['date_field']}` |")
    text+=['','## Additional measurements','',
      '- **Sleep:** de-identified [nightly actigraphy records](https://zenodo.org/records/24071936) of Rodríguez Ferrante et al., release v2.0-PNAS, CC BY 4.0 ([paper](https://pubmed.ncbi.nlm.nih.gov/43117814/)). Only group-level estimates are published here.',
      '- **Search interest:** 139 Google Trends queries for New York State (US-NY), 2015–2026, plus eight control queries for New York State and the United States. Google describes [sampling and normalisation](https://support.google.com/trends/answer/4365533?hl=en-AU).',
      '- **Ridership:** [MTA daily ridership estimates](https://data.ny.gov/api/views/sayj-mze2/) for subway and buses since March 2020, used as a scale check for transit scenes.',
      '- **Weather:** daily temperature, precipitation and snow from [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api).',
      '- **Geomagnetic background:** daily Ap and mean Kp from [GFZ Potsdam](https://kp.gfz.de/en/data).',
      '- **Astronomy:** lunar phases and the tidal series are computed with [Skyfield](https://rhodesmill.org/skyfield/) and the JPL DE421 ephemeris; the ready calendars are in data/calendar.']
    (R/'docs'/'data_sources_EN.md').write_text('\n'.join(text)+'\n',encoding='utf8')

def fmt(n):return f'{n:,}'.replace(',',' ')
def build():
    reg=jread(D/'registry.json'); raw=jread(D/'portal_checked.json');notes={d['db']:d['meaning'] for d in raw['readings']}
    ids={}
    for x in raw['records']:ids.setdefault(x['db'],[]).append(x['url'])
    for k,u in URLS.items():ids[k]=[u]
    assert reg.keys()==NAMES.keys()
    fields={}
    def link(db):
        values=ids[db];line='['+NAMES[db]+']('+values[0]+')'
        if len(values)>1:line+=' · [последний сегмент]('+values[-1]+')'
        if db=='la':line+=' · [с 2020]('+ids['la2'][0]+')'
        if db=='nyc911':line+=' · [вторая часть](https://data.cityofnewyork.us/api/views/n2zq-pubd)'
        return line
    text=['# Паспорта источников и контроль дат','',
      'В расчёт вошли 42 потока событий. Их обработанные суточные файлы лежат в папке data/daily, имя файла совпадает с кодом строки. Границы в таблице означают первый и последний включённый день, не сплошной период. Поле use = 1 задаёт выборку. Количество относится к общему аналитическому потоку, а не к самому узкому исходу.','',
      'В сумме после отбора получено '+fmt(sum(m['n'] for m in reg.values()))+' записей и учётных единиц. Это не число уникальных людей или независимых наблюдений: вызов, преступление и ДТП могут описывать одно событие. В одном месте возможны несколько потоков. При расчёте неопределённости синхронные даты не считаются независимыми.','',
      '## Как читать проверку источников','',
      'Для локальных CSV прочитаны сами записи и заголовки. В предыдущей дополнительной группе доступны суточные агрегаты: повторно проверены поля запроса, календарное покрытие и доступные категории, но не каждый индивидуальный ID. В 89 карточках муниципальных порталов из прежней конфигурации найден столбец даты. Наличие столбца и исчерпывающее описание его смысла не одно и то же. Пустое описание, формат даты или неопределённый смысл не заменялись предположением о дне совершения.','',
      'В data/portal_checked.json перечислены все просмотренные адреса, поля и выдержки из метаданных, включая годовые сегменты. Предыдущие запросы и состав групп сохранены в data/previous_queries.json и data/registry.json. Для новых загрузок есть адреса, точные размеры и контрольные суммы в data/external_sources.json. Открытые источники могут впоследствии обновиться.']
    for group,kind,h in [('core',None,'Семь исходных баз'),('extra','crime','Дополнительные полицейские ряды'),('extra','calls','Дополнительные вызовы'),('extra','crash','Дополнительные ДТП'),('external',None,'Новые внешние источники')]:
        text+=['','## '+h,'','| Источник и код | Даты | Дней | Записей | Поле и смысл |','|---|---|---:|---:|---|']
        for k,m in reg.items():
            if m['collection']!=group or (kind and m['kind']!=kind):continue
            note=NOTES.get(k,notes.get(k,'Описание не уточняет смысл поля.')).replace(' — ',': ').replace('—',':')
            urls=list(ids[k])
            if k=='la':urls+=ids['la2']
            if k=='nyc911':urls+=['https://data.cityofnewyork.us/api/views/n2zq-pubd']
            fields[k]=dict(title=NAMES[k],date_field=m['date_field'],note=note,metadata=urls)
            text.append(f"| {link(k)} · `{k}` | {m['first']}…{m['last']} | {fmt(m['days'])} | {fmt(m['n'])} | `{m['date_field']}`. {note} |")
    text+=['','## Что выяснилось в первичных файлах','',
      'Проверены 33 локальных CSV, около 35 ГБ. В семи исходных базах прочитано 106 397 182 строк до исследовательских фильтров. С отдельной современной полицией Сан-Франциско и местными вызовами Fire/EMS прочитано 114 654 965 строк. Часть файлов содержит несколько лет, другая разбита по годам. Это локальное чтение с диска, не интернет-загрузка.','',
      '| Источник | Прочитано | Ошибки даты | Повторные строки по ID¹ | Один ID на разных датах |','|---|---:|---:|---:|---:|']
    for f in sorted((D/'raw_daily').glob('*.json')):
        obj=jread(f); db=obj['name'];ff=obj['files']
        text.append(f"| {link(db)} | {fmt(sum(v['rows'] for v in ff))} | {fmt(sum(v['bad_date'] for v in ff))} | {fmt(obj['repeat_id_rows'])} | {fmt(obj['ids_on_multiple_dates'])} |")
    text+=['',
      '¹ Повтором названа строка сверх первой с тем же ключом во входных файлах; не каждый повтор является ошибкой. В новом суточном слое ключ составной: дата + ID. При конфликте выбирается меньший номер входного файла, затем больший внутренний код группы и более ранний час. Учитываются только пригодные и выбранные строки. Это правило для повторяемости, не реконструкция истории дела. Отдельные категории старого одиночного контура остаются в исходных единицах; для EDP показаны обе версии.','',
      '- **Сан-Франциско:** в [Fire/EMS](https://data.sf.gov/api/views/nuek-vuh3) может быть несколько бригад на один вызов. Из 7 244 753 входных строк получилось 3 362 792 ключа вызовов за полный диапазон исходного файла. На датах основной выборки пересчёт даёт 3 071 887, а сохранённый ряд даёт 3 071 601. В объединение входит только сохранённый ряд. В outputs/sf_fire.csv есть сравнение и три отдельных типа по файлу от 05.03.2026. Это проверка уже имевшейся базы, а не новый независимый город. Файл SF_base_normalized.csv не добавлялся. Старый и новый полицейские реестры остались разными рядами, 2018 год из старого ряда не включён.',
      '- **Нью-Йорк, 911:** [карточка второй части](https://data.cityofnewyork.us/api/views/n2zq-pubd) различает CREATE_DATE и INCIDENT_DATE. Совпадают в 54 885 708 из 54 892 922 входных строк. В 2020 году почти все часы равны нулю: 6 421 740 из 6 421 742. Суточные январь и февраль сохранены, часовая проверка весь 2020 год пропускает.',
      '- **Повторы EDP:** за 2018–2025 гг. в старых суточных рядах 1 813 549 строк внутри помещений и 102 162 на транспорте. После группировки по дню и ID это 955 797 и 53 486 соответственно. Старый алгоритм проверяет множество уже встречавшихся ID до добавления новой порции строк. Совпадения внутри порции могут сохраняться. В новом коде граница порции не влияет на группировку. Повторные строки не равны повторным больным.',
      '- **Нью-Йорк, жалобы:** [CMPLNT_FR_DT](https://data.cityofnewyork.us/api/views/qgea-i56i) может означать начало интервала, а не точный момент. Есть даже даты XI века, отдельно стоят редкие ранние годы. В исходном диапазоне применены 2009–2022 гг.; на краях 2008 и 2023 в среднем 864 и 712 записей в день против 1 398 в 2009 и 1 439 в 2022. Сравнение с возвращёнными краями есть в варианте nyc_edges.',
      '- **Лос-Анджелес:** [DATE OCC и Date Rptd](https://data.lacity.org/api/views/63jg-8b9z) совпали в 1 316 514 из 2 777 068 прочитанных строк. Пять неполных строк второго файла не прочитаны, это не нулевые события. Сравнение старого и нового семейства даёт на 19 553 меньше имущественных строк и на 6 472 меньше строк нападений. Разница локализована в 2016 году. Категории сверены после удаления запятых и точек с запятой, как в исходном конвейере.',
      '- **Провалы:** в историческом Сан-Франциско 10.06.2009 и в Филадельфии 10.03.2025 строк нет. Нули в старой сплошной сетке скрывали эти два пропуска. Месяцы исключены целиком. В Бостоне с 8 по 13 марта 2024 года осталось по 8–22 записи в сутки. Март исключён общим правилом.',
      '- **Сан-Диего:** у пожарных отсутствует 31 декабря каждого года. Все пять декабрей исключены, а сам ряд оставлен для дополнительной проверки, не для основной шестёрки. В полиции утверждение записи не заменяет дату события: при подстановке approved_on вместо occured_on оценка по имущественным в четверти меняется с −0,68% на +5,70%. Разность неточна, p = 0,123. Это иллюстрация чувствительности, не отдельная находка.',
      '- **Сопоставимость:** в дополнительных рядах часто доступна только верхняя часть списка категорий (до 400). Выбор по строкам относится к ранее сохранённой выгрузке. В Канзас-Сити, Далласе и Новом Орлеане раздельный подсчёт ID внутри категории не гарантирует уникальности при сложении категорий. Во внешнем [Торонто](https://open.toronto.ca/dataset/major-crime-indicators/) единица может соответствовать нарушению или потерпевшему, а отбор архива зависит от отчётности.','',
      '## Дополнительные измерения','',
      '- **Сон:** обезличенные [ночные измерения и условия среды](https://zenodo.org/records/24071936), версия v2.0-PNAS, CC BY 4.0. Повторная обработка данных Rodríguez Ferrante и соавторов, не воспроизведение их исходной регрессии. В опубликованный комплект вынесены только групповые показатели. Индивидуальные идентификаторы не экспортируются.',
      '- **Пассажиропоток:** [ежедневные оценки MTA](https://data.ny.gov/api/views/sayj-mze2/) для метро и автобусов с марта 2020. Нельзя превратить их в точный знаменатель всех случаев EDP/TRANSIT. Это проверка масштаба, не подсчёт заболевших на пассажира.',
      '- **Поиск:** 139 запросов по штату Нью-Йорк, код региона US-NY. Исходные окончания различаются, общая отсечка 31 мая 2026 года. Google описывает [выборочность, нормализацию и нули](https://support.google.com/trends/answer/4365533?hl=en-AU). Восемь контрольных запросов версии 2.0 загружены отдельно 28 декабря 2026 года по штату Нью-Йорк и по США в целом; их опись лежит в data/google_controls_inventory.csv.',
      '- **Погода:** в ранее собранной американской панели использованы дневные температура, осадки и снег из сохранённых файлов [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api). У Окленда прокси Сан-Франциско. В новых внешних проверках погода не достраивалась.',
      '- **Геомагнитный фон:** локальный файл [GFZ](https://kp.gfz.de/en/data), дневной Ap и среднее восьми Kp по дате UTC, не локальная магнитометрия. Это проверка чувствительности, не оценка механизма у воды ([структура индексов](https://kp.gfz.de/app/format/Kp_ap.txt)).',
      '- **ДТП:** сверены отдельные кодировки [Франции](https://www.onisr.securite-routiere.gouv.fr/sites/default/files/2025-10/Description%20des%20bases%20de%20donn%C3%A9es%20annuelles.pdf) и [Великобритании](https://assets.publishing.service.gov.uk/media/60d0cc548fa8f57ce4615110/stats19.pdf). Для света это соответственно день 1/1, включённое уличное освещение 5/4, отсутствие или выключение 3–4/5–6. Британская [городская классификация](https://assets.publishing.service.gov.uk/media/691c6440e39a085bda43eed6/dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2024.xlsx) доступна с 1994 года.','',
      '## Где искать детализацию','',
      'В outputs/coverage_months.csv отмечены все исключённые месяцы с причинами. В outputs/raw_vs_previous.csv показаны расхождения с исходными агрегатами на сопоставимых датах, в data/raw_daily есть отдельные годовые сводки и журналы чтения. Колонка n файла покрытия обозначает основной поток после отбора, поэтому может не совпадать с ALL в исходном файле при наличии RAW_ALL. Полная спецификация групп и единиц приведена в статье (папка docs) и в плане анализа docs/protocol/PROTOCOL.md.']
    (R/'docs').mkdir(exist_ok=True)
    (R/'docs'/'data_sources_RU.md').write_text('\n'.join(text)+'\n',encoding='utf8')
    english(reg,ids)
    jd(D/'sources_ru.json',fields)
if __name__=='__main__':build()
