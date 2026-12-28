"""Conditional Poisson sensitivity. Exact calendar strata and robust correlated quarter scores.
The linear model remains primary. This module is an alternative observation model, not new data.
"""
from model import *
from contour1 import REG,eligible,family_data,covariates,COHORTS

def ratio(a):
    s=stats_for(a)
    for k in ['effect','low','high']:s[k]=100*np.expm1(s[k])
    s['se_log']=s.pop('se')
    return s

class P:
    def __init__(self,d,y):
        self.y=y.astype(float);self.D=d
        self.tot=np.bincount(d.code,weights=self.y)
        self.X=d.Z
        self.null=self.fit(self.X,None)
    def fit(self,x,warm):
        D=self.D;y=self.y;ci=D.code
        npar=x.shape[1]
        b=np.zeros(npar)
        if warm is not None:b[:len(warm)]=warm
        for it in range(30):
            v=np.exp(np.clip(x@b,-35,35)); ds=np.bincount(ci,weights=v)
            rel=v/ds[ci];mu=self.tot[ci]*rel
            xx=x-(D.avg@(x*(rel*D.size[ci])[:,None]))[ci]
            H=xx.T@(xx*mu[:,None])
            score=x.T@(y-mu)
            if abs(score).max()<1e-6:
                inv=linalg.pinvh(H,rtol=1e-10)
                if warm is None:return b
                return b,inv,xx,mu,it
            step=linalg.pinvh(H,rtol=1e-10)@score
            b+=step*min(1.,2./max(1e-12,np.max(np.abs(xx@step))))
        raise RuntimeError('Poisson failed to converge')
    def contrast(self,x,h):
        d=self.D
        z=d.remove(x); norms=np.sqrt((z*z).sum(axis=0))
        xnew=np.column_stack([self.X,z/norms])
        b,inv,xx,mu,it=self.fit(xnew,self.null)
        h2=np.r_[np.zeros(self.X.shape[1]),h/norms]
        q=np.zeros(NQ);q[d.q]=d.Qagg@((xx@(inv@h2))*(self.y-mu))*np.sqrt((d.ne-1)/(d.df-len(h)))
        return dict(b=float(h2@b),q=q,active=d.q,n=d.n,total=self.y.sum(),n1=None,n0=None)

def split(d,k):
    if k in ('W_ONLY','GAPS_ONLY','NEAR_NEW','LATE_QUARTER'):
        a,b={'W_ONLY':(['W10','W11','W12'],['W4','W5','W6']),'GAPS_ONLY':(['D'],['B']),
             'NEAR_NEW':(['W1','W2','W3'],['W7','W8','W9']),'LATE_QUARTER':(['W10','W11','W12'],['W7','W8','W9'])}[k]
        return np.column_stack([d.E[a].sum(axis=1),d.E[b].sum(axis=1)]),np.array([1.,-1.])
    return d.features(k)

def run():
    groups={};rows=[];parts=[]
    for db,m in REG.items():
        if m['kind']!='crime':continue
        t=frame(db);t=t[t.use==1];y=family_data(db,t)
        d=Design(t.index,**covariates(m,'full'))
        for f,ks in [('PROPERTY',['H7','H8','BQ','BQ3']),('VIOLENT',['H6','H2c','W_ONLY','GAPS_ONLY','NEAR_NEW'])]:
            if not eligible(db,f) or f not in y:continue
            l=d.regress(y[[f]].values,ks,extra={k:split(d,k) for k in ks})
            pp=P(d,y[f].to_numpy())
            for k in ks:
                v=pp.contrast(*split(d,k));u=elem(l,k,0,d,y[f].sum())
                rows.append(dict(db=db,series=f,test=k,n=int(v['total']),linear=u['b'],**ratio(v)))
                groups.setdefault((f,k),{})[db]=(v,u)
        print('poisson',db,flush=True)
    for (f,k),v in groups.items():
        for c,sub in COHORTS.items():
            keep=[a for db,a in v.items() if REG[db]['collection'] in sub]
            if not keep:continue
            z,u=[pool(list(a)) for a in zip(*keep)]
            parts.append(dict(collection=c,series=f,test=k,k=len(keep),events=z['total'],linear=u['b'],linear_p=stats_for(u)['p'],
                              positive=sum(a[0]['b']>0 for a in keep),**ratio(z)))
    table(pd.DataFrame(rows),'poisson_sources');table(pd.DataFrame(parts),'poisson')
    a=frame('nyc911');a=a[a.use==1]
    checks=[];saved={}
    for ep,sel in [('full',a.index.year>0),('pre',a.index<'2020-03-01'),('post',a.index>='2021-07-01')]:
        t=a[sel];d=Design(t.index,-5,'US','nyc')
        for k in ['BQ','PRE_Q']:
            sub=[]
            for name in ['TRANSIT','INSIDE']:
                p=P(d,t['RAW_EDP_'+name].values)
                est=p.contrast(*d.features(k))
                sub.append(est);checks.append(dict(epoch=ep,test=k,series=name,**ratio(est)))
            v=diff(*sub);saved[ep,k]=v
            checks.append(dict(epoch=ep,test=k,series='ratio_of_ratios',**ratio(v)))
    for k in ['BQ','PRE_Q']:
        checks.append(dict(epoch='post_vs_pre',test=k,series='ratio_of_ratios',**ratio(diff(saved['post',k],saved['pre',k]))))
    table(pd.DataFrame(checks),'edp_poisson')

if __name__=='__main__':run()
