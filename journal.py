"""⑤ 日志仅保留运行元数据；不写入原始问题或回复。"""
import sqlite3,json
from datetime import datetime
from contextlib import closing
from engine import ROOT

class Journal:
    def __init__(self,path=ROOT/'runtime'/'journal.db'):
        self.path=path
        path.parent.mkdir(exist_ok=True,parents=True)
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,ts TEXT,payload TEXT,vote INTEGER)')
            db.execute('CREATE TABLE IF NOT EXISTS reports(kind TEXT PRIMARY KEY,ts TEXT,payload TEXT)')

    def log(self,result):
        row={k:result[k] for k in ['state','route','tool','elapsed','errors','attempts']}
        row.update(ids=[r['id'] for r in result['refs']],backend=result['search']['backend'],draft=bool(result['draft']))
        with closing(sqlite3.connect(self.path)) as db,db:
            idx=db.execute('INSERT INTO events(ts,payload) VALUES(?,?)',(now(),json.dumps(row))).lastrowid
            db.execute('DELETE FROM events WHERE id<=?',(idx-1000,))
            return idx

    def vote(self,idx,value):
        with closing(sqlite3.connect(self.path)) as db,db:
            return db.execute('UPDATE events SET vote=? WHERE id=?',(int(value),idx)).rowcount

    def save(self,kind,report):
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute('INSERT OR REPLACE INTO reports VALUES(?,?,?)',(kind,now(),json.dumps(report)))

    def snapshot(self):
        with closing(sqlite3.connect(self.path)) as db:
            events=[dict(id=i,ts=t,vote=v,**json.loads(p)) for i,t,p,v in db.execute(
                'SELECT * FROM events ORDER BY id DESC LIMIT 30')]
            reports={k:dict(ts=t,**json.loads(p)) for k,t,p in db.execute('SELECT * FROM reports')}
            total,voted,good=db.execute('SELECT count(*),count(vote),coalesce(sum(vote),0) FROM events').fetchone()
            return dict(events=events,reports=reports,total=total,voted=voted,good=good)

def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

