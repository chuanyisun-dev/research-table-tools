import unittest,sqlite3,tempfile,json,csv
from pathlib import Path
from contextlib import closing
import numpy as np
from scipy import stats
from analyze import run
from inference import compare,holm
from association import association

root=Path(__file__).resolve().parent
class Lab(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.c=json.loads((root/'plan.json').read_text('utf8'))
        self.c['plot']=False
    def trial(self,data,name='out'):
        p=self.d/'test.csv'
        p.write_text('id,arm,score\n'+data,'utf8')
        f=self.d/'rules.json'
        f.write_text(json.dumps(self.c),'utf8')
        return run(p,f,self.d/name)
    def test_reference(self):
        result=run(root/'example.csv',root/'plan.json',self.d/'ref')
        self.assertEqual(result['actions'],dict(use=16,missing_value=1,outside_bounds=1))
        a,b,c=np.arange(1.,6),np.arange(4.,9),np.array([2.,3,8,9,12,19])
        self.assertAlmostEqual(result['omnibus']['F'],5.45578442144206)
        import inspect
        if 'equal_var' in inspect.signature(stats.f_oneway).parameters:
            self.assertAlmostEqual(result['omnibus']['p'],stats.f_oneway(a,b,c,equal_var=False).pvalue)
        for z,(x,y) in zip(result['contrasts'],[(a,b),(a,c),(b,c)]):
            ref=stats.ttest_ind(x,y,equal_var=False)
            self.assertAlmostEqual(z['p'],ref.pvalue)
            self.assertAlmostEqual(z['df'],ref.df)
            np.testing.assert_allclose(z['difference_ci'],ref.confidence_interval())
        self.assertAlmostEqual(result['contrasts'][0]['p_holm'],.051215043701348)
        self.assertGreater((self.d/'ref/groups.png').stat().st_size,1000)
    def test_pairs(self):
        self.c.update(design='paired',levels=['A','B'])
        r=self.trial('1,A,1\n2,A,4\n3,A,6\n4,A,4\n3,B,7\n2,B,2\n1,B,2\n4,B,NA\n')
        self.assertEqual(r['actions'],dict(use=6,unpaired=1,missing_value=1))
        self.assertAlmostEqual(r['contrasts'][0]['p'],stats.ttest_rel([1,4,6],[2,2,7]).pvalue)
    def test_collision(self):
        r=self.trial('x,A,0\nx,B,4\ny,C,9\nz,C,0\nq,B,xxx\n')
        self.assertEqual(r['actions'],dict(ambiguous_id=2,use=2,parse_error=1))
        self.assertEqual(r['groups']['C']['min'],0)
        self.assertFalse(r['contrasts'])
    def test_sqlite(self):
        file=self.d/'demo.sqlite'
        with closing(sqlite3.connect(file)) as conn:
            conn.execute('create table measures(id text,arm text,score text)')
            with (root/'example.csv').open(encoding='utf8') as f:
                conn.executemany('insert into measures values (?,?,?)',list(csv.reader(f))[1:])
            conn.commit()
        self.c['table']='measures'
        f=self.d/'db.json';f.write_text(json.dumps(self.c),'utf8')
        db=run(file,f,self.d/'db')
        other=run(root/'example.csv',root/'plan.json',self.d/'flat')
        for k in ('actions','groups','omnibus','contrasts'):self.assertEqual(db[k],other[k])
    def test_constants(self):
        r=compare([np.ones(4),np.ones(5)],['A','B'],self.c)
        self.assertNotIn('p',r['contrasts'][0])
    def test_rank(self):
        self.c.update(method='rank')
        xs=[np.arange(5.),np.arange(6.)+3]
        z=compare(xs,['A','B'],self.c)['contrasts'][0]
        self.assertAlmostEqual(z['cliff_delta'],np.sign(xs[0][:,None]-xs[1]).mean())
        self.assertEqual(z,compare(xs,['A','B'],self.c)['contrasts'][0])
    def test_holm(self):
        rows=[dict(p=p) for p in (.02,.011,.01)]
        holm(rows)
        self.assertEqual([r['p_holm'] for r in rows],[.03]*3)
    def test_association(self):
        r=association([1,2,3,4,5],[5,3,2,1,np.nan],method='pearson')
        self.assertEqual(r['excluded_indices'],[4])
        np.testing.assert_allclose(r['fisher_ci'],stats.pearsonr([1,2,3,4],[5,3,2,1]).confidence_interval())
        s=association(range(10),range(10),method='spearman')
        self.assertAlmostEqual(s['estimate'],1)
        self.assertLess(s['p'],.01)
if __name__=='__main__':unittest.main()
