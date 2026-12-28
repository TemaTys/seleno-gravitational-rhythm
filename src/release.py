"""Final release step: check the published file set and write SHA256SUMS.txt. No network access."""
import hashlib, json, re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
SUMS='SHA256SUMS.txt'
VERSION='2.0.0'
DOI='10.5281/zenodo.20518660'
SKIP={'.git','_download','_work','__pycache__'}
REQUIRED="""README.md README_RU.md LICENSE CITATION.cff CHANGELOG.md requirements.txt run_all.py .gitignore .gitattributes
 docs/Seleno_Gravitational_Rhythm_2_RU.pdf docs/Seleno_Gravitational_Rhythm_2_EN.pdf
 docs/data_sources_RU.md docs/data_sources_EN.md docs/RELEASE_NOTES_v2.0.0.md
 docs/protocol/README.md docs/protocol/PROTOCOL.md docs/protocol/QC_BEFORE_FIT.md docs/protocol/SLEEP_PLAN.md
 results/study.json results/table.json results/by_source.json results/legacy_218.json
 outputs/contrasts.csv outputs/confirm.csv outputs/contour2.csv.gz outputs/legacy_218.csv outputs/sleep.csv outputs/harmonics.csv
 data/registry.json data/sources_ru.json
 v1.1/README.md v1.1/CITATION.cff v1.1/LICENSE
 v1.1/docs/Seleno_Gravitational_Rhythm_RU.pdf v1.1/docs/Seleno_Gravitational_Rhythm_EN.pdf""".split()
FIGURES=['fig1_cycle','fig2_series','fig3_wave','fig4_windows','fig5_scenes','fig6_search_sleep']
TEXT=('.md','.py','.csv','.json','.txt','.cff','.tsv')

def names():
    paths=[]
    for f in sorted(ROOT.rglob('*')):
        rel=f.relative_to(ROOT)
        if not f.is_file() or SKIP&set(rel.parts) or rel.as_posix()==SUMS:continue
        paths.append(rel.as_posix())
    need=REQUIRED+[f'figures/{n}_{lang}.png' for n in FIGURES for lang in ('ru','en')]
    need+=['src/'+f.name for f in (ROOT/'src').glob('*.py')]
    reg=json.loads((ROOT/'data'/'registry.json').read_bytes())
    need+=['data/daily/'+n+'.csv' for n in list(reg)+['google','google_unlinked']]
    missing=[p for p in need if p not in paths]
    assert not missing,missing
    for p in paths:
        f=ROOT/p
        assert f.stat().st_size>0,p
        assert f.stat().st_size<50_000_000,p            # GitHub accepts files below 100 MB and warns above 50 MB
        if p.endswith(TEXT) and not p.startswith('v1.1/'):
            s=f.read_text(encoding='utf-8-sig')
            assert not any(st in s.lower() for st in [':\\'+'users\\','_da'+'yly','@ya'+'ndex.ru']),p
    return paths

def links(doc):
    """Relative links and images of a Markdown file."""
    return [u.split('#')[0] for u in re.findall(r'\]\(([^)\s]+)\)',doc) if not re.match(r'^(https?:|mailto:|#)',u)]

def checks(paths):
    import pandas as pd
    tbl=lambda f:pd.read_csv(ROOT/'outputs'/(f+'.csv'))
    reg=json.loads((ROOT/'data'/'registry.json').read_bytes())
    total=sum(m['n'] for m in reg.values())
    assert len(reg)==42 and total==140414255
    est=tbl('contrasts')
    q=est[(est.variant=='main')&(est.collection=='all')].set_index(['series','test'])
    h6,h7=q.loc[('VIOLENT','H6')],q.loc[('PROPERTY','H7')]
    en=(ROOT/'README.md').read_text(encoding='utf8');ru=(ROOT/'README_RU.md').read_text(encoding='utf8')
    cff=(ROOT/'CITATION.cff').read_text(encoding='utf8')
    # headline numbers of both READMEs are taken from the output tables
    for doc,dec,sep in [(en,'.',','),(ru,',','\u00a0')]:
        assert f'{total:,}'.replace(',',sep) in doc
        for row in (h6,h7):
            assert ('+%.2f'%row.effect).replace('.',dec)+'%' in doc.replace('\u00a0%','%'),row.name
        assert f'{int(h6.positive)} of {int(h6.k)}' in doc or f'{int(h6.positive)} из {int(h6.k)}' in doc
        assert f'{int(h7.positive)} of {int(h7.k)}' in doc or f'{int(h7.positive)} из {int(h7.k)}' in doc
        assert DOI in doc and 'version-'+VERSION in doc
    assert f'version: "{VERSION}"' in cff and DOI in cff
    assert ('## ['+VERSION+']') in (ROOT/'CHANGELOG.md').read_text(encoding='utf8')
    old=tbl('legacy_218')
    assert len(old)==218
    for db in reg:
        for f in ('docs/data_sources_RU.md','docs/data_sources_EN.md'):
            assert chr(96)+db+chr(96) in (ROOT/f).read_text(encoding='utf8'),(f,db)
    for f in [s for s in paths if s.endswith('.md') and not s.startswith('v1.1/')]:
        doc=(ROOT/f).read_text(encoding='utf8')
        assert doc.startswith('# ') and '\ufffd' not in doc,f
        for ref in links(doc):
            target=(ROOT/f).parent/ref
            assert target.exists(),(f,ref)
    for f in ('docs/Seleno_Gravitational_Rhythm_2_RU.pdf','docs/Seleno_Gravitational_Rhythm_2_EN.pdf'):
        head=(ROOT/f).read_bytes()[:5]
        assert head==b'%PDF-',f
    print('Documents: headline numbers match the output tables; all relative links resolve.')

def release():
    if not __debug__:raise SystemExit('Disable -O.')
    incl=names();checks(incl)
    print('Parts:',dict(Counter(n.split('/')[0] if '/' in n else 'root' for n in incl)))
    lines=''.join(f'{hashlib.sha256((ROOT/n).read_bytes()).hexdigest()}  {n}\n' for n in incl)
    (ROOT/SUMS).write_bytes(lines.encode('utf8'))
    size=sum((ROOT/n).stat().st_size for n in incl)
    print('Files:',len(incl),'Bytes:',size,'->',SUMS)

if __name__=='__main__':release()
