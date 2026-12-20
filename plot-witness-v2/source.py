"""Read one snapshot, retaining logical row numbers."""
import csv,hashlib,sqlite3,math
from contextlib import closing
from datetime import date
from collections import Counter
from pathlib import Path

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path,c):
    p=Path(path)
    info=dict(source=p.name,sha256=sha(p))
    if c.get('table'):
        with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA trusted_schema=OFF')
            name=c['table']
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name=? AND type='table'",(name,)).fetchone():
                raise ValueError('missing table')
            sql='SELECT * FROM "'+name.replace('"','""')+'"'
            cursor=db.execute(sql)
            head=[x[0] for x in cursor.description]
            rows=cursor.fetchall()
            info.update(sql=sql,schema=db.execute('select * from pragma_table_info(?)',(name,)).fetchall())
    else:
        enc=c.get('encoding','utf-8-sig')
        sep=c.get('delimiter','\t' if p.suffix.lower()=='.tsv' else ',')
        with p.open(encoding=enc,newline='') as f:
            it=csv.reader(f,delimiter=sep,strict=True)
            head=next(it,[]);rows=list(it)
        info.update(encoding=enc,delimiter=sep)
    if not head or not all(head) or len(head)!=len(set(head)) or any(len(r)!=len(head) for r in rows):
        raise ValueError('check headers and widths')
    if sha(p)!=info['sha256']:raise ValueError('source changed')
    info.update(columns=head,rows=len(rows))
    return [dict(zip(head,r)) for r in rows],info

def prepare(rows,info,c):
    kind=c['kind']
    if kind not in ['scatter','distribution','time']:raise ValueError('unsupported plot')
    g=c.get('group')
    if kind=='distribution' and not g:raise ValueError('supply group')
    fields=[c['y']]+([c['x']] if kind!='distribution' else [])
    if g:fields.append(g)
    if c.get('id'):fields.append(c['id'])
    if not set(fields)<=set(info['columns']):raise ValueError('check field names')
    seen={};ledger=[];times=set()
    for i,row in enumerate(rows,2):
        raw={k:row[k] for k in fields}
        vals={k:'' if v is None else str(v).strip() for k,v in raw.items()}
        r=dict(row=i,raw=raw,issues=[],group=vals[g] if g else 'All')
        sig=tuple(row.values())
        if sig in seen:r['same_as']=seen[sig]
        else:seen[sig]=i
        for k in fields:
            if k==c.get('id') and k not in [c.get('x'),c['y'],g]:continue
            if vals[k] in ['']+c.get('missing',{}).get(k,[]):r['issues'].append('missing '+k)
        for dim in (['y'] if kind=='distribution' else ['x','y']):
            k=c[dim]
            if 'missing '+k in r['issues']:continue
            try:
                if kind=='time' and dim=='x':
                    num=date.fromisoformat(vals[k]).toordinal()
                else:num=float(vals[k])
                if not math.isfinite(num):raise ValueError
            except ValueError:
                r['issues'].append('invalid '+k);continue
            if c.get(dim+'log') and num<=0:raise ValueError('nonpositive '+k+' on log scale at '+str(i))
            r[dim]=num
        if kind=='time' and 'x' in r and r['group']:
            key=(r['group'],r['x'])
            if key in times:raise ValueError('multiple values on one date: define aggregation or series')
            times.add(key)
        ledger.append(r)
    good=[r for r in ledger if not r['issues']]
    if not good:raise ValueError('no drawable rows')
    labels=list(dict.fromkeys(r['group'] for r in good))
    order=c.get('order',labels)
    if len(order)!=len(labels) or set(order)!=set(labels) or len(order)>6:
        raise ValueError('check levels, split crowded series into facets')
    info.update(used=len(good),excluded=len(rows)-len(good),levels=order,
                duplicates_flagged=sum('same_as' in r for r in ledger),
                issues=dict(Counter(t for r in ledger for t in r['issues'])))
    return ledger,good,order
