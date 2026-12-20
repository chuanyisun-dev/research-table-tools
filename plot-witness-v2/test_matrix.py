from pathlib import Path
import tempfile,unittest,json
from xml.etree import ElementTree as ET
from matrix import cells,main,load,ranks,verify
root=Path(__file__).resolve().parent
class Matrix(unittest.TestCase):
    def setUp(self):
        self.c=load(root/'matrix.json')
        self.f=root/'matrix.csv'
    def test_ties(self):
        self.assertEqual(ranks([9,3,9,5]),[3.5,1,3.5,2])
    def test_pairs(self):
        v=cells(self.f,self.c)['cells']
        self.assertEqual([z['n'] for z in v if z['a']=='output'],[7,7,7])
        self.assertEqual(sum(z['issue']=='constant' for z in v),5)
        self.assertEqual(v[0]['n'],8)
    def test_pearson(self):
        self.c['method']='pearson'
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'s.csv';p.write_text('a,b,c\n1,2,0\n2,1,\n3,0,6\n','utf8')
            self.c['columns']=['a','b','c']
            v=cells(p,self.c)['cells']
            self.assertAlmostEqual(v[1]['value'],-1)
            self.assertIsNone(v[-1]['value'])
    def test_modified_label(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)/'result'
            main(self.f,root/'matrix.json',d)
            p=d/'matrix.svg'
            doc=ET.parse(p)
            node=doc.find(".//*[@id='label_0_0']").find('.//{*}text')
            node.text='wrong'
            doc.write(p)
            with self.assertRaisesRegex(ValueError,'label mismatch'):verify(self.f,d)
if __name__=='__main__':unittest.main()
