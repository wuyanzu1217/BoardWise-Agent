"""Exercise the HTTP contracts using a disposable local database."""
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import create
from local_model import LocalModel

class ApiTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.client=TestClient(create(Path(tmp.name), LocalModel(False)))
        self.addCleanup(self.client.close)

    def ask(self,q,context=''):
        response=self.client.post('/api/ask',json={'question':q,'context':context})
        self.assertEqual(response.status_code,200)
        return response.json()

    def test_pages_and_status(self):
        self.assertIn('虚构样例数据',self.client.get('/').text)
        self.assertIn('/api/evaluate',self.client.get('/report').text)
        status=self.client.get('/api/status').json()
        self.assertEqual(status['entries'],42)
        self.assertFalse(status['chat_configured'])

    def test_calculation_evidence_and_context(self):
        r=self.ask('A板墙宽4.2米要几张')
        self.assertIn('5 张',r['calc'])
        self.assertEqual(r['tool'],'estimate_panels')
        self.assertEqual(r['refs'][0]['id'],'C01')
        self.assertEqual(self.ask('那厚度呢','C')['refs'][0]['id'],'C02')
        self.assertEqual(self.ask('A板导热系数')['state'],'unknown')

    def test_feedback_and_report(self):
        r=self.ask('测试客户：B板收到破损件怎么办')
        evt=r['event_id']
        self.assertEqual(self.client.post('/api/feedback',json={'id':evt,'correct':True}).status_code,200)
        self.assertEqual(self.client.post('/api/feedback',json={'id':999,'correct':True}).status_code,404)
        data=self.client.get('/api/report').json()
        self.assertEqual((data['total'],data['voted'],data['good']),(1,1,1))
        self.assertNotIn('测试客户',str(data))
        ev=self.client.post('/api/evaluate',json={}).json()
        self.assertEqual(ev['n'],ev['passed'])
        self.assertEqual(self.client.get('/api/report').json()['total'],1)

    def test_invalid_requests(self):
        for body in ({'question':' '},{'question':'A'*301},{'question':'A板', 'context':'X'}):
            self.assertEqual(self.client.post('/api/ask',json=body).status_code,422)

