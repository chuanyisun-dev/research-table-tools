"""python workorder.py INPUT RULES.json DICTIONARY.csv|- NEW_DIR"""
from pathlib import Path
from decimal import Decimal
from fractions import Fraction
import sys,json,tempfile
from clean import run,sha,dump,read_table,make_rule
from review import review
from fields import parse_number,normalized

def compile_rules(config,path):
    if str(path)=='-':return config
    head,rows=read_table(path,{})
    need={'field','metric','unit','target','scale','offset','min','max','reason'}
    if set(head)!=need or not rows:raise ValueError('check dictionary header or empty dictionary')
    groups={}
    for i,d in enumerate(rows,2):
        field,metric,unit=d['field'],d['metric'],d['unit']
        base=config['fields'][field]
        if not metric or not d['reason'] or 'by' not in base or base.get('type')!='number':
            raise ValueError('dictionary mapping at '+str(i))
        if any(k in base for k in ('units','target','min','max')):raise ValueError('conflicting base rule')
        pair=[d['scale'],d['offset']]
        if not all(Decimal(x).is_finite() for x in pair) or not Decimal(pair[0]):raise ValueError('bad scale')
        limits={k:d[k] for k in ('min','max') if d[k]!=''}
        if not all(Decimal(x).is_finite() for x in limits.values()) or Decimal(d['min'] or '-Infinity')>Decimal(d['max'] or 'Infinity'):
            raise ValueError('bad limits')
        spec=dict(target=d['target'],**limits)
        key=(field,metric)
        if key not in groups:
            metrics=base.setdefault('metrics',{})
            if metric in metrics:raise ValueError('overlapping dictionary')
            metrics[metric]=dict(spec,units={},sources={})
            groups[key]=spec
        rule=base['metrics'][metric]
        if spec!=groups[key] or unit in rule['units']:raise ValueError('ambiguous dictionary row '+str(i))
        rule['units'][unit]=pair
        rule['sources'][unit]=dict(record=i,reason=d['reason'])
    config['dictionary_sha256']=sha(path)
    return config

def audit(folder,c):
    _,clean=read_table(folder/'clean.csv',{})
    logs=[json.loads(x) for x in (folder/'ledger.jsonl').read_text('utf8').splitlines()]
    n=0
    for m in logs:
        if m['action']!='keep':continue
        row=clean[m['clean_record']-2]
        for k,r in c['fields'].items():
            if m['states'][k]!='ok':
                if row[k]!='':raise ValueError('unresolved cell has a value')
                continue
            rule=make_rule(c,k,row)
            if rule.get('type')!='number':continue
            x=Decimal(row[k])
            if not x.is_finite():raise ValueError('nonfinite')
            for bound,op in [('min',x.__lt__),('max',x.__gt__),('gt',x.__le__),('lt',x.__ge__)]:
                if bound in rule and op(Decimal(str(rule[bound]))):raise ValueError('bound failed')
            if 'units' in rule and not rule.get('inline'):
                u=m['raw'][rule['unit_column']].strip() if 'unit_column' in rule else rule.get('source_unit','')
                u=rule.get('unit_aliases',{}).get(u,u)
                a,b=[Fraction(str(v)) for v in rule['units'][u]]
                raw=m['raw'][k]
                if rule.get('normalize',True):raw=normalized(raw)
                if rule.get('trim'):raw=raw.strip()
                original=parse_number(rule.get('aliases',{}).get(raw,raw),rule)
                if Fraction(original)*a+b!=Fraction(x):raise ValueError('conversion mismatch')
                if 'unit_column' in rule and row[rule['unit_column']]!=rule['target']:raise ValueError('target mismatch')
                n+=1
    return n

def execute(source,config,dictionary,dest):
    c=compile_rules(json.loads(Path(config).read_text('utf-8-sig')),dictionary)
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    folder=dest/'run'
    r=run(source,c,folder)
    review(source,folder,dest/'review')
    n=audit(folder,c)
    with tempfile.TemporaryDirectory() as temp:
        again=run(source,c,Path(temp)/'repeat')
        if again!=r:raise ValueError('nonreproducible')
    result=dict(case_id=c['case_id'],status=r['status'],actions=r['actions'],evidence=r['evidence'],
                units_checked=n,replay=True,quality_sha256=sha(folder/'quality.json'),
                code={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    dump(dest/'checks.json',result)
    return result
if __name__=='__main__':print(execute(*sys.argv[1:]))
