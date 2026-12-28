"""Derive the frozen SGR calendars (12 windows + 4 gaps) for every time zone used in the study."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
from pathlib import Path
import numpy as np, pandas as pd, sys, json
import moon,caldays

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data'/'calendar'
D.mkdir(exist_ok=True,parents=True)
ZONES={-8:'America/Los_Angeles',-7:'America/Denver',-6:'America/Chicago',-5:'America/New_York',-3:'America/Argentina/Buenos_Aires',0:'Europe/London',1:'Europe/Paris',2:'Etc/GMT-2'}
START,END='1979-01-01','2026-12-31'

def get(tz):
    return moon.calendar(tz,START,END)

def save_calendar():
    E=moon.ephem()
    print('Ephemeris:',len(E['ph_hours']),flush=True)
    caldays.selfcheck()
    dates=pd.date_range(START,END)
    for tz,name in ZONES.items():
        a=get(tz); b=get(tz+1)
        noon=(dates+pd.Timedelta(hours=12)).tz_localize(name)
        dst=np.array([v.utcoffset().total_seconds()/3600-tz for v in noon])==1
        mat=pd.DataFrame({k:a[k] for k in ['state','phase','bs','as_','bq','aq','dF','d2F','R','dec','theta','off']},index=dates)
        for key in ('state','bq','phase'):
            mat[key+'_civil']=np.where(dst,b[key],a[key])
        mat['state']+=1;mat['state_civil']+=1
        mat['window']=[moon.STATE_SHORT[k] for k in a['state']]
        assert mat.state.between(1,16).all()
        mat.index.name='date'
        mat.to_csv(D/f'utc{tz}.csv.gz',float_format='%.9g',compression={'method':'gzip','mtime':0})
        print(name,'changes',int((mat.state!=mat.state_civil).sum()),flush=True)
    nd=caldays.named_days(range(1978,2028))
    (D/'holidays.json').write_text(json.dumps({k:[d.isoformat() for d in v] for k,v in nd.items()},indent=1),encoding='utf8')
    # Only compare the reproduced part, not the dates unavailable in the earlier run.
    old=ROOT.parent/'signal'/'cache'/'ephem.npz'
    if old.is_file():
        ep=np.load(old)
        dt=(pd.Timestamp('1992-01-01')-pd.Timestamp('1977-01-01')).days*24
        x=moon.ephem()['F'][dt:]
        print('max abs F delta',float(abs(x-ep['F'][:len(x)]).max()),flush=True)

if __name__=='__main__':
    save_calendar()
