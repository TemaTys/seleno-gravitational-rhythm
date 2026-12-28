"""Optional acquisition of compact public comparison files. No accounts, no Google.
Run only on request. Outputs go to _download, never to BASES or the old repo.
"""
import hashlib, json, re, sys, time, datetime
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'_download'
OUT.mkdir(exist_ok=True)
UK='https://data.dft.gov.uk/road-accidents-safety-data/dft-road-casualty-statistics-collision-1979-latest-published-year.csv'
FR='https://www.data.gouv.fr/api/1/datasets/bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-2005-a-2025/'
BOS='https://data.boston.gov/api/3/action/package_show?id=crime-incident-reports-august-2015-to-date-source-new-system'
TOR='https://services.arcgis.com/S9th0jAJ7bqgIRjw/arcgis/rest/services/Major_Crime_Indicators_Open_Data/FeatureServer/0/query'
SD='https://seshat.datasd.org/'
sess=requests.Session()

def log(*a):
    print(datetime.datetime.now().strftime('%H:%M:%S'), *a, flush=True)

def get(name, url, params=None, attempts=5, cap=360_000_000):
    p=OUT/name
    tmp=p.with_suffix(p.suffix+'.part')
    if p.is_file():return p
    for it in range(attempts):
        try:
            off=tmp.stat().st_size if tmp.exists() and name=='gb.csv' else 0
            h={'Range':'bytes=%d-'%off} if off else {}
            with sess.get(url,params=params,stream=True,timeout=(24,65),headers=h) as r:
                r.raise_for_status()
                if off and r.status_code!=206:
                    if off>50_000_000:raise RuntimeError('no resume: budget guard')
                    off=0
                if off and not r.headers.get('Content-Range','').startswith('bytes %d-'%off): raise RuntimeError('resume failed')
                size=int(r.headers.get('Content-Length',0)) if not r.headers.get('Content-Encoding') else 0
                if size+off>cap:raise RuntimeError('budget guard')
                ct=r.headers.get('Content-Type','')
                if 'html' in ct:raise RuntimeError('unexpected html')
                start=time.monotonic(); n=off
                with tmp.open('ab' if off else 'wb') as w:
                    for chunk in r.iter_content(256*1024):
                        n+=len(chunk)
                        if n>cap: raise RuntimeError('budget guard')
                        w.write(chunk)
                        if n//100_000_000!=(n-len(chunk))//100_000_000:
                            log(name,n,'bytes',round((n-off)/1e6/(time.monotonic()-start),2),'MB/s')
                if size and size+off!=n:raise RuntimeError('incomplete file')
                if n<100: raise RuntimeError('empty')
                if name.endswith('.json'):
                    data=json.loads(tmp.read_bytes())
                    if 'error' in data or data.get('exceededTransferLimit'): raise RuntimeError(str(data.get('error','limit'))[:280])
                else:
                    with tmp.open('rb') as f:
                        if b'<' in f.read(12): raise RuntimeError('not csv')
                tmp.rename(p)
                with (OUT/'downloads.jsonl').open('a',encoding='utf8') as f:
                    print(json.dumps(dict(name=name,bytes=n,url=r.url,time=datetime.datetime.now().isoformat(),modified=r.headers.get('Last-Modified'))),file=f)
                log(name,n,'OK')
                return p
        except Exception as e:
            log(name,it+1,type(e).__name__,str(e)[:150])
            if '404' in str(e) or 'budget guard' in str(e) or 'limit' in str(e): break
            if it+1<attempts:time.sleep(2+it)
    log('FAILED', name)

def run(task):
    if task=='mta':
        get('mta.csv','https://data.ny.gov/resource/sayj-mze2.csv',
            params={'$where':"date >= '2020-03-01T00:00:00' AND date < '2026-01-01T00:00:00'",'$limit':40000},cap=3_500_000)
    if task=='sleep':
        p=get('sleep.zip','https://zenodo.org/records/24071936/files/guadarf/Lunar-gravity-sleep-v2.0-PNAS.zip?download=1',attempts=4,cap=10_000_000)
        if p:assert hashlib.md5(p.read_bytes()).hexdigest()=='a980461197d208a75fa035b7c597d3d1'
    if task=='gb':
        get('gb.csv',UK,attempts=8,cap=1_650_000_000)
    if task=='fr':
        p=get('fr.json',FR)
        if not p: return
        for r in json.loads(p.read_bytes())['resources']:
            if not re.search('cara?ct',r['title'].lower()) or not r['title'].lower().endswith('csv'):continue
            m=re.search(r'20\d\d',r['title'])
            if m:get('fr'+m.group()+'.csv',r['url'],attempts=3,cap=20_000_000)
    if task=='tor':
        for y in range(2014,2026):
            q={'where':"OCC_YEAR='%s'"%y,'outStatistics':json.dumps([dict(statisticType='count',onStatisticField='OBJECTID',outStatisticFieldName='n')]),
               'groupByFieldsForStatistics':'OCC_YEAR,OCC_DOY,CSI_CATEGORY','returnGeometry':'false','f':'json'}
            p=get('tor%d.json'%y,TOR,q,attempts=3,cap=2_000_000)
            if not p and y==2014:break
            if p and not json.loads(p.read_bytes()).get('features'):log('Toronto: empty'); break
            time.sleep(1.25)
    if task=='boston':
        p=get('bos.json',BOS)
        if not p:return
        for r in json.loads(p.read_bytes())['result']['resources']:
            if 'csv' not in str(r.get('format','')).lower():continue
            print(r['name'],r['url'],r.get('size'),flush=True)
            m=re.search(r'20\d\d',r['name'])
            if m and int(m.group())<=2025:
                get('bos'+m.group()+'_'+r['id'][:5]+'.csv',r['url'],attempts=3,cap=150_000_000)
    if task in ('fire','sd'):
        u='fire_ems_incidents/fd_incidents_' if task=='fire' else 'police_nibrs/pd_nibrs_'
        for y in range(2021,2026):
            get(task+str(y)+'.csv',SD+u+str(y)+'_datasd.csv',attempts=3,cap=65_000_000)
    if task=='manifest':
        files=[json.loads(s) for s in (OUT/'downloads.jsonl').read_text(encoding='utf8').splitlines()]
        for f in files:
            h=hashlib.sha256()
            with (OUT/f['name']).open('rb') as inp:
                for b in iter(lambda:inp.read(2**20),b''):h.update(b)
            f['sha256']=h.hexdigest()
        (ROOT/'data').mkdir(exist_ok=True)
        (ROOT/'data'/'external_sources.json').write_text(json.dumps(files,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    for t in sys.argv[1:]: run(t)
