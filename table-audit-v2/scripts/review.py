"""Reconcile outputs with original table. Writes a separate, new review folder."""
import sys,json
from collections import Counter
from pathlib import Path
from clean import read_table,verify,sha,table

def review(source,folder,target):
    source,folder,target=map(Path,(source,folder,target))
    r=verify(folder)
    if sha(source)!=r['input_sha256']:raise ValueError('wrong input version')
    config=json.loads((folder/'rules.json').read_text('utf8'))
    head,original=read_table(source,config)
    h,clean=read_table(folder/'clean.csv',{})
    logs=[json.loads(s) for s in (folder/'ledger.jsonl').read_text('utf8').splitlines()]
    _,events=read_table(folder/'events.csv',{})
    groups=json.loads((folder/'duplicates.json').read_text('utf8'))
    if len(events)!=r['event_count'] or len(groups)!=r['duplicate_groups']:raise ValueError('event/group totals disagree')
    if h!=head or len(original)!=r['input_rows'] or original!=[m['raw'] for m in logs]:
        raise ValueError('incomplete input mapping')
    if [m['record'] for m in logs]!=list(range(2,len(original)+2)):raise ValueError('record order')
    ids=[m['clean_record'] for m in logs if m['action']=='keep']
    if ids!=list(range(2,len(clean)+2)):raise ValueError('output order')
    fields=[];notes=[]
    for k in head:
        counts=Counter(m['states'][k] for m in logs)
        missing=sum(v for state,v in counts.items() if state.startswith('missing:'))
        outmissing=sum(x[k]=='' for x in clean)
        changed=sum(e['field']==k and e['before']!=e['after'] for e in events)
        invalid=len(logs)-counts['ok']-missing
        checks=dict(input_missing=missing,input_missing_rate=missing/len(logs) if logs else None,
            invalid=invalid,changed=changed,output_missing=outmissing,
            output_missing_rate=outmissing/len(clean) if clean else None,
            output_distinct=len({x[k] for x in clean if x[k]}),source_states=dict(counts))
        if checks!=r['profiles'][k]:raise ValueError('profile mismatch '+k)
        if missing==len(logs) and logs:notes.append(k+' 原始列全缺失')
        if outmissing==len(clean) and clean:notes.append(k+' 输出列全缺失')
        fields.append(dict(field=k,**checks))
    lines=['# 数据清洗核对报告','',f"输入 {source.name}，共 {len(original)} 条。保留 {len(clean)} 条，分流 {len(original)-len(clean)} 条。发现 {len(groups)} 个重复键组。",'',
        ' | '.join(k+' = '+str(v) for k,v in r['actions'].items()),'',
        '|字段|原缺失|无效|变化格数|保留表缺失|保留表缺失率|',
        '|---|---:|---:|---:|---:|---:|']
    for f in fields:
        rate=f['output_missing_rate']
        lines.append('|'+ '|'.join(str(x).replace('|','\\|') for x in [f['field'],f['input_missing'],f['invalid'],f['changed'],f['output_missing'],'—' if rate is None else f'{rate:.2%}'])+'|')
    lines+=['','原缺失按规则定义，分母为输入记录数。保留表按输出空值计算，分母为保留记录数。变化格数包含分流前的工作值。','',
        '核查 records 时按 ledger.jsonl 的 record 对应源逻辑记录，表头算第 1 行。排除记录保存在 excluded.csv。未对任何缺失或无效值作插补。']+notes
    target.mkdir(parents=True,exist_ok=False)
    table(target/'profile.csv',list(fields[0]),fields)
    (target/'review.md').write_text('\n'.join(lines)+'\n','utf8')
    return len(original),len(clean)
if __name__=='__main__':print('verified input/output',review(*sys.argv[1:]))
