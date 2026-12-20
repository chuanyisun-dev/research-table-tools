from collections import defaultdict,Counter
from decimal import Decimal
from fields import read_table
import json

def evidence(out,head,entries,c):
    from clean import table,dump
    keys=c.get('key',[])
    groups=defaultdict(list)
    summary=defaultdict(Counter)
    blanked=0
    for m in entries:
        row=m['values']
        if keys and all(row[k] for k in keys):groups[tuple(row[k] for k in keys)].append(m)
        for k,r in c['fields'].items():
            if 'by' not in r:continue
            metric=row[r['by']]
            a=summary[k,metric]
            a['input']+=1
            a[m['states'][k]]+=1
            if m['action']=='keep':
                a['kept']+=1
                a['usable']+=int(row[k]!='')
            d=m['details'].get(k,{})
            if 'scale' in d and m['states'][k]=='ok' and (Decimal(d['scale'])!=1 or Decimal(d['offset'])!=0):
                a['converted']+=1
        if m['action']=='keep':
            blanked+=sum(v!='ok' and not v.startswith('missing:') for v in m['states'].values())
    repeats=[dict(key=key,members=[dict(record=m['record'],action=m['action']) for m in items]) for key,items in groups.items() if len(items)>1]
    dump(out/'all_keys.json',repeats)
    stats=[dict(field=k,metric=t,counts=dict(v)) for (k,t),v in summary.items()]
    dump(out/'metrics.json',stats)
    issues=[dict(record=m['record'],rule=r) for m in entries for r in m.get('violations',[])]
    dump(out/'order_issues.json',issues)
    return dict(blanked_cells=blanked,all_repeat_groups=len(repeats),order_failures=len(issues))
