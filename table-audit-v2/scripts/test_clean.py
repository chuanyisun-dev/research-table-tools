from pathlib import Path
import tempfile,unittest,json
from clean import run,verify,read_table
from fields import field
HERE=Path(__file__).resolve().parent
EXAMPLE="""sample,metric,value,unit
 00a ,Mass,1.2e-3,g
00A,mass,1.20,mg
00A,rate,0.05,fraction
00B,mass,0,mg
00C,mass,ND,mg
00D,mass,,mg
00E,mass,5000,mg
00F,rate,15,%
00F,rate,16,%
00G,mass,5,oz
00H,mass,<2,mg
,rate,5,%
00J,mass,１２.３,mg
00K,mass,NA,mg
"""
class Test(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.p=self.root/'demo.csv';self.p.write_bytes(EXAMPLE.encode())
        self.c=json.loads((HERE.parent/'example.json').read_text('utf8'));self.out=self.root/'a'
    def clean(self):
        r=run(self.p,self.c,self.out)
        self.assertEqual(verify(self.out),r)
        return r,read_table(self.out/'clean.csv',{})[1]
    def test_truth(self):
        before=self.p.read_bytes();r,rows=self.clean()
        self.assertEqual(r['actions'],{'keep':7,'invalid':3,'duplicate':1,'conflict':2,'missing_key':1})
        self.assertEqual([(x['sample'],x['value'],x['unit']) for x in rows],
            [('00A','1.2000','mg'),('00A','5.00','%'),('00B','0','mg'),('00C','','mg'),
             ('00D','','mg'),('00J','12.3','mg'),('00K','','mg')])
        self.assertEqual(self.p.read_bytes(),before)
        self.assertEqual(r['profiles']['value']['output_missing_rate'],3/7)
        self.assertEqual(r['profiles']['value']['input_missing'],3)
        self.assertEqual(r['duplicate_groups'],2)
    def test_replay(self):
        a,_=self.clean();b=run(self.p,self.c,self.root/'b')
        self.assertEqual(a,b)
        with self.assertRaises(FileExistsError):run(self.p,self.c,self.out)
    def test_change(self):
        self.clean();(self.out/'clean.csv').write_bytes(b'corrupt')
        with self.assertRaises(ValueError):verify(self.out)
    def test_precision(self):
        val='0.123456789123456789123456789123456789'
        self.p.write_text('sample,metric,value,unit\n001,mass,'+val+',mg\n')
        self.assertEqual(self.clean()[1][0]['value'],val)
    def test_states(self):
        self.p.write_text('sample,metric,value,unit\na,mass,ND,mg\nA,mass,NA,mg\n')
        r,rows=self.clean()
        self.assertEqual(r['actions'],{'conflict':2});self.assertFalse(rows)
        self.assertIsNone(r['profiles']['value']['output_missing_rate'])
    def test_empty(self):
        self.p.write_text('sample,metric,value,unit\n')
        self.assertEqual(self.clean()[0]['status'],'empty')
    def test_unknown(self):
        self.p.write_text('sample,metric,value,unit\na,temp,3,K\n')
        self.assertEqual(self.clean()[0]['profiles']['value']['source_states'],{'unknown_metric':1})
    def test_shape(self):
        for s in ['','A,A\nv,w','a,b\nw','x,y\n1,2,3','x,y\n1,"unfinished']:
            self.p.write_text(s)
            with self.assertRaises((ValueError,__import__('csv').Error)):read_table(self.p,{})
    def test_time(self):
        r={'type':'date','format':'%Y-%m-%d %H:%M %z','utc':True}
        self.assertEqual(field('2026-01-02 01:00 +0800',r,{})[0],'2026-01-01T17:00:00+00:00')
        self.assertEqual(field('2026-02-30 00:00 +0000',r,{})[1],'invalid_date')
    def test_regional(self):
        self.assertEqual(field('1,23',{'type':'number','decimal_comma':True},{})[0],'1.23')
        self.assertEqual(field('1,23',{'type':'number','thousands':True},{})[1],'bad_grouping')
        self.assertEqual(field('−2.0',{'type':'number'},{})[0],'-2.0')
    def test_encoding(self):
        self.p.write_bytes('代号\t数值\n甲\t001\n'.encode('gb18030'))
        self.assertEqual(read_table(self.p,dict(encoding='gb18030',delimiter='\t'))[1][0]['数值'],'001')
    def test_report(self):
        from review import review
        self.p.write_text('sample,metric,value,unit\na,mass,ND,mg\nb,mass,,mg\n')
        self.clean()
        self.assertEqual(review(self.p,self.out,self.root/'verified'),(2,2))
        self.assertIn('原始列全缺失',(self.root/'verified'/'review.md').read_text('utf8'))
        self.p.write_text('changed')
        with self.assertRaises(ValueError):review(self.p,self.out,self.root/'again')
    def test_xlsx(self):
        try:import openpyxl
        except ImportError:self.skipTest('openpyxl optional')
        w=openpyxl.Workbook();s=w.create_sheet('test');s.append(['id','x']);s.append(['005',0])
        p=self.root/'x.xlsx';w.save(p)
        self.assertEqual(read_table(p,{'sheet':'test'})[1][0],{'id':'005','x':'0'})
        s.append(['006','=A2']);w.save(p)
        with self.assertRaises(ValueError):read_table(p,{'sheet':'test'})
    def test_size(self):
        self.p.write_text('sample,metric,value,unit\n'+''.join(f'{i:06d},rate,0.25,fraction\n' for i in range(5000)))
        r,rows=self.clean();self.assertEqual(len(rows),5000)
        self.assertEqual(rows[-1]['value'],'25.00')
    def test_inline(self):
        r=dict(type='number',inline=True,target='K',units={'°C':['1','273.15']})
        self.assertEqual(field('0 °C',r,{})[0],'273.15')
        self.assertEqual(field('0 °C',dict(r,unit_column='u'),{'u':'K'})[1],'unit_conflict')
if __name__=='__main__':
    import sys
    if '--demo' in sys.argv:print(EXAMPLE,end='')
    else:unittest.main()
