"""Web 入口。浏览器只连本机 FastAPI；不要将本服务暴露到公网。"""
import json,os,secrets,webbrowser,threading,sys
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from engine import DB,ROOT
from agent import Agent
from evaluate import evaluate
from local_model import LocalModel
from journal import Journal

class Query(BaseModel):
    question:str=Field(min_length=1,max_length=300,pattern=r'\S')
    context:str=Field(default='',pattern='^[CSP]?$')
class Feedback(BaseModel):
    id:int=Field(gt=0)
    correct:bool

def page():
    data={k:v for k,v in DB.items() if k!='index'}
    return (ROOT/'ui/index.html').read_text(encoding='utf8').replace(
        '/*DATA*/null',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))

def create(folder=ROOT/'runtime',model=None):
    service=FastAPI(title='BoardWise-Agent · Public Demo',docs_url=None,redoc_url=None)
    hosts=[h.strip() for h in os.getenv('BOARD_ALLOWED_HOSTS','localhost,127.0.0.1,testserver').split(',') if h.strip()]
    service.add_middleware(TrustedHostMiddleware,allowed_hosts=hosts)
    token=os.getenv('BOARD_ACCESS_TOKEN','').strip()
    if token:
        @service.middleware('http')
        async def require_token(request:Request,call_next):
            # Optional shared token for LAN/container use; header only,
            # constant-time compare, never logged.
            if request.url.path.startswith('/api/') and not secrets.compare_digest(
                    request.headers.get('x-board-token',''),token):
                from fastapi.responses import JSONResponse
                return JSONResponse({'detail':'需要访问令牌'},status_code=401)
            return await call_next(request)
    agent=Agent(model,folder/'vectors.db')
    journal=Journal(folder/'journal.db')
    @service.get('/',response_class=HTMLResponse)
    def home():return page()
    @service.get('/report',response_class=HTMLResponse)
    def report():return (ROOT/'ui/report.html').read_text(encoding='utf8')
    @service.post('/api/ask')
    def query(body:Query):
        r=agent.run(body.question,body.context)
        r['event_id']=journal.log(r)
        return r
    @service.post('/api/feedback')
    def feedback(body:Feedback):
        if not journal.vote(body.id,body.correct):raise HTTPException(404,'记录已不存在')
        return {'saved':True}
    @service.get('/api/report')
    def data():return journal.snapshot()
    @service.post('/api/evaluate')
    def test(body:dict):
        # 评测按钮始终走离线基线，不意外触发 43 次或更多模型请求。
        report=evaluate(Agent(LocalModel(False),folder/'vectors.db'))
        journal.save('baseline',report)
        return report
    @service.get('/api/status')
    def status():return {'entries':len(DB['rows']),'chat_configured':bool(agent.model.chat),
                         'embedding_configured':bool(agent.model.embed),
                         **agent.model.describe()}
    return service

if __name__=='__main__':
    import uvicorn
    app=create()
    if '--no-browser' not in sys.argv:
        threading.Timer(1.4,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
    uvicorn.run(app,host=os.getenv('BOARD_HOST','127.0.0.1'),
                port=int(os.getenv('BOARD_APP_PORT','8765')),access_log=False)

