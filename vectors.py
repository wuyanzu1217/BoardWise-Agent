"""② 向量检索：默认本地 LSA。SQLite 存向量；NumPy 做精确余弦检索。"""
import hashlib, json, sqlite3, threading
from contextlib import closing
import numpy as np
from engine import DB, ROOT, weights, tokens, scores

# 为小语料补充少量口语；它们只改变检索，不是新产品事实。
ALIASES = {'S09':'快递磕坏 开箱损坏 货损','C01':'板幅 墙宽 几张 用量','P03':'洞眼大小 两个孔之间','S06':'旧砖 不拆瓷砖 翻修'}
def unit(a):
    a=np.asarray(a,dtype=np.float64)
    if not np.isfinite(a).all(): raise ValueError('向量包含非法值')
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)

class VectorStore:
    def __init__(self,model,path=ROOT/'runtime'/'vectors.db'):
        self.model=model
        self.path=path
        path.parent.mkdir(exist_ok=True,parents=True)
        self.lock=threading.Lock()
        self.ids=[r['id'] for r in DB['rows']]
        self.docs=tuple(' '.join([DB['names'][r['product']],r['title'],r['quote'],r['answer'],
                                ALIASES.get(r['id'],'')]) for r in DB['rows'])
        self.key=hashlib.sha256(json.dumps([self.ids,self.docs]).encode()).hexdigest()
        index=weights(self.docs)
        self.idf=index['idf']
        self.vocab=list(self.idf)
        # LSA：把每条知识的词权重压缩到最多 32 个方向。新问题必须用同一套坐标。
        x=np.array([[row.get(k,[0])[0] for k in self.vocab] for row in index['vectors']])
        val,u=np.linalg.eigh(x@x.T)
        keep=np.flatnonzero(val>1e-9)[-32:]
        self.basis=(x.T@u[:,keep])/np.sqrt(val[keep])
        self.lsa=unit(x@self.basis)
        self.local='LSA-'+str(len(keep))
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE IF NOT EXISTS vectors(space TEXT,id TEXT,v BLOB,PRIMARY KEY(space,id))')
        # LSA 坐标方向在不同平台可能翻转，所以也校验投影矩阵。
        self.space=self.key+hashlib.sha256(self.basis.tobytes()).hexdigest()
        self.load(self.space,lambda:self.lsa)

    def load(self,space,build):
        with self.lock, closing(sqlite3.connect(self.path)) as db:
            records=dict(db.execute('SELECT id,v FROM vectors WHERE space=?',(space,)))
            if records.keys()==set(self.ids):
                return np.stack([np.frombuffer(records[k],dtype='<f4') for k in self.ids])
            matrix=unit(build()).astype('<f4')
            if matrix.ndim!=2 or len(matrix)!=len(self.ids): raise ValueError('索引不完整')
            with db:
                db.execute('DELETE FROM vectors WHERE space=?',(space,))
                db.executemany('INSERT INTO vectors VALUES(?,?,?)',
                               [(space,k,v.tobytes()) for k,v in zip(self.ids,matrix)])
            return matrix

    def search(self,q):
        fallback=False
        name=self.local
        if self.model.embed:
            try:
                key=self.key+'|'+self.model.url+'|'+self.model.embed
                docs=self.load(key,lambda:self.model.vectors(self.docs))
                query=unit(self.model.vectors((q,))[0])
                if docs.shape[1:]!=query.shape: raise ValueError('模型维度不同')
                name=getattr(self.model,'embed_label','本机 Embedding')
            except (ValueError,KeyError,TypeError,OSError,IndexError,AttributeError,OverflowError):
                fallback=True
        if name==self.local:
            docs=self.load(self.space,lambda:self.lsa)
            words=set(tokens(q))
            query=unit(np.array([self.idf[k] if k in words else 0 for k in self.vocab])@self.basis)
        # 单位向量的点积 = 余弦相似度。它不是回答正确的概率。
        cosine=docs@query
        mixed=.45*cosine+.55*np.asarray(scores(DB['index'],q))
        top=[dict(id=self.ids[i],title=DB['rows'][i]['title'],cos=round(float(cosine[i]),4))
             for i in np.argsort(-cosine)[:5] if cosine[i]>1e-6]
        return dict(backend=name,dim=len(query),fallback=fallback,top=top),mixed.tolist()

