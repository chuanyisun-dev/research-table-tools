"""CSV / TSV / XLSX -> clean.csv, ledger, exceptions, profile and replay rules."""
from collections import defaultdict,Counter
from pathlib import Path
import csv,hashlib,json,sys,argparse
from decimal import Decimal
from fields import read_table,field

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),'utf8')
def table(p,cols,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols,lineterminator='\n')
        w.writeheader();w.writerows(rows)
def make_rule(c,k,row):
    r=c['fields'].get(k,{})
    if 'by' not in r:return r
    metric=row[r['by']]
    if metric not in r['metrics']:return None
    return dict(r,**r['metrics'][metric])

def process(head,data,c):
    keys=c.get('key',[]);fields=c['fields']
    ignore=c.get('ignore_for_duplicates',[])
    unknown=(set(keys)|set(fields)|set(ignore))-set(head)
    if unknown or set(ignore)&set(keys):raise ValueError('invalid columns '+str(unknown))
    if ignore and not c.get('ignore_reason'):raise ValueError('document ignored fields')
    if any(not r.get('reason') for r in fields.values()):raise ValueError('each rule requires a reason')
    nullable=set(c.get('blank_invalid',[]))
    if nullable-set(fields) or nullable.intersection(keys):raise ValueError('bad blank_invalid')
    if nullable and not c.get('blank_reason'):raise ValueError('document cell policy')
    for rule in c.get('ordered',[]):
        if len(rule['columns'])<2 or not rule.get('reason') or set(rule['columns'])-set(head):raise ValueError('ordered rule')
    entries=[];groups=defaultdict(list)
    for i,raw in enumerate(data,2):
        row=raw.copy();states={};details={};units={}
        order=[k for k in head if 'by' not in fields.get(k,{})]+[k for k in head if 'by' in fields.get(k,{})]
        for k in order:
            r=make_rule(c,k,row)
            if r is None:v,s,d='','unknown_metric',{}
            else:v,s,d=field(raw[k],r,raw)
            row[k]=v;states[k]=s
            if d:details[k]=d
            if s=='ok' and 'target' in d and r.get('unit_column'):
                col=r['unit_column']
                if col in units and units[col]!=d['target']:raise ValueError('unit column shared between incompatible metrics')
                units[col]=d['target']
        row.update(units)
        errors=[k for k in head if states[k]!='ok' and not states[k].startswith('missing:')]
        required=[k for k in head if (make_rule(c,k,row) or fields.get(k,{})).get('required') and row[k]=='']
        errors=[k for k in errors if k not in nullable or states[k] in ('unknown_metric','unit_conflict','unknown_unit','unverified_unit')]
        violations=[]
        for rule in c.get('ordered',[]):
            cols=rule['columns']
            if not all(states[k]=='ok' for k in cols):continue
            if any(make_rule(c,k,row).get('type')!='number' for k in cols):raise ValueError('numeric order required')
            if len({make_rule(c,k,row).get('target') for k in cols})!=1:raise ValueError('incompatible targets')
            values=[Decimal(row[k]) for k in cols]
            if values!=sorted(values):
                violations.append(rule);errors.extend(cols)
        reason='invalid' if errors or required else 'keep'
        if keys and any(not row[k] for k in keys):reason='missing_key'
        item=dict(record=i,raw=raw,values=row,states=states,details=details,action=reason)
        if violations:item['violations']=violations
        entries.append(item)
        if reason=='keep' and any(states[k]!='ok' and not states[k].startswith('missing:') for k in nullable):
            item['cell_review']=True
        if keys and reason=='keep':groups[tuple(row[k] for k in keys)].append(item)
    duplicates=[]
    for key,members in groups.items():
        if len(members)<2:continue
        def signature(item):
            parts=[]
            for k in head:
                if k in ignore:continue
                r=make_rule(c,k,item['values']);v=item['values'][k]
                if v and r.get('type')=='number':v=Decimal(v)
                parts.append((v,item['states'][k]))
            return tuple(parts)
        same=not any(m.get('cell_review') for m in members) and len({signature(m) for m in members})==1
        action='conflict' if not same else ('duplicate' if c.get('deduplicate',False) else 'review_repeat')
        for m in members[1:] if action=='duplicate' else members:
            m['action']=action
            if action=='duplicate':m['retained_record']=members[0]['record']
        duplicates.append(dict(key=key,records=[m['record'] for m in members],action=action))
    return entries,duplicates

def run(path,c,out):
    path=Path(path);out=Path(out)
    before=sha(path)
    head,data=read_table(path,c)
    entries,dups=process(head,data,c)
    out.mkdir(parents=True,exist_ok=False)
    dump(out/'rules.json',c)
    kept=[];rejected=[];events=[];counts=Counter()
    for m in entries:
        counts[m['action']]+=1
        if m['action']=='keep':
            kept.append(m['values']);m['clean_record']=len(kept)+1
        else:rejected.append(m['raw'])
        for k in head:
            old,new=m['raw'][k],m['values'][k];state=m['states'][k]
            if old==new and state=='ok' and k not in m['details']:continue
            r=make_rule(c,k,m['values'])
            events.append(dict(record=m['record'],field=k,before=old,after=new,state=state,
                action=m['action'],reason=(r or c['fields'].get(k,{})).get('reason','source blank or paired unit'),
                detail=json.dumps(m['details'].get(k,{}),ensure_ascii=False)))
    table(out/'clean.csv',head,kept);table(out/'excluded.csv',head,rejected)
    table(out/'events.csv',['record','field','before','after','state','action','reason','detail'],events)
    with (out/'ledger.jsonl').open('w',encoding='utf8') as f:
        for m in entries:f.write(json.dumps(m,ensure_ascii=False)+'\n')
    dump(out/'duplicates.json',dups)
    h,actual=read_table(out/'clean.csv',{})
    if head!=h or actual!=kept or len(actual)+len(rejected)!=len(data):raise ValueError('round-trip failed')
    if sha(path)!=before:raise ValueError('input changed')
    profiles={}
    for k in head:
        states=Counter(m['states'][k] for m in entries)
        missing=sum(v for s,v in states.items() if s.startswith('missing:'))
        empty=sum(r[k]=='' for r in actual)
        profiles[k]=dict(source_states=dict(states),input_missing=missing,
            input_missing_rate=missing/len(data) if data else None,
            invalid=len(data)-missing-states['ok'],changed=sum(m['raw'][k]!=m['values'][k] for m in entries),
            output_missing=empty,output_missing_rate=empty/len(actual) if actual else None,
            output_distinct=len({r[k] for r in actual if r[k]!=''}))
    from reconcile import evidence
    summary=evidence(out,head,entries,c)
    report=dict(evidence=summary,case_id=c['case_id'],source=path.name,input_sha256=before,python=sys.version.split()[0],
        input_rows=len(data),output_rows=len(kept),excluded_rows=len(rejected),actions=dict(counts),
        duplicate_groups=len(dups),event_count=len(events),profiles=profiles,
        status='empty' if not data else 'review' if summary['blanked_cells'] or any(k not in ['keep','duplicate'] for k in counts) else 'processed',
        artifacts={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()})
    dump(out/'quality.json',report)
    return report

def verify(out):
    out=Path(out);report=json.loads((out/'quality.json').read_text('utf8'))
    for name,digest in report['artifacts'].items():
        if Path(name).name!=name or sha(out/name)!=digest:raise ValueError('changed artifact '+name)
    h,rows=read_table(out/'clean.csv',{})
    _,excluded=read_table(out/'excluded.csv',{})
    ledger=[json.loads(s) for s in (out/'ledger.jsonl').read_text('utf8').splitlines()]
    if len(ledger)!=len(rows)+len(excluded) or len(rows)!=report['output_rows']:raise ValueError('row mismatch')
    if [m['values'] for m in ledger if m['action']=='keep']!=rows:raise ValueError('value mismatch')
    if [m['raw'] for m in ledger if m['action']!='keep']!=excluded:raise ValueError('excluded mismatch')
    if dict(Counter(m['action'] for m in ledger))!=report['actions']:raise ValueError('action mismatch')
    for k in h:
        if report['profiles'][k]['output_missing']!=sum(not r[k] for r in rows):raise ValueError('missing count '+k)
    return report
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('items',nargs='+')
    a=ap.parse_args().items
    if len(a)==2 and a[0]=='verify':r=verify(a[1])
    elif len(a)==3:
        r=run(a[0],json.loads(Path(a[1]).read_text('utf-8-sig')),a[2]);verify(a[2])
    else:ap.error('INPUT RULES.json NEW_DIR or verify DIR')
    print({k:r[k] for k in ('status','input_rows','output_rows','actions','duplicate_groups')})
