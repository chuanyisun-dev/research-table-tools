"""python analyze.py data.csv plan.json NEW_OUTPUT_DIRECTORY"""
import csv,json,sys,hashlib,sqlite3,platform
from collections import Counter,defaultdict
from pathlib import Path
from contextlib import closing
import numpy as np
import scipy
from inference import compare

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(p,obj):
    p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False,default=lambda x:x.item()),'utf8')

def read(p,c):
    if c.get('table'):
        with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA trusted_schema=OFF')
            name=c['table']
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name=? AND type='table'",(name,)).fetchone():
                raise ValueError('table missing')
            q='SELECT * FROM "'+name.replace('"','""')+'"'
            cur=db.execute(q)
            h=[x[0] for x in cur.description]
            rows=cur.fetchall()
            meta=dict(sql=q,schema=db.execute('select * from pragma_table_info(?)',(name,)).fetchall())
    else:
        enc=c.get('encoding','utf-8-sig')
        with p.open(encoding=enc,newline='') as f:
            reader=csv.reader(f,delimiter=c.get('delimiter','\t' if p.suffix=='.tsv' else ','),strict=True)
            h=next(reader,[]);rows=list(reader)
        meta=dict(encoding=enc)
    if not h or len(h)!=len(set(h)) or not all(h) or any(len(r)!=len(h) for r in rows):raise ValueError('ambiguous table layout')
    return [dict(zip(h,r)) for r in rows],dict(meta,columns=h)

def run(src,plan,out):
    p,plan,out=map(Path,(src,plan,out))
    c=json.loads(plan.read_text('utf-8-sig'))
    stamp=digest(p)
    data,meta=read(p,c)
    labels=c['levels'];key=c.get('id')
    paired=c['design']=='paired'
    if c['design'] not in ('paired','independent') or (paired and (not key or len(labels)!=2)):raise ValueError('design or pair ID')
    if len(labels)<2 or not all(isinstance(v,str) and v for v in labels) or len(set(labels))!=len(labels):raise ValueError('distinct text levels required')
    if not c.get('unit') or not c.get('basis'):raise ValueError('supply unit and source/decision basis')
    if not {c['group'],c['value'],*([key] if key else [])}<=set(meta['columns']):raise ValueError('check column names')
    out.mkdir(parents=True,exist_ok=False)
    dump(out/'plan.json',c)
    missing=set(c.get('missing',[]))|{''}
    def val(x):return '' if x is None else str(x).strip()
    audit=[];keys=defaultdict(list);seen={}
    for i,row in enumerate(data,2):
        g=val(row[c['group']]);raw=row[c['value']]
        uid=val(row[key]) if key else str(i)
        rec=dict(record=i,id=uid,group=g,raw=raw,state='use')
        audit.append(rec)
        sig=tuple(row.values())
        if sig in seen:rec['same_as']=seen[sig]
        else:seen[sig]=i
        if g in missing:rec['state']='missing_group'
        elif g not in labels:rec['state']='outside_plan'
        elif uid in missing and key:rec['state']='missing_id'
        else:
            if key:keys[(uid,g if paired else '')].append(rec)
            if val(raw) in missing:rec['state']='missing_value';continue
            try:x=float(val(raw))
            except ValueError:rec['state']='parse_error';continue
            if not np.isfinite(x):rec['state']='nonfinite';continue
            rec['x']=x
            if not c.get('min',-np.inf)<=x<=c.get('max',np.inf):rec['state']='outside_bounds'
    for rows in keys.values():
        if len(rows)>1:
            for r in rows:
                r['key_collision']=True
                if r['state']=='use':r['state']='ambiguous_id'
    groups={g:{} for g in labels}
    for r in audit:
        if r['state']=='use':groups[r['group']][r['id']]=r
    if paired:
        shared=set.intersection(*(set(m) for m in groups.values()))
        for m in groups.values():
            for uid in set(m)-shared:m.pop(uid)['state']='unpaired'
    xs=[]
    for g,m in groups.items():
        rows=[m[k] for k in sorted(m)]
        x=np.array([r['x'] for r in rows],float);xs.append(x)
        if len(x)>=4:
            lo,hi=np.quantile(x,[.25,.75]);pad=1.5*(hi-lo)
            for r in rows:
                if not lo-pad<=r['x']<=hi+pad:r['iqr_flag']=True
    dump(out/'ledger.json',audit)
    with (out/'used.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['record','id','group','value'])
        for g,m in groups.items():
            for uid in sorted(m):w.writerow([m[uid]['record'],uid,g,m[uid]['x']])
    r=compare(xs,labels,c)
    counts=Counter(z['state'] for z in audit)
    if counts['use']!=sum(map(len,xs)) or digest(p)!=stamp:raise ValueError('source or totals changed')
    for flag in ('iqr_flag','key_collision','same_as'):
        if any(flag in z for z in audit):r['warnings'].append('inspect ledger: '+flag)
    if len(data)!=counts['use']:r['warnings'].append('review exclusions by level and mechanism')
    r.update(source=p.name,sha256=stamp,metadata=meta,case_id=c['case_id'],unit=c['unit'],
             rows=len(data),actions=counts,by_level={g:Counter(z['state'] for z in audit if z['group']==g) for g in labels},
             environment=[platform.python_version(),np.__version__,scipy.__version__,sqlite3.sqlite_version],
             seed=c.get('seed',17),status='review' if r['warnings'] else 'computed')
    dump(out/'analysis.json',r)
    if c.get('plot') and counts['use']:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(7,4.5),layout='constrained')
        rng=np.random.default_rng(r['seed'])
        if paired:ax.plot([0,1],np.stack(xs),color='#7792a4',alpha=.28,lw=.7)
        for i,x in enumerate(xs):
            if len(x):
                ax.scatter(i+(np.zeros(len(x)) if paired else rng.uniform(-.12,.12,len(x))),x,s=14,color='#116b72',alpha=.55)
                ax.plot([i-.18,i+.18],[np.median(x)]*2,lw=2,color='#b64b1d')
        ax.set_xticks(range(len(labels)));ax.set_xticklabels([f'{g}\nn={len(x)}' for g,x in zip(labels,xs)])
        ax.set_ylabel(c['value']+' ('+c['unit']+')')
        ax.set_title('Observed values and group medians')
        ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
        fig.savefig(out/'groups.png',dpi=160);plt.close(fig)
    return r
if __name__=='__main__':
    result=run(*sys.argv[1:])
    print(result['status'],result['actions'],result['warnings'])
