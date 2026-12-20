"""Optional association module for already audited independent rows."""
import numpy as np
from scipy import stats

def association(x,y,*,method,alpha=.05,seed=17):
    x=np.asarray(x,float);y=np.asarray(y,float)
    if x.shape!=y.shape or x.ndim!=1 or not 0<alpha<1:raise ValueError('alignment or alpha')
    good=np.isfinite(x)&np.isfinite(y)
    r=dict(method=method,alpha=alpha,n=int(sum(good)),excluded_indices=np.where(~good)[0].tolist())
    x=x[good];y=y[good]
    if len(x)<4 or not np.ptp(x) or not np.ptp(y):return dict(r,issue='insufficient or constant')
    if method=='pearson':
        r['estimate'],r['p']=map(float,stats.pearsonr(x,y))
        z=np.arctanh(np.clip(r['estimate'],-1,1)) if abs(r['estimate'])<1 else None
        r['fisher_ci']=np.tanh(z+np.array([-1,1])*stats.norm.isf(alpha/2)/np.sqrt(len(x)-3)).tolist() if z is not None else None
        if len(x)<=5000:
            loo=[np.corrcoef(np.delete(x,i),np.delete(y,i))[0,1] for i in range(len(x)) if np.ptp(np.delete(x,i)) and np.ptp(np.delete(y,i))]
            r['leave_one_out_range']=[float(min(loo)),float(max(loo))] if loo else None
    elif method=='spearman':
        a,b=map(stats.rankdata,(x,y))
        a-=a.mean();b-=b.mean()
        a/=np.linalg.norm(a);b/=np.linalg.norm(b)
        rho=float(a@b)
        rng=np.random.default_rng(seed)
        hits=sum(abs(a@rng.permutation(b))>=abs(rho)-1e-12 for _ in range(9999))
        vals=[]
        for _ in range(2000):
            k=rng.integers(len(x),size=len(x))
            if np.ptp(x[k]) and np.ptp(y[k]):vals.append(np.corrcoef(stats.rankdata(x[k]),stats.rankdata(y[k]))[0,1])
        r.update(estimate=rho,p=float((hits+1)/10000),permutations=9999,seed=seed,valid_bootstrap=len(vals),
                 percentile_ci=np.quantile(vals,[alpha/2,1-alpha/2]).tolist() if len(vals)>=1900 else None)
    else:raise ValueError('choose pearson or spearman')
    return r
