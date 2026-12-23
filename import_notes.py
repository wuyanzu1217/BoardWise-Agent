"""Append reviewed knowledge rows to an editable catalog. Preview by default.

Supported inputs (all rows are validated against the catalog schema before
anything is written):
  .md    ## 标题, metadata JSON line, excerpt, ---答复---, reviewed answer
  .csv   header row: id,product,title,loc,quote,answer,topics,review
         topics separated by | or ;  review is true/false
  .tsv   same columns, tab separated
  .json  a list of row objects with the same fields (topics as a list)
"""
from pathlib import Path
import argparse, csv, io, json, re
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

def _row(info,source):
    topics=info['topics']
    if isinstance(topics,str):
        topics=[t.strip() for t in re.split(r'[|;]',topics) if t.strip()]
    review=info['review']
    if isinstance(review,str):
        review=review.strip().lower() in ('true','1','yes','是')
    if not re.fullmatch('[CPS][0-9]{2,5}',info['id']) or info['id'][0]!=info['product']:
        raise ValueError('产品与编号不一致: '+str(info.get('id')))
    if not isinstance(review,bool) or not isinstance(topics,list) or not topics:
        raise ValueError('review 需要布尔值，topics 需要非空数组: '+info['id'])
    return dict(id=info['id'],product=info['product'],topics=topics,
                source=source,loc=info['loc'],title=info['title'],
                quote=str(info['quote']).strip(),answer=str(info['answer']).strip(),
                review=review)

def parse_file(path):
    text=path.read_text(encoding='utf-8-sig')
    suffix=path.suffix.lower()
    if suffix=='.md':
        return list(parse(text,path.name))
    if suffix in ('.csv','.tsv'):
        reader=csv.DictReader(io.StringIO(text),
                              delimiter='\t' if suffix=='.tsv' else ',')
        return [_row(row,path.name) for row in reader if row.get('id')]
    if suffix=='.json':
        rows=json.loads(text)
        if not isinstance(rows,list): raise ValueError('JSON 需要是条目数组')
        return [_row(row,path.name) for row in rows]
    raise ValueError('只支持 .md / .csv / .tsv / .json 导入')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path)
    p.add_argument('--apply',action='store_true')
    args=p.parse_args()
    target=ROOT/'data/catalog.json'
    db=json.loads(target.read_text(encoding='utf8'))
    additions=parse_file(args.file)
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
