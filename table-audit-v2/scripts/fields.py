"""Field-level transformations. No external services, no inferred replacements."""
import csv, io, re, unicodedata, json
from datetime import datetime,timezone
from decimal import Decimal as D, localcontext
from pathlib import Path

def read_table(path,c):
    path=Path(path)
    if path.suffix.lower()=='.xlsx':
        import openpyxl
        wb=openpyxl.load_workbook(path,read_only=True,data_only=False)
        try:
            ws=wb[c['sheet']] if 'sheet' in c else wb.active
            rows=[]
            for row in ws.iter_rows():
                if any(cell.data_type in ('f','e') for cell in row):
                    raise ValueError('formula or Excel error detected: inspect formulas and verified cached values separately')
                rows.append(['' if cell.value is None else str(cell.value) for cell in row])
        finally:wb.close()
    else:
        txt=path.read_bytes().decode(c.get('encoding','utf-8-sig'))
        if '\ufffd' in txt or '\x00' in txt:raise ValueError('invalid encoding or null byte')
        sep=c.get('delimiter','\t' if path.suffix.lower()=='.tsv' else ',')
        rows=list(csv.reader(io.StringIO(txt,newline=''),delimiter=sep,strict=True))
    if not rows:raise ValueError('no header')
    head=[x.strip() for x in rows[0]]
    if len(set(head))!=len(head) or not all(head) or not head:raise ValueError('ambiguous header')
    data=[]
    for i,row in enumerate(rows[1:],2):
        if len(row)!=len(head):raise ValueError('wrong field count at record '+str(i))
        data.append(dict(zip(head,row)))
    return head,data

def normalized(x):
    return unicodedata.normalize('NFKC',x).strip().replace('−','-').replace('\u200b','').replace('\ufeff','')

def parse_number(x,rule):
    if rule.get('decimal_comma'):
        if '.' in x or x.count(',')>1:raise ValueError('ambiguous_decimal')
        x=x.replace(',','.')
    elif rule.get('thousands') and ',' in x:
        if not re.fullmatch(r'[+-]?\d{1,3}(,\d{3})+(\.\d+)?',x):raise ValueError('bad_grouping')
        x=x.replace(',','')
    if not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?',x):raise ValueError('invalid_number')
    n=D(x)
    if not n.is_finite() or abs(n.as_tuple().exponent)>1000:raise ValueError('invalid_exponent')
    return n

def field(raw,r,row):
    typ=r.get('type','text')
    if typ=='number' and any(ch in '⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉' for ch in raw):
        return '','ambiguous_script',{'token':raw}
    x=normalized(raw) if r.get('normalize',typ in ('number','date')) else raw
    if r.get('trim'):x=x.strip()
    if x=='':return '','missing:blank',{}
    if x in r.get('missing',{}):return '','missing:'+str(r['missing'][x]),{}
    x=r.get('aliases',{}).get(x,x)
    if not isinstance(x,str) or not x:raise ValueError('invalid_alias')
    if r.get('case')=='upper':x=x.upper()
    if r.get('case')=='lower':x=x.lower()
    if 'allowed' in r and x not in r['allowed']:return '','unmapped',{}
    if typ=='text':return x,'ok',{}
    if typ=='date':
        try:
            d=datetime.strptime(x,r['format'])
            if r.get('utc'):
                if d.tzinfo is None:return '','timezone_missing',{}
                d=d.astimezone(timezone.utc)
            return d.isoformat() if r.get('time') or d.tzinfo or any(k in r['format'] for k in ('%H','%I','%M','%S')) else d.date().isoformat(),'ok',{}
        except ValueError:return '','invalid_date',{}
    if typ!='number':raise ValueError('unsupported type '+typ)
    if re.match(r'^[<>≤≥]',x):return '','censored',{'limit':x}
    unit_col=r.get('unit_column')
    source=row[unit_col].strip() if unit_col else r.get('source_unit','')
    aliases=r.get('unit_aliases',{})
    source=aliases.get(source,source)
    if r.get('inline'):
        match=re.fullmatch(r'([+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[Ee][+-]?\d+)?)\s*(.*)',x)
        if not match:return '','invalid_number',{}
        x,suffix=match.groups()
        suffix=aliases.get(suffix,suffix)
        if suffix and source and source!=suffix:return '','unit_conflict',{'inline':suffix,'column':source}
        source=suffix or source
    detail={}
    try:n=parse_number(x,r)
    except ValueError as e:return '',str(e),{}
    if 'units' in r:
        if source not in r['units']:return '','unknown_unit',{'unit':source}
        pair=r['units'][source];scale,offset=map(lambda z:D(str(z)),pair)
        if not scale.is_finite() or not offset.is_finite() or scale==0:raise ValueError('invalid scale')
        with localcontext() as ctx:
            ctx.prec=max(64,len(x)+len(str(scale))+len(str(offset))+2200)
            n=n*scale+offset
        detail=dict(unit=source,target=r['target'],scale=str(scale),offset=str(offset))
    elif source:return '','unverified_unit',{'unit':source}
    for bound,failed in [('min',lambda a,b:a<b),('max',lambda a,b:a>b),
                         ('gt',lambda a,b:a<=b),('lt',lambda a,b:a>=b)]:
        if bound in r and failed(n,D(str(r[bound]))):
            detail.update(bound=bound,limit=str(r[bound]),candidate=str(n))
            return '','range',detail
    if r.get('integer') and n!=n.to_integral_value():return '','not_integer',detail
    return format(n,'f'),'ok',detail
