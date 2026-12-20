import unittest,sqlite3,tempfile,csv,json
from pathlib import Path
from contextlib import closing
from flow import execute
root=Path(__file__).resolve().parent
class Pipeline(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.d=Path(t.name);self.src=root/'example.csv';self.p=self.d/'p.json';self.out=self.d/'run'
        self.c=json.loads((root/'plan.json').read_text('utf8'))
        self.c['mirror']=dict(file='m.db',table='copy',map=dict(score='result'))
        self.p.write_text(json.dumps(self.c),'utf8')
        with closing(sqlite3.connect(self.d/'m.db')) as db:
            db.execute('create table copy(id text,arm text,result text)')
            with self.src.open(encoding='utf8') as f:db.executemany('insert into copy values(?,?,?)',list(csv.reader(f))[1:][::-1])
            db.commit()
    def test_mismatch(self):
        with closing(sqlite3.connect(self.d/'m.db')) as db:
            db.execute("update copy set result=15 where id='01'");db.commit()
        with self.assertRaisesRegex(ValueError,'mirror mismatch'):execute(self.src,self.p,self.out)
        self.assertFalse((self.out/'analysis').exists())
    def test_replay(self):
        args=(self.src,self.p,self.out)
        self.assertEqual(execute(*args)[0],'verified')
        self.assertEqual(execute(*args,resume=True)[0],'verified')
        (self.out/'report.md').write_text('edited','utf8')
        with self.assertRaisesRegex(ValueError,'report changed'):execute(*args,resume=True)
    def test_resume(self):
        from unittest.mock import patch
        args=(self.src,self.p,self.out)
        with patch('flow.draw',side_effect=RuntimeError('interrupted')):
            with self.assertRaises(RuntimeError):execute(*args)
        with patch('flow.run',side_effect=AssertionError('unnecessary repeat')):
            self.assertEqual(execute(*args,resume=True)[0],'verified')
        self.p.write_text('{}','utf8')
        with self.assertRaises((KeyError,ValueError)):execute(*args,resume=True)
if __name__=='__main__':unittest.main()
