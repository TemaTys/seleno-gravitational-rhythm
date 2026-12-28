"""Portable SGR reanalysis. Does not import a downloader or call the network."""
from pathlib import Path
import os, subprocess, sys, argparse, time
ROOT=Path(__file__).resolve().parent

def run():
    ap=argparse.ArgumentParser(description='SGR 2, offline daily data reanalysis')
    ap.add_argument('--verify-only',action='store_true',help='test results and data without refitting')
    ap.add_argument('--skip-sleep',action='store_true',help='use released sleep results even if local archive exists')
    ap.add_argument('--require-sleep',action='store_true',help='fail if original night-level ZIP is unavailable')
    ap.add_argument('--hashes',action='store_true',help='verify published file hashes BEFORE any analysis')
    args=ap.parse_args()
    if not __debug__ or args.require_sleep and args.skip_sleep:ap.error('Do not use -O or conflicting sleep modes')
    env=dict(os.environ)
    env.update(PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1',
               MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
    env.pop('PYTHONOPTIMIZE',None)
    begin=time.monotonic()
    def step(script,*flags):
        print('>>',script,*flags,flush=True)
        subprocess.run([sys.executable,'-B','-X','utf8',str(ROOT/'src'/(script+'.py')),*flags],cwd=ROOT,env=env,check=True)
    if args.hashes:step('verify','--hashes-only')
    if not args.verify_only:
        sleep=(ROOT/'_download'/'sleep.zip').is_file() and not args.skip_sleep
        if not sleep:
            if args.require_sleep or not (ROOT/'outputs'/'sleep.csv').exists():
                raise SystemExit('No individual nights supplied. See README for the optional Zenodo ZIP.')
            print('SLEEP: released aggregate estimates retained; individual nights NOT re-fitted.',flush=True)
        for k in ['contour1','contour2','google_controls','countcheck','structure','validation','followup','diagnostics']:
            step(k)
        step('lighting','--fit')
        if sleep:step('sleep')
        step('catalog');step('export');step('figures')
    step('verify')
    print('Analysis checks passed in %.1f s'%(time.monotonic()-begin))

if __name__=='__main__':run()
