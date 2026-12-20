import unittest,json,sqlite3,tempfile,csv
from xml.etree import ElementTree as ET
from contextlib import closing
from pathlib import Path
from draw import draw
from verify import check
from source import read,prepare

root=Path(__file__).resolve().parent
class Plot(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.d=Path(t.name);self.out=self.d/'result'
        self.src=root/'demo.csv';self.c=json.loads((root/'plan.json').read_text('utf8'))
    def render(self):
        plan=self.d/'spec.json';plan.write_text(json.dumps(self.c),'utf8')
        return draw(self.src,plan,self.out)
    def test_move(self):
        r=self.render()
        self.assertEqual(r['checked'],18)
        self.assertLess(r['max_error_pt'],.001)
        path=self.out/'figure.svg';doc=ET.parse(path)
        point=doc.find(".//*[@id='observations_0']").find('.//{*}use')
        point.set('x',str(float(point.get('x'))+5));doc.write(path)
        self.assertIn('coordinate mismatch',check(self.src,self.out)['issues'])
    def test_input(self):
        self.render()
        p=self.d/'changed.csv'
        p.write_text(self.src.read_text('utf8').replace('42','41'),'utf8')
        with self.assertRaisesRegex(ValueError,'changed input'):check(p,self.out)
    def test_distribution(self):
        self.c.update(kind='distribution',xlabel='Route',mm=[90,90],title='Batch yield')
        self.render()
        m=json.loads((self.out/'mapping.json').read_text('utf8'))
        self.assertEqual(m['groups'][0]['median'],61)
        self.assertEqual(m['excluded'],1)
    def test_date(self):
        self.src=self.d/'time.csv'
        self.src.write_text('date,rate\n2026-02-04,3\n2026-02-01,0\n2026-02-02,\n2026-02-03,2\n','utf8')
        self.c.update(kind='time',x='date',y='rate',xlabel='Date',ylabel='Rate (%)',title='Daily observations')
        for k in ['group','id']:self.c.pop(k)
        self.assertEqual(self.render()['checked'],3)
        m=json.loads((self.out/'mapping.json').read_text('utf8'))
        self.assertEqual(m['groups'][0]['rows'],[3,5,2])
    def test_sql(self):
        p=self.d/'source.db'
        with closing(sqlite3.connect(p)) as db:
            db.execute('create table batches(lot text,route text,duration real,yield text)')
            with self.src.open(encoding='utf8') as f:
                db.executemany('insert into batches values (?,?,?,?)',list(csv.reader(f))[1:])
            db.commit()
        self.src=p;self.c.update(table='batches',xlog=True,ylog=True)
        self.assertEqual(self.render()['checked'],18)
    def test_zero(self):
        self.c['ylog']=True
        rows,meta=read(self.src,self.c);rows[0]['yield']='0'
        with self.assertRaisesRegex(ValueError,'nonpositive'):prepare(rows,meta,self.c)
    def test_duplicates(self):
        rows,meta=read(self.src,self.c)
        rows[-1]=rows[0]
        self.assertEqual(len(prepare(rows,meta,self.c)[1]),19)
        self.assertEqual(meta['duplicates_flagged'],1)
    def test_crowding(self):
        self.c['group']='lot'
        with self.assertRaisesRegex(ValueError,'facets'):self.render()
if __name__=='__main__':unittest.main()
