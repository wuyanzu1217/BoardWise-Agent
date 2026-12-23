"""Render actual API traces as explanation cards and a captioned silent video.
Not a screen recording. Optional: Pillow, FFmpeg, a CJK font.
"""
from pathlib import Path
import os, json, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
D=json.loads((ROOT/'docs/demo-data.json').read_text(encoding='utf8'))
FONT=os.getenv('DEMO_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
BOLD=os.getenv('DEMO_FONT_BOLD','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
W,H=1280,720
BG='#f2f6f3'; INK='#18392f'; GREEN='#16715c'; MUTED='#577268'; LINE='#d5e3dc'; WHITE='#ffffff'; SOFT='#e5f1eb'
def f(n,b=False):return ImageFont.truetype(BOLD if b else FONT,n)
def text(d,xy,s,n=22,color=INK,b=False):d.text(xy,str(s),font=f(n,b),fill=color)
def wrap(d,s,width,n,b=False):
    lines=[]
    for para in str(s).split('\n'):
        line=''
        for ch in para:
            if line and d.textlength(line+ch,font=f(n,b))>width:
                lines.append(line);line=ch
            else: line+=ch
        lines.append(line)
    return lines
def block(d,x,y,s,width,n=23,color=INK,b=False,leading=1.55):
    for line in wrap(d,s,width,n,b):
        text(d,(x,y),line,n,color,b); y+=round(n*leading)
    return y
def rect(d,xy,fill=WHITE,outline=LINE,r=18): d.rounded_rectangle(xy,r,fill=fill,outline=outline,width=2)
def base(num,title,sub):
    im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
    text(d,(48,25),'BOARDWISE / PUBLIC DEMO',20,GREEN,True)
    text(d,(1010,25),num+'  /  06',20,MUTED)
    text(d,(48,65),title,37,INK,True)
    text(d,(48,120),sub,19,MUTED)
    d.line((48,155,1232,155),fill=LINE,width=2)
    text(d,(48,677),'实际离线 API 记录 · 虚构数据 · 运行回放图（非浏览器截图）',17,MUTED)
    return im,d
def overview():
    im,d=base('01','企业产品知识问答 Agent','从产品资料到可核对的答复：检索、计算、复核与评测。')
    rect(d,(48,180,780,635))
    text(d,(74,205),'设计重点',27,INK,True)
    y=265
    for n,a,b in [('01','查得到','混合检索 + 可追溯知识引用'),('02','算得对','白名单工具 + 确定性计算'),('03','知道何时停','资料缺失时拒绝编造，留给人工复核')]:
        text(d,(78,y),n,23,GREEN,True);text(d,(142,y-2),a,26,INK,True);text(d,(142,y+37),b,20,MUTED);y+=115
    rect(d,(800,180,1232,635),SOFT)
    text(d,(828,205),'公开版试验环境',26,INK,True)
    text(d,(828,265),str(D['status']['entries']),68,GREEN,True);text(d,(828,351),'虚构知识条目 / 3 类产品',21,MUTED)
    text(d,(828,406),'0 次模型 API 调用',28,INK,True)
    block(d,828,464,'本次运行采用 LSA 向量 + 关键词检索；模型接口已实现，未做真实模型联调。',370,22,MUTED)
    return im
def scenario(idx,r):
    im,d=base(f'{idx+2:02}',r['title'],r['question'])
    rect(d,(48,180,775,635));rect(d,(795,180,1232,635))
    text(d,(74,200),'回答与证据',25,INK,True)
    states={'ok':'有资料依据','review':'需人工复核','unknown':'资料不足','clarify':'请补充产品'}
    state=states[r['state']]
    text(d,(480,202),state,22,GREEN if r['state']=='ok' else '#a36c26',True)
    y=253
    if r['calc']:
        rect(d,(70,y,753,y+105),SOFT if r['state']=='ok' else '#fff0d5')
        block(d,87,y+12,r['calc'],648,21,INK,True,1.4);y+=125
    for ref in r['refs']:
        text(d,(75,y),ref['id']+'  '+ref['title'],23,GREEN,True);y+=39
        y=block(d,75,y,ref['answer'],662,22,INK,False,1.42)+4
        text(d,(75,y),ref['source']+' · '+ref['loc'],16,MUTED);y+=39
    if not r['refs']:
        rect(d,(70,y,753,y+126),'#fff0d5')
        block(d,87,y+15,'现有资料没有该参数；不提供无依据的结论。',645,28,INK,True)
    text(d,(822,200),'工具与检索',25,INK,True)
    text(d,(822,252),r['tool'],24,GREEN,True)
    text(d,(822,289),r['route']+'选择 / '+r['search']['backend'],21,MUTED)
    text(d,(822,337),'向量前三候选',21,INK,True)
    y=379
    for t in r['search']['top'][:3]:
        block(d,822,y,t['id']+'  '+t['title']+'  '+format(t['cos'],'.3f'),382,21);y+=42
    d.line((822,517,1202,517),fill=LINE,width=2)
    text(d,(822,534),f"{r['elapsed']} ms · 模型请求 {r['attempts']} 次",21,INK)
    block(d,822,574,'最终引用还要按产品与主题筛选。',380,18,MUTED)
    return im
def report():
    im,d=base('06','评测与运行记录','固定题库对照执行结果；模型准确率暂无数据。')
    m=D['evaluation']
    for i,(label,value) in enumerate([('业务回归',f"{m['passed']}/{m['n']}"),('向量前三命中',f"{m['hits']}/{m['queries']}"),('资料答复要点',f"{m['points']}/{m['point_n']}")]):
        x=48+i*397;rect(d,(x,180,x+382,320),SOFT);text(d,(x+22,196),label,22,MUTED);text(d,(x+22,234),value,46,GREEN,True)
    rect(d,(48,338,1232,635))
    text(d,(72,358),'实际运行日志',25,INK,True)
    y=410
    for row in D['journal']['events'][::-1]:
        text(d,(74,y),row['tool'],22,GREEN,True);text(d,(472,y),{'ok':'有依据','unknown':'资料不足','review':'需人工复核'}[row['state']],21,INK);text(d,(730,y),'引用 '+(' / '.join(row['ids']) or '—'),20,MUTED);text(d,(1080,y),str(row['elapsed'])+' ms',20,MUTED);y+=43
    text(d,(74,600),'评测基于已知题库，不等于真实模型生成准确率或生产环境结果。',18,MUTED)
    return im
out=ROOT/'docs/assets';out.mkdir(exist_ok=True)
frames=[overview()]+[scenario(i,r) for i,r in enumerate(D['results'])]+[report()]
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp); names=['overview','retrieval','calculation','review','unknown','evaluation']
    for i,(im,name) in enumerate(zip(frames,names)):
        im.save(out/(name+'.png'),optimize=True)
        im.save(p/f'{i:02d}.jpg',quality=95)
    # 6 cards x 10 seconds, 30 fps. Still-frame demo, deliberately not a screen recording.
    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','1/10','-i',str(p/'%02d.jpg'),'-vf','fps=30,format=yuv420p','-c:v','libx264','-crf','24','-movflags','+faststart',str(out/'demo.mp4')],check=True)

