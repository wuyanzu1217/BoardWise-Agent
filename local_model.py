"""Optional loopback model. No cloud credentials, no external fallback."""
import json, os, math, urllib.request
from functools import lru_cache

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

class LocalModel:
    def __init__(self,enabled=True):
        self.chat=os.getenv('BOARD_CHAT','').strip()
        self.embed=os.getenv('BOARD_EMBED','').strip()
        if not enabled:
            self.chat=self.embed=""
            return
        port=int(os.getenv('BOARD_PORT','11434'))
        self.url=f'http://127.0.0.1:{port}/v1/'
    def post(self,path,payload):
        req=urllib.request.Request(self.url+path,data=json.dumps(payload).encode(),
                                   headers={'Content-Type':'application/json'})
        # Ignore HTTP proxy environment variables for loopback calls; reject redirects.
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        with opener.open(req,timeout=18) as res:
            return json.loads(res.read(4000000))
    @lru_cache(maxsize=4)
    def vectors(self,items):
        data=self.post('embeddings',{'model':self.embed,'input':list(items)})['data']
        if len(data)!=len(items): raise ValueError('vector count')
        out=[]
        for index,x in enumerate(sorted(data,key=lambda x:x['index'])):
            a=x['embedding']
            n=math.sqrt(sum(f*f for f in a))
            if not n or not math.isfinite(n) or index!=x['index']: raise ValueError('invalid vector')
            out.append([k/n for k in a])
        return out
