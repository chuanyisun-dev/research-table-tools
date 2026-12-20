"""Preplanned contrasts. All directions are first minus second."""
from itertools import combinations
import numpy as np
from scipy import stats as s

def desc(x,alpha):
    n=len(x)
    if not n:return dict(n=0)
    q=np.quantile(x,[0,.25,.5,.75,1])
    r=dict(n=n,mean=x.mean(),min=q[0],q1=q[1],median=q[2],q3=q[3],max=q[4],iqr=q[3]-q[1])
    if n>1:
        r['sd']=x.std(ddof=1)
        r['mean_ci_t']=interval(x.mean(),r['sd']/np.sqrt(n),n-1,alpha)
    if n>=3 and np.ptp(x)>0:
        r['skew']=s.skew(x,bias=False)
        if n<=5000:r['shapiro_p']=s.shapiro(x).pvalue
    return r

def interval(est,se,df,a):
    delta=s.t.isf(a/2,df)*se
    return [est-delta,est+delta]

def holm(rows):
    valid=sorted([r for r in rows if 'p' in r],key=lambda r:r['p'])
    prev=0
    for i,r in enumerate(valid):
        prev=max(prev,min(1,(len(rows)-i)*r['p']))
        r['p_holm']=prev

def welch_f(groups):
    k=len(groups)
    n=np.array([len(x) for x in groups])
    w=n/np.array([x.var(ddof=1) for x in groups])
    m=np.array([x.mean() for x in groups])
    b=np.sum((1-w/w.sum())**2/(n-1))/(k*k-1)
    f=np.sum(w*(m-np.average(m,weights=w))**2)/(k-1)/(1+2*(k-2)*b)
    df=1/(3*b)
    return dict(method='Welch ANOVA',F=f,df1=k-1,df2=df,p=s.f.sf(f,k-1,df))

def compare(xs,labels,c):
    a=c.get('alpha',.05)
    paired=c['design']=='paired'
    rank=c.get('method','welch')=='rank'
    if not 0<a<1 or c.get('method','welch') not in ('welch','rank'):raise ValueError('check alpha/method')
    if paired and (len(xs)!=2 or len(xs[0])!=len(xs[1]) or rank):raise ValueError('requires two aligned groups, paired t only')
    r={'alpha':a,'groups':{k:desc(x,a) for k,x in zip(labels,xs)},'contrasts':[],'warnings':[]}
    if any(len(x)<2 for x in xs):
        r['warnings'].append('insufficient data in at least one group')
        return r
    if paired:r['differences']=desc(xs[0]-xs[1],a)
    else:
        deviations=[abs(x-np.median(x)) for x in xs]
        if any(np.ptp(x)>0 for x in deviations):
            r['brown_forsythe_p']=s.levene(*xs,center='median').pvalue
    diag=[r['differences']] if paired else list(r['groups'].values())
    if any(d.get('shapiro_p',1)<a or d['n']<5 for d in diag):
        r['warnings'].append('check tails, sample size and influential observations before interpretation')
    if len(xs)>2:
        if rank and np.ptp(np.concatenate(xs)):
            h,p=s.kruskal(*xs)
            r['omnibus']=dict(method='Kruskal-Wallis',H=h,df=len(xs)-1,p=p)
        elif not rank and all(np.ptp(x)>0 for x in xs):
            r['omnibus']=welch_f(xs)
        else:r['warnings'].append('degenerate omnibus variance')
    pairs=list(combinations(range(len(xs)),2))
    for i,j in pairs:
        x,y=xs[i],xs[j]
        n,m=len(x),len(y)
        d=x.mean()-y.mean()
        z=dict(first=labels[i],second=labels[j],n=[n,m],mean_difference=d)
        r['contrasts'].append(z)
        if rank:
            u,p=s.mannwhitneyu(x,y,alternative='two-sided',method='auto')
            z.update(method='Mann-Whitney',U=u,p=p,cliff_delta=2*u/(n*m)-1)
            rng=np.random.default_rng(c.get('seed',17))
            def delta():
                xx=rng.choice(x,n);yy=np.sort(rng.choice(y,m))
                return (np.searchsorted(yy,xx,'left')+np.searchsorted(yy,xx,'right')).mean()/m-1
            z['delta_ci_percentile_2000']=np.quantile([delta() for _ in range(2000)],[a/2,1-a/2]).tolist()
            continue
        if paired:
            d=(x-y).mean()
            z.update(mean_difference=d,method='paired t')
            sd=(x-y).std(ddof=1)
            se=sd/np.sqrt(n);df=n-1
            if sd:z['dz']=d/sd
        else:
            z['method']='Welch t'
            v=x.var(ddof=1)/n;w=y.var(ddof=1)/m
            se=np.sqrt(v+w)
            if se:
                df=(v+w)**2/(v*v/(n-1)+w*w/(m-1))
                pooled=np.sqrt(((n-1)*n*v+(m-1)*m*w)/(n+m-2))
                z['hedges_g_approx']=(1-3/(4*(n+m-2)-1))*d/pooled
        if not se:
            z['issue']='zero standard error'
            r['warnings'].append(z['issue'])
            continue
        t=d/se
        z.update(t=t,df=df,se=se,p=2*s.t.sf(abs(t),df),
                 difference_ci=interval(d,se,df,a),family_ci_bonferroni=interval(d,se,df,a/len(pairs)))
        if (z['p']<a)!=(z['difference_ci'][0]>0 or z['difference_ci'][1]<0) and abs(z['p']-a)>1e-9:
            raise ArithmeticError('CI and p mismatch')
    holm(r['contrasts'])
    return r
