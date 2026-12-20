"""python flow.py SOURCE PLAN OUT [--resume]"""
import csv,json,sys,statistics,math,platform
from collections import Counter
from pathlib import Path
from decimal import Decimal
from analyze import read,run,dump,digest
from draw import draw
from verify import check

def load(p):return json.loads(p.read_text('utf-8-sig'))

def align(src,plan,c):
    rows,meta=read(src,c)
    fields=list(dict.fromkeys([c[k] for k in ['id','group','value'] if k in c]))
    if not set(fields)<=set(meta['columns']):raise ValueError('missing columns')
    result=dict(source=src.name,columns=fields,n=len(rows),meta=meta,sha=digest(src))
    if 'mirror' not in c:return result
    spec=c['mirror']
    other=plan.parent/spec['file']
    alt,am=read(other,spec)
    mapping={k:spec.get('map',{}).get(k,k) for k in fields}
    if len(set(mapping.values()))!=len(fields) or not set(mapping.values())<=set(am['columns']):
        raise ValueError('ambiguous mirror columns')
    def key(row,lookup):
        vals=[]
        for k in fields:
            v=row[lookup[k]]
            x='' if v is None else str(v).strip()
            if k==c['value'] and x and x not in c.get('missing',[]):
                try:
                    d=Decimal(x)
                    if d.is_finite():x=d
                except ArithmeticError:pass
            vals.append(x)
        return tuple(vals)
    a=Counter(key(r,{k:k for k in fields}) for r in rows)
    b=Counter(key(r,mapping) for r in alt)
    result.update(mirror=am,mirror_hash=digest(other),mapping=mapping,
                  primary_only=sum((a-b).values()),mirror_only=sum((b-a).values()))
    return result

def render_report(out,c):
    a=out/'analysis';r=load(a/'analysis.json')
    with (a/'used.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
    logs=load(a/'ledger.json')
    if len(logs)!=r['rows'] or Counter(z['state'] for z in logs)!=r['actions']:raise ValueError('ledger')
    wanted={z['record']:(z['group'],z['id'],z['x']) for z in logs if z['state']=='use'}
    if len(rows)!=len(wanted) or any(wanted.pop(int(v['record']))!=(v['group'],v['id'],float(v['value'])) for v in rows):
        raise ValueError('analysis row mismatch')
    m=load(out/'chart/mapping.json')
    audit=check(a/'used.csv',out/'chart')
    if audit['issues'] or audit['checked']!=len(rows):raise ValueError('plot verification')
    lines=['# '+str(c['case_id']),'',c['basis'],'',f"来源 {r['source']}，输入 {r['rows']} 行，纳入 {len(rows)} 行。",str(r['actions']),'',
           '|组|n|均值|样本标准差|中位数|','|---|---:|---:|---:|---:|']
    fmt=lambda x:'—' if x is None else f'{x:.6g}'
    for k,d in r['groups'].items():
        v=[float(row['value']) for row in rows if row['group']==k]
        if len(v)!=d['n']:raise ValueError('group denominator')
        if v:
            group=next(g for g in m['groups'] if g['group']==k)
            if sorted(v)!=sorted(group['y']) or not math.isclose(statistics.median(v),group['median'],abs_tol=1e-10):
                raise ValueError('figure statistic')
            if not math.isclose(statistics.mean(v),d['mean'],abs_tol=1e-10):raise ValueError('mean')
        lines.append('|'+k.replace('|','\\|')+'|'+'|'.join(fmt(d.get(q)) for q in ['n','mean','sd','median'])+'|')
    lines+=['',f"指标 {c['value']}（{c['unit']}）。点为纳入观测，菱形为中位数，线段为四分位距。配对设计时此图不表示个体轨迹。",'','![分布](chart/figure.png)','']
    if 'omnibus' in r:lines.append('总体比较 '+json.dumps(r['omnibus']))
    for z in r['contrasts']:
        delta=r['groups'][z['first']]['mean']-r['groups'][z['second']]['mean']
        if not math.isclose(z['mean_difference'],delta,abs_tol=1e-9):raise ValueError('contrast')
        text=f"- {z['first']} 减 {z['second']}，{z['method']}。"
        if 'issue' in z:lines.append(text+z['issue']);continue
        rank='cliff_delta' in z
        est=z['cliff_delta'] if rank else z['mean_difference']
        ci=z['delta_ci_percentile_2000'] if rank else z['difference_ci']
        decision='达到' if z['p_holm']<r['alpha'] else '未达到'
        lines.append(text+('Cliff δ ' if rank else '均值差 ')+fmt(est)+
            f"，未校正 {100*(1-r['alpha']):g}% 区间 [{fmt(ci[0])}, {fmt(ci[1])}]，原始 p={fmt(z['p'])}，Holm p={fmt(z['p_holm'])}，{decision}预设 α={r['alpha']}。")
    lines+=['','诊断与待核事项',str(r['warnings']),str(audit['notes']),
            '结论以观测独立性或配对键正确为前提。未达到阈值不能证明等效。实际意义须结合领域阈值判断，组间差异不能单独证明因果。']
    return '\n'.join(lines)+'\n'

def execute(src,plan,out,resume=False):
    src,plan,out=map(Path,(src,plan,out));c=load(plan)
    proof=align(src,plan,c)
    proof.update(plan_hash=digest(plan),code={p.name:digest(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
                 python=platform.python_version())
    if not resume:
        out.mkdir(parents=True,exist_ok=False)
        dump(out/'inputs.json',proof);dump(out/'config.json',c)
    elif load(out/'inputs.json')!=json.loads(json.dumps(proof)):raise ValueError('source, code or plan changed')
    state=out/'checkpoint.json'
    if proof.get('primary_only') or proof.get('mirror_only'):
        dump(state,{'stage':'alignment blocked'});raise ValueError('mirror mismatch')
    if not state.exists():
        a=out/'analysis'
        r=run(src,plan,a)
        if r['sha256']!=proof['sha']:raise ValueError('source changed')
        dump(state,dict(stage='analyzed',hashes={p.name:digest(p) for p in a.iterdir()}))
    status=load(state)
    for name,h in status['hashes'].items():
        if digest(out/'analysis'/name)!=h:raise ValueError('edited analysis')
    r=load(out/'analysis/analysis.json')
    if not r['actions'].get('use'):raise ValueError('no usable observations; inspect ledger')
    if status['stage']=='analyzed':
        cfg=dict(kind='distribution',group='group',y='value',id='record',xlabel=c['group'],
                 ylabel=c['value']+' ('+c['unit']+')',title=c.get('title','Distribution by group'),
                 purpose='Show raw observations, spread and medians',basis=c['basis'],
                 order=[k for k in c['levels'] if r['groups'][k]['n']],font=c.get('font','DejaVu Sans'))
        dump(out/'chart_plan.json',cfg)
        draw(out/'analysis/used.csv',out/'chart_plan.json',out/'chart')
        status.update(stage='charted');dump(state,status)
    report=render_report(out,c)
    if status['stage']=='verified':
        if report!=(out/'report.md').read_text('utf8'):raise ValueError('report changed')
        for name,h in status['files'].items():
            if digest(out/name)!=h:raise ValueError('artifact changed')
    else:
        (out/'report.md').write_text(report,'utf8')
        status.update(stage='verified',files={p.relative_to(out).as_posix():digest(p) for p in out.rglob('*') if p.is_file() and p!=state})
        dump(state,status)
    return status['stage'],r['status'],r['actions']
if __name__=='__main__':print(execute(*sys.argv[1:4],resume='--resume' in sys.argv[4:]))
