"""Exploratory contour: retain all effects, their uncertainty, support and non-overlapping periods."""
from model import *
from contour1 import REG,ENDPOINT
GSET={'sleep':['insomnia','cant sleep','how to fall asleep','sleep problems'],
 'fatigue':['fatigue','exhaustion','burnout','brain fog'],
 'low_drive':['apathy','empty inside','no motivation','dont want to do anything'],
 'thoughts':['overthinking','anxiety','nervous','panic attack'],
 'distress':['stress','depression','sadness','anxiety'],
 'attention':['adhd','focus','concentration','how to focus'],
 'practice':['meditation','guided meditation','manifestation'],
 'price':['cheap','discount','coupon','best price']}
EXTRAS=['BQ','BQ3','H1','H6','H7','H8','PRE_Q','POST_Q','PRE_S','POST_S','ACTIVE','DvsGaps','TAIL_A','TAIL_B','TAIL_C','TAIL_D']
MAINKEYS=WINS+EXTRAS+TRIGGERS+[k+':WIN3' for k in TRIGGERS]
OLD=jread(D/'reference_rows.json')
DI=pd.read_csv(D/'dictionary_single.csv')
INV=pd.read_csv(D/'google_inventory.csv').set_index('keyword')

def periods(idx):
    return dict(full=np.ones(len(idx),bool),pre2014=idx.year<=2014,mid=(idx>='2015-01-01')&(idx<'2020-03-01'),pre=idx<'2020-03-01',post=idx>='2021-07-01')

def ready(y,db):
    core=db.startswith('nyc')
    if core:return y.loc[y.use==1]
    return y.loc[(y.index<='2026-05-31')&(era(y.index)!=0)]

def greg(y,cols,idx,db,ep,keys=MAINKEYS,scale_by='mean',variant='main',extra=None):
    if len(idx)<250:return []
    w='nyc' if db in ('nycems','nyc911') else None
    d=Design(idx,-5,'US',weather=w)
    a=y.loc[idx,cols]
    groups={};result=[]
    z=a.dropna(axis=1)
    zs=z.std(axis=0); z=z.loc[:,zs>1e-10]
    names=list(z)
    if not names:return []
    matrices=d.regress(z,keys,scale_by=scale_by,extra=extra)
    sums=z.sum().values;nonzero=z.ne(0).mean().values
    means=sums/len(z)
    for k,r in matrices.items():
        for i,name in enumerate(names):
            a=elem(matrices,k,i,d,sums[i]); st=detail(a)
            if not np.isfinite(st['p']):continue
            row=dict(db=db,code=name,epoch=ep,test=k,unit='residual_sd' if scale_by=='sd' else 'pct_mean',variant=variant,mean=means[i],nonzero=nonzero[i],**st)
            if scale_by=='sd':
                row['events']=None
                row['nonzero']=1-INV.loc[name,'zero'] if name in INV.index else np.nan
                row['mean']=np.nan
            result.append(row)
    return result

def google():
    w=ready(frame('google'),'google')
    assert w.shape[1]==139 and w.notna().all().all()
    # Within-month normalization avoids long multiplicative chains.
    def monthly(a):
        gg=a.groupby(a.index.to_period('M'))
        return ((a-gg.transform('mean'))/gg.transform('std').replace(0,np.nan)).fillna(0.)
    m=monthly(w); mix=pd.DataFrame(index=w.index);groups={}
    for name,keys in GSET.items():
        for tag,sub in [('all',keys),('dense',[k for k in keys if INV.loc[k,'zero']<=.3])]:
            if not sub:continue
            col=name+'_'+tag
            mix[col]=m[sub].mean(axis=1)
            groups[col]=sub
    jd(D/'trends_groups.json',groups)
    allrows=[];sens=[]
    z=ready(frame('google_unlinked'),'google')
    for epoch,mask in periods(w.index).items():
        if epoch not in ('pre','post','full'):continue
        idx=w.index[mask]
        allrows+=greg(m,list(m),idx,'google',epoch,scale_by='sd')
        allrows+=greg(mix,list(mix),idx,'google_groups',epoch,scale_by='sd')
        subset=['PHASE_FirstQ','PHASE_Quadrature','PHASE_LastQ:WIN3','PHASE_Quadrature:WIN3','PHASE_New','PHASE_Full','PHASE_Syzygy','PHASE_Syzygy:WIN3','PRE_Q','DvsGaps']
        sens+=greg(w,list(w),idx,'google',epoch,subset,'sd','as_stored')
        # Constant/all-zero raw segments were not imputed. Do not compare variants on different days.
        sens+=greg(z,list(z),idx,'google',epoch,subset,'sd','unlinked_complete')
    table(pd.DataFrame(sens),'google_checks',True)
    return allrows

def singles():
    rows=[]
    for db,nm in [('nycems','NYC_EMS'),('nyc911','NYC_911')]:
        a=ready(frame(db),db)
        names=list(DI[DI.db_name==nm].code)
        names+=sorted({r['code'] for r in OLD if r['source']=='single_db' and r['code'] in a and r['code'] not in names and (r['code']!='EDP' or db=='nycems')})
        if db=='nyc911':names+=['RAW_EDP_INSIDE','RAW_EDP_OUTSIDE','RAW_EDP_TRANSIT','EDP','ASSAULT','OLD_ALL','ALL']
        else:names+=['PSYCH','ALL']
        for ep,mask in periods(a.index).items():
            if db=='nyc911' and ep in ('pre2014','mid'):continue
            rows+=greg(a,names,a.index[mask],db,ep)
        print(db,'signals',len(names),flush=True)
    return rows

def scenes():
    y=ready(frame('nyc911'),'nyc911')
    rows=[];effects=['BQ','BQ3','PRE_Q','W4','W10','H8','H6','W11','W2','W8','PRE_S','POST_S','DvsGaps']
    for ep,mask in periods(y.index).items():
        if ep not in ('pre','post','full'):continue
        for clock in ['','_DAY','_NIGHT']:
            idx=y.index[mask&((y.index.year!=2020) if clock else True)]
            if len(idx)<500:continue
            d=Design(idx,-5,'US','nyc');x=y.loc[idx]
            arr={}
            for loc in ['INSIDE','OUTSIDE','TRANSIT']:
                e=x['RAW_EDP_'+loc+clock];o=x['RAW_NONEDP_'+loc+clock]
                if not clock:arr['old_'+loc]=x['AMBULANCE CASE: EDP/'+loc]
                arr['count_'+loc]=e;arr['ambulance_'+loc]=e+o
                arr['share_'+loc]=100*e/(e+o)
                arr['assault_'+loc]=x['RAW_ASSAULT_'+loc+clock]
            a=pd.DataFrame(arr).dropna(axis=1); names=list(a); means=a.mean().to_dict()
            fits=d.regress(a,effects)
            for k in effects:
                parts={nm:elem(fits,k,i,d,means[nm]*len(idx)) for i,nm in enumerate(names)}
                for prefix in ['count','old','share','assault','ambulance']:
                    for loc in ['TRANSIT','OUTSIDE']:
                        k1=prefix+'_'+loc;k2=prefix+'_INSIDE'
                        if k1 in parts and k2 in parts:
                            delta=diff(parts[k1],parts[k2]);delta.update(n=len(idx),n1=parts[k1]['n1'],n0=parts[k1]['n0'])
                            parts[k1+'_minus_INSIDE']=delta
                for nm,b in parts.items():
                    rows.append(dict(db='nyc911',epoch=ep,clock=clock[1:] or 'ALL',series=nm,test=k,mean=means.get(nm),**stats_for(b),days=b['n'],exposed=b['n1'],reference=b['n0']))
    out=pd.DataFrame(rows);out['q_scene']=adjust(out.p)
    table(out,'edp_scenes')

def legacy_cross(exact=True):
    fams={'PURE_VEHICLE_THEFT':'PURE_VEHICLE_THEFT','PURE_ROBBERY':'PURE_ROBBERY','PROPERTY_CRIME':'PROPERTY'}
    out=[]
    for row in OLD:
        if row['source']!='cross_city':continue
        col=fams[row['code']]; key=row['trigger']+('' if str(row['lag'])=='0' else ':'+str(row['lag']))
        for ep in ['pre2014','pre','mid','post','full']:
            pieces=[];cities=[]
            for name in ['chicago','nyc','philly','la','sf']:
                m=REG[name];t=frame(name)
                if exact and name=='philly' and col=='PROPERTY':
                    # v1.1 dictionary lists 5 categories, but the original fitted
                    # table contains 4. Non-residential burglary missed its volume threshold.
                    ph=ld(D/'philly_v1_property.csv').loc[t.index]
                    assert np.allclose(t.PROPERTY,ph.PROPERTY_EXPANDED)
                    t['PROPERTY']=ph.PROPERTY_V1
                b=t[(t.use==1)&periods(t.index)[ep]]
                if len(b)<300 or col not in t or b[col].mean()<=0:continue
                d=Design(b.index,m['tz'],m['country'],m['weather'])
                res=d.regress(b[[col]],[key])
                if key in res:
                    pieces.append(elem(res,key,0,d,b[col].sum()));cities.append(name)
            if pieces:
                a=pool(pieces)
                out.append(dict(id=row['id'],epoch=ep,db='core_legacy',k=len(pieces),positive=sum(v['b']>0 for v in pieces),dbs=';'.join(cities),code=row['code'],test=key,unit='pct_mean',**detail(a)))
    return pd.DataFrame(out)

def compare(all2):
    c=legacy_cross();table(c,'legacy_cross')
    table(legacy_cross(False),'legacy_cross_expanded')
    lookup={(db,k,ex,ep):i for i,(db,k,ex,ep) in enumerate(zip(all2.db,all2.code,all2.test,all2.epoch))}
    result=[]
    for r in OLD:
        name=r['code'];ep=r['epoch'].lower();scope=r['source']
        if scope=='google_trends':db='google';name=name.lower()
        elif scope=='single_db':db='nycems' if name in REG['nycems']['series'] else 'nyc911'
        else:db='core_legacy'
        key=r['trigger']+('' if str(r['lag'])=='0' else ':'+str(r['lag']))
        line=dict(id=r['id'],source=db,code=name,label_ru=r['label_ru'],original_epoch=r['epoch'],tier_v1=r['tier'],test=key,old_g=r['value'],new_unit='residual_sd' if db=='google' else 'pct_mean')
        if db=='google':line['zero_share']=INV.loc[name,'zero']
        for tag,target in [('same_period',ep),('full','full'),('post','post'),('mid','mid')]:
            if db=='core_legacy':
                res=c[(c.id==r['id'])&(c.epoch==target)]
                row=res.iloc[0] if len(res) else None
            else:
                i=lookup.get((db,name,key,target))
                row=all2.iloc[i] if i is not None else None
            if row is None:continue
            for field in ('effect','low','high','p'):line[tag+'_'+field]=row[field]
            line[tag+'_same_sign']=int(row.effect*r['value']>0)
        result.append(line)
    u=pd.DataFrame(result)
    for ep in ['post','full']:u[ep+'_q218']=adjust(u[ep+'_p'])
    table(u,'legacy_218')
    print('linked',len(u),'missing',u.same_period_effect.isna().sum(),u.post_effect.isna().sum())
    assert len(u)==218 and u.same_period_effect.notna().all() and u.post_effect.notna().all()

def main():
    scenes();g=google();print('google estimates',len(g),flush=True)
    rows=singles()+g
    v=pd.DataFrame(rows)
    v['domain']=np.where(v.test.isin(WINS),'windows',np.where(v.test.str.startswith(('WAVE_','PHASE_')),'legacy_flags','contrasts'))
    v['q_family']=v.groupby(['db','epoch','domain']).p.transform(lambda x:adjust(x))
    v['q_full_panel']=np.nan
    sub=(v.epoch=='full')&v.test.isin(WINS)&(v.db!='google_groups')
    v.loc[sub,'q_full_panel']=adjust(v.loc[sub,'p'])
    v['quality']=np.where(v.db=='google',np.where(v.nonzero>=.7,'dense','sparse'),np.where(v.db=='google_groups','composite',np.where(v['mean']>=5,'regular','rare')))
    v['direction']=np.where(v.effect>0,'up','down')
    tag=(v.epoch=='full')&v.test.isin(WINS)
    a=v[tag].copy()
    for ep in ['pre','post']:
        h=v[(v.epoch==ep)&v.test.isin(WINS)][['db','code','test','effect','p']]
        a=a.merge(h.rename(columns={'effect':ep+'_effect','p':ep+'_p'}),how='left',on=['db','code','test'],validate='one_to_one')
    a['both_signs']=(a.pre_effect*a.post_effect>0)&(a.effect*a.post_effect>0)
    table(a,'profiles_16',True)
    table(v,'contour2',True)
    compare(v)
    print('full profiles',len(a),'q<.05',int((a.q_full_panel<.05).sum()))

if __name__=='__main__':main()
