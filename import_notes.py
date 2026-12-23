"""Append reviewed Markdown sections to an editable catalog. Preview by default.
Format: ## 标题, metadata JSON line, excerpt, ---答复---, reviewed answer.
"""
from pathlib import Path
import argparse, json, re
from engine import ROOT,load_db

def parse(text,source):
    blocks=re.split(r'^##\s+',text,flags=re.M)[1:]
    if not blocks: raise ValueError('缺少二级标题 ##')
    for block in blocks:
        title,meta,content=block.strip().split('\n',2)
        info=json.loads(meta)
        quote,answer=content.split('---答复---',1)
        if not re.fullmatch('[CPS][0-9]{2,5}',info['id']) or info['id'][0]!=info['product']:
            raise ValueError('产品与编号不一致')
        if not isinstance(info['review'],bool) or not isinstance(info['topics'],list):
            raise ValueError('review 需要布尔值，topics 需要数组')
        yield dict(id=info['id'],product=info['product'],topics=info['topics'],
                   source=source,loc=info['loc'],title=title,quote=quote.strip(),
                   answer=answer.strip(),review=info['review'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    p.add_argument('--apply',action='store_true')
    args=p.parse_args()
    target=ROOT/'data/catalog.json'
    db=json.loads(target.read_text(encoding='utf8'))
    additions=list(parse(args.file.read_text(encoding='utf-8-sig'),args.file.name))
    db['rows']+=additions
    check=target.with_suffix('.staging')
    try:
        check.write_text(json.dumps(db,ensure_ascii=False,indent=2),encoding='utf8')
        load_db(check)
        print('预检：',[(r['id'],r['title']) for r in additions])
        if args.apply:
            backup=target.with_suffix('.bak')
            backup.write_bytes(target.read_bytes())
            check.replace(target)
            print('已写入，旧文件备份到 catalog.bak。请重启服务并重新运行评测。')
        else:
            print('预览模式，未改动。确认后加 --apply。')
    finally: check.unlink(missing_ok=True)
