"""BoardWise: small, auditable knowledge base. Standard library only."""
import collections as co
import json, math, re, time, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def norm(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text).lower())

def tokens(text):
    # Word boundaries are unreliable on Chinese SKU strings: keep 1- and 2-grams.
    parts = re.findall(r'[一-鿿]+|[a-z]+|\d+(?:\.\d+)?', norm(text))
    return [t for s in parts for t in ([s] if s.isascii() else
            list(s)+[s[i:i+2] for i in range(len(s)-1)])]

def weights(texts):
    docs = [co.Counter(tokens(t)) for t in texts]
    df = co.Counter(k for d in docs for k in d)
    idf = {k:math.log((len(docs)+1)/(v+.5)) for k,v in df.items()}
    avg = sum(sum(d.values()) for d in docs)/len(docs)
    vectors=[]
    for d in docs:
        size=sum(d.values())
        v={k:(1+math.log(tf))*idf[k] for k,tf in d.items()}
        length=math.sqrt(sum(x*x for x in v.values())) or 1
        # Store both unit TF-IDF and BM25 term contributions.
        vectors.append({k:[round(v[k]/length,7),round(idf[k]*tf*2.2/(tf+1.2*(.25+.75*size/avg)),7)]
                        for k,tf in d.items()})
    return dict(idf=idf,vectors=vectors)

def match_terms(q):
    return list(dict.fromkeys(tokens(q)))

def scores(index,q):
    keys=[k for k in match_terms(q) if k in index['idf']]
    denom=math.sqrt(sum(index['idf'][k]**2 for k in keys)) or 1
    pairs=[]
    for v in index['vectors']:
        hit=[k for k in keys if k in v]
        pairs.append((sum(v[k][0]*index['idf'][k] for k in hit)/denom,
                      sum(v[k][1] for k in hit)))
    peak=max([b for _,b in pairs]+[.001])
    return [.55*a+.45*b/peak for a,b in pairs]

def load_db(file=ROOT/'data/catalog.json'):
    db=json.loads(file.read_text(encoding='utf8'))
    rows=db['rows']
    if not rows or len(set(r['id'] for r in rows))!=len(rows):
        raise ValueError('条目为空或 ID 重复')
    for r in rows:
        if not all(r.get(x) for x in ('source','loc','title','quote','answer','topics')) or r['product'] not in db['names']:
            raise ValueError('条目信息不完整: '+r['id'])
        if set(r['topics'])-db['topics'].keys(): raise ValueError('未定义主题: '+r['id'])
    if not any(str(db['width_mm']) in r['quote'] and r['product']=='C' and 'size' in r['topics'] for r in rows):
        raise ValueError('计算参数与资料不符')
    db['index']=weights([r['title']+' '+r['quote']+' '+r['answer'] for r in rows])
    return db

DB=load_db()
def prepare(q,context='',db=DB):
    q=norm(q)
    products=[k for k,v in db['alias'].items() if re.search(v,q)]
    if not products and context in db['names'] and not re.search(r'[a-z]型|[a-z]板|样例[a-z]',q): products=[context]
    if not products and re.search('对比|比较|三款|三种|各自|分别',q): products=list(db['names'])
    topics=[k for k,v in db['topics'].items() if re.search(v,q)]
    def drop(*keys):
        topics[:]=[x for x in topics if x not in keys]
    if 'image' in topics: drop('size')
    if 'thick' in topics and not re.search('宽|长|幅面',q): drop('size')
    if 'tiles' in topics or 'plaster' in topics: drop('install')
    if 'wet' in topics: drop('scene')
    if len(products)>1 and not topics and re.search('区别|比较|对比|不同|差别',q):
        topics=['size','thick','core']
    if re.search('内部利润|底价|毛利|采购成本',q): topics=[]
    return products,topics

def requests_count(q,products):
    return products==['C'] and bool(re.search('几张|多少张|几块(?!钱)|多少块(?!钱)|用量|几片|多少片',q))

def measure(q,products,width):
    if not requests_count(q,products): return None
    if re.search(r'[-−负]\d|\d[,，]\d|\d+\.\d+\.\d+',q) or len(re.findall(r'\d+(?:\.\d+)?(?:毫米|厘米|mm|cm|米|m)',q))>1:
        return '请复核墙宽与单位，一次只估算一个净宽。'
    if re.search('门窗|横铺|多面|转角|有窗|有门|拼花',q): return '需要核对排版图，不按单面整板直接估算。'
    m=re.search(r'(?:墙面?净?宽|净宽|墙面?宽度|墙长|宽度|宽)(?:为|是|约)?(\d+(?:\.\d+)?)(毫米|厘米|mm|cm|米|m)(?![²2])',q)
    if not m: m=re.search(r'(\d+(?:\.\d+)?)(毫米|厘米|mm|cm|米|m)(?:的)?宽',q)
    if not m: return '请按“墙宽 5 米，需要几张”提供单面净宽和单位。'
    mm=round(float(m[1])*{'毫米':1,'mm':1,'厘米':10,'cm':10,'米':1000,'m':1000}[m[2]],5)
    if not 0<mm<=100000: return '请复核墙宽与单位。'
    return f'按单面竖铺、整板通高估算，至少需要 {math.ceil(mm/width)} 张（{mm:g} ÷ {width}，向上取整）。未计门窗、拼缝与损耗，不是下单数量。'

def ask(question,context='',rank=None,db=DB,*,use_calc=True):
    start=time.perf_counter()
    q=norm(question)
    products,topics=prepare(q,context,db)
    if rank is None: rank=scores(db['index'],q)
    mode='本地检索'
    missing=[]
    ids=[]
    by_id={r['id']:r for r in db['rows']}
    calc=measure(q,products,db['width_mm']) if use_calc else None
    if calc and 'size' not in topics: topics.append('size')
    for p in products:
        for t in topics:
            candidates=[i for i,r in enumerate(db['rows']) if r['product']==p and t in r['topics']]
            if not candidates:
                missing.append(db['names'][p]+' · '+db['labels'][t])
            else:
                ordered=sorted(candidates,key=lambda i:rank[i],reverse=True)
                for i in ordered[:2 if t in ('install','core','scene') else 1]:
                    k=db['rows'][i]['id']
                    if k not in ids: ids.append(k)
    if re.search('密度|含水率|产地|重量|每张多重|导热|专利号|报告编号|证书编号|耐高温|耐多少度|隔音|抗菌|质检编号|保温|每平多重|包税',q):
        missing.append('未收录的参数或编号')
    if 'sample' in topics and '包邮' in q: missing.append('样品运费')
    refs=[by_id[k] for k in ids]
    state='ok'
    if not products: state='clarify'
    elif not ids: state='unknown'
    elif missing or any(r['review'] for r in refs) or (calc and '至少' not in calc): state='review'
    return dict(state=state,products=products,topics=topics,refs=refs,missing=missing,calc=calc,mode=mode,
                elapsed=round((time.perf_counter()-start)*1000,2))

