from pathlib import Path
from tempfile import TemporaryDirectory
import json,unittest
from workorder import execute,compile_rules,audit
from fields import field,read_table
from clean import process
sample=Path(__file__).resolve().parent.parent/'sample'

class Cases(unittest.TestCase):
    def test_required(self):
        c={'fields':{'x':{'reason':'dictionary','type':'number','by':'metric','metrics':{'A':{'required':True}}}}}
        self.assertEqual(process(['metric','x'],[dict(metric='A',x='')],c)[0][0]['action'],'invalid')
    def test_unicode(self):
        for raw in ('10²','3⁻¹','₁'):
            self.assertEqual(field(raw,{'type':'number'},{} )[1],'ambiguous_script')
        self.assertEqual(field('−１.２E２',{'type':'number'},{} )[0],'-120')
    def test_bad_mapping(self):
        with TemporaryDirectory() as t:
            f=Path(t)/'bad.csv'
            s=(sample/'qc.csv').read_text('utf8')
            f.write_text(s+s.splitlines()[1]+'\n','utf8')
            with self.assertRaisesRegex(ValueError,'ambiguous dictionary'):
                compile_rules(json.loads((sample/'rules.json').read_text('utf8')),f)
    def test_complete(self):
        with TemporaryDirectory() as t:
            d=Path(t)/'trial'
            r=execute(sample/'data.csv',sample/'rules.json',sample/'qc.csv',d)
            self.assertEqual(r['actions'],dict(keep=5,duplicate=1,invalid=2,conflict=2))
            self.assertEqual(r['evidence'],dict(blanked_cells=2,all_repeat_groups=2,order_failures=1))
            self.assertEqual(r['units_checked'],2)
            f=d/'run'/'clean.csv'
            rows=read_table(f,{})[1]
            self.assertEqual([(x['id'],x['value'],x['hi']) for x in rows],[('001','2.000','3'),('002','','4'),('003','','5'),('004','0','0'),('005','','2')])
            logs=[json.loads(s) for s in (d/'run'/'ledger.jsonl').read_text('utf8').splitlines()]
            self.assertEqual([x['states']['value'] for x in logs],['ok','ok','missing:not_detected','range','ok','ambiguous_script','ok','ok','range','unknown_unit'])
            self.assertEqual(logs[7]['values']['value'],'25.00')
            f.write_text(f.read_text('utf8').replace('2.000','3.000'),'utf8')
            with self.assertRaisesRegex(ValueError,'conversion mismatch'):
                audit(d/'run',json.loads((d/'run'/'rules.json').read_text('utf8')))
if __name__=='__main__':unittest.main()
