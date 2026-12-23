"""接口替身测试。不会联网，不是对真实模型的评测。运行：python -m unittest -v"""
import json,unittest,tempfile
from pathlib import Path
from agent import Agent,SEARCH,CALC
from journal import Journal
from local_model import LocalModel

class Stub(LocalModel):
    def __init__(self):
        super().__init__(False)
        self.url='stub'
        self.chat='test'
        self.calls=[]
        self.tool=SEARCH
        self.rewrite=None
        self.draft='板宽固定为 1000 mm，不能定制宽度。[C01]'
    def post(self,path,payload):
        self.calls.append((path,payload))
        if path=='embeddings':
            return {'data':[{'index':i,'embedding':[1.,2.,3.]} for i in range(len(payload['input']))]}
        if 'tools' in payload:
            q=json.loads(payload['messages'][1]['content'])['原问题']
            msg={'tool_calls':[{'id':'abc','type':'function','function':{
                 'name':self.tool,'arguments':json.dumps({'question':self.rewrite or q})}}]}
        else:msg={'content':self.draft}
        return {'choices':[{'message':msg}]}

class Contracts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'vectors.db'
        self.m=Stub()
        self.a=Agent(self.m,self.path)

    def test_two_turns(self):
        r=self.a.run('A型饰面板多宽')
        self.assertEqual(r['draft'],self.m.draft)
        self.assertEqual(r['attempts'],2)
        msg=self.m.calls[-1][1]['messages'][-1]
        self.assertEqual((msg['role'],msg['tool_call_id']),('tool','abc'))
        self.assertIn('C01',msg['content'])

    def test_wrong_number_citation_or_missing(self):
        for text in ['板宽1750 mm。[C01]','宽度1000 mm。','宽度1000 mm。[S01]']:
            self.m.draft=text
            self.assertFalse(self.a.run('A型饰面板多宽')['draft'])

    def test_tool_boundaries(self):
        q='A型饰面板墙宽5米要几张？'
        self.m.tool=CALC
        r=self.a.run(q)
        self.assertEqual((r['route'],r['attempts']),('模型',1))
        self.assertIn('至少需要 5 张',r['calc'])
        self.m.rewrite=q.replace('5','8')
        for name in [CALC,'run_sql',SEARCH]:
            self.m.tool=name
            r=self.a.run(q)
            self.assertEqual(r['route'],'规则')
            self.assertIn('至少需要 5 张',r['calc'])
            self.assertTrue(r['errors'])

    def test_uncertain_cases(self):
        for width in ['5米有门窗','0米','-5米','5米和6米','5']:
            r=self.a.run('A型饰面板墙宽'+width+'要几张')
            self.assertEqual(r['state'],'review')
            self.assertNotIn('至少',r['calc'])
        self.assertEqual(self.a.run('A型饰面板几块钱')['tool'],SEARCH)
        self.assertEqual(self.a.run('板子多宽')['state'],'clarify')

    def test_unavailable(self):
        def fail(*args):raise TimeoutError()
        self.m.post=fail
        self.m.embed='test'
        r=self.a.run('A型饰面板多宽')
        self.assertEqual(r['refs'][0]['id'],'C01')
        self.assertEqual((r['route'],r['search']['fallback'],r['draft']),('规则',True,''))

    def test_persistent_embedding(self):
        for i in range(2):
            m=Stub()
            m.embed='same'
            a=Agent(m,self.path)
            r=a.run('A型饰面板多宽')
            sizes=[len(x['input']) for name,x in m.calls if name=='embeddings']
            self.assertEqual(sizes,[len(a.store.ids),1] if i==0 else [1])
            self.assertEqual(r['search']['dim'],3)

    def test_privacy(self):
        j=Journal(self.path.with_name('journal.db'))
        r=self.a.run('示例客户的A型饰面板多宽')
        i=j.log(r)
        j.vote(i,False)
        j.vote(i,True)
        d=j.snapshot()
        self.assertEqual((d['total'],d['voted'],d['good']),(1,1,1))
        self.assertNotIn('示例客户',str(d))
        self.assertNotIn('refs',d['events'][0])

