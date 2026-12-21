"""Final checks against actual case and explicit requirements, independent of renderer."""
import json,sys
from pathlib import Path
from series import read,need,sha
def verify(case,folder,expect):
    c=read(case);d=Path(folder).resolve();spec=read(expect)
    def reject(s):raise ValueError(s)
    def unique(pairs):
        need(len(dict(pairs))==len(pairs),'duplicate JSON key')
        return dict(pairs)
    obj=json.loads((d/'result.json').read_text('utf-8-sig'),parse_constant=reject,object_pairs_hook=unique)
    need(type(obj['case_id'])==type(c['case_id']) and obj['case_id']==c['case_id'],'case_id')
    contract=c['output_contract']
    if isinstance(contract,dict) and isinstance(contract.get('required'),list):
        for k in contract['required']:
            if isinstance(k,str):need(k in obj,'required '+k)
    if isinstance(contract,dict) and 'properties' in contract and '$ref' not in json.dumps(contract):
        try:import jsonschema
        except ImportError:print('Review schema by hand; jsonschema unavailable')
        else:jsonschema.validate(obj,contract)
    def field(parts):
        val=obj
        for k in parts:val=val[k]
        return val
    for path in spec['keys']:field(path)
    def local(name):
        f=(d/name).resolve()
        need(d in f.parents and f.is_file() and f.stat().st_size>0,'file '+name)
        return f
    for p in spec.get('references',[]):local(field(p))
    files=spec['files'];need(files and len(files)==len(set(files)),'output list')
    for name in files:
        file=local(name)
        if file.suffix.lower()=='.png':
            from PIL import Image
            with Image.open(file) as im:
                need(im.format=='PNG','format')
                if name in spec.get('sizes',{}):need(list(im.size)==spec['sizes'][name],'size')
                im.load()
        if file.suffix.lower()=='.json':read(file)
        if name in spec.get('unchanged',{}):need(sha(file.read_bytes())==spec['unchanged'][name],'frozen file')
    if spec.get('strict'):
        need({f.relative_to(d).as_posix() for f in d.rglob('*') if f.is_file()}==set(files)|{'result.json'},'inventory')
    print('Checked',len(files),'files. Manually verify remaining contract semantics.')
if __name__=='__main__':verify(*sys.argv[1:])
