"""Make a reproducible demo trace using actual, offline HTTP endpoint results."""
from pathlib import Path
import sys,json,tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import create
from local_model import LocalModel
from fastapi.testclient import TestClient

def run():
    with tempfile.TemporaryDirectory() as d,TestClient(create(Path(d), LocalModel(False))) as client:
        questions=[
            ('01','跨产品检索','A板和B板宽度都能定制吗？'),
            ('02','工具调用','A板墙宽4.2米要几张？'),
            ('03','人工复核','A板墙宽4.2米有门窗要几张？'),
            ('04','资料不足','A板导热系数是多少？')
        ]
        results=[]
        for no,title,q in questions:
            resp=client.post('/api/ask',json={'question':q})
            resp.raise_for_status()
            r=resp.json()
            results.append(dict(no=no,title=title,question=q,**r))
        client.post('/api/feedback',json={'id':results[0]['event_id'],'correct':True}).raise_for_status()
        ev=client.post('/api/evaluate',json={})
        ev.raise_for_status()
        journal=client.get('/api/report').json()
        # Remove timestamps to avoid embedding computer-local metadata. Keep measured timings.
        for e in journal['events']: e.pop('ts',None)
        for e in journal['reports'].values():e.pop('ts',None)
        data=dict(status=client.get('/api/status').json(),results=results,evaluation=ev.json(),journal=journal,
                  note='Actual offline HTTP test output. Synthetic product data; no real LLM request.')
    return data

def write(data):
    out=ROOT/'docs'
    (out/'demo-data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    template=(ROOT/'scripts/demo-template.html').read_text(encoding='utf8')
    (out/'demo.html').write_text(template.replace('__DEMO_DATA__',json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')),encoding='utf8')
if __name__=='__main__':write(run())

