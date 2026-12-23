"""⑤ 回归、向量召回、模型草稿分开统计。默认不触发大模型。"""
import json,sys,re
from engine import ROOT,norm
from agent import Agent
from local_model import LocalModel
from journal import Journal

# 固定参考要点，独立于程序实际返回的答案。正则匹配只能初筛，不能代替人工判断。
POINTS={'A板能定制宽度吗': ['1000', '不支持|不能|不可'], 'A型饰面板厚度是多少': ['9mm'], 'A板样品多大': ['80mm', '两块|2块'], 'A板能OEM贴牌吗': ['不提供贴牌|不支持贴牌|不能贴牌'], 'A板主图尺寸': ['1200×1200', '1080×1620'], 'B板多宽': ['450', '900', '2200'], 'B板厚度多少': ['6mm', '11mm'], 'B板有锁扣吗': ['明缝', '不提供锁扣|不支持锁扣|无锁扣'], 'B板到货破损怎么办': ['拍照', '运单', '人工'], 'C板的孔径和孔距是多少': ['12mm', '60mm', '通孔']}
def matches(q,text):
    return all(re.search(x,norm(text)) for x in POINTS[q])

def evaluate(agent,live=False):
    cases=json.loads((ROOT/'tests/cases.json').read_text(encoding='utf8'))
    data=dict(n=len(cases),passed=0,state=0,refs=0,hits=0,queries=0,points=0,point_n=len(POINTS),
              drafts=0,matched=0,attempts=0,model_routes=0,fallbacks=0,failures=[],samples=[],misses=[])
    for q,ctx,state,refs,*expected_text in cases:
        r=agent.run(q,ctx)
        want=set(refs.split())
        actual={x['id'] for x in r['refs']}
        ok_state=r['state']==state
        ok_refs=want==actual
        ok_calc=all(x in (r['calc'] or '') for x in expected_text)
        data['state']+=ok_state
        data['refs']+=ok_refs
        data['attempts']+=r['attempts']
        data['model_routes']+=r['route']=='模型'
        data['fallbacks']+=bool(r['errors'])
        if ok_state and ok_refs and ok_calc:data['passed']+=1
        else:data['failures'].append(dict(q=q,want=state+' '+refs,got=r['state']+' '+' '.join(sorted(actual)),calc=r['calc']))
        if want:
            data['queries']+=1
            if want.intersection(x['id'] for x in r['search']['top'][:3]): data['hits']+=1
            else:data['misses'].append(q)
        if q in POINTS:
            data['points']+=matches(q,' '.join(x['answer'] for x in r['refs']))
            if live:
                text=r['draft']
                data['drafts']+=bool(text)
                good=bool(text) and matches(q,text) and ok_state and ok_refs
                data['matched']+=good
                data['samples'].append(dict(question=q,draft=text,match=good,errors=r['errors']))
    return data

if __name__=='__main__':
    live='--model' in sys.argv
    model=LocalModel(enabled=live)
    if live and not model.chat:sys.exit('请先配置模型（BOARD_PROVIDER=deepseek/deepseek-local/cloud/local）；未执行模型评测。')
    out=evaluate(Agent(model),live)
    Journal().save('model' if live else 'baseline',out)
    print('回归 {passed}/{n}；向量前三命中 {hits}/{queries}；资料答复要点 {points}/{point_n}'.format(**out))
    print('前三未命中：',out['misses'])
    if live:
        print('模型选工具 {model_routes}/{n}；对话请求尝试 {attempts} 次；抽查草稿覆盖 {drafts}/{point_n}'.format(**out))
        print('草稿要点初筛：',str(out['matched'])+'/'+str(out['drafts']) if out['drafts'] else '无可评草稿')
    if out['failures']:print(out['failures'])
    if out['passed']!=out['n'] or out['points']!=out['point_n'] or (live and not out['drafts']):sys.exit(1)

