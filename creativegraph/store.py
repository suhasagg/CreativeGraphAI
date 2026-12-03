"""Tenant-scoped durable SQLite storage, atomic optimistic writes and approvals."""
import sqlite3, uuid, hmac
from contextlib import contextmanager
from datetime import datetime,timezone,date
from .engine import canonical,digest
from .models import Graph,Snapshot

def now(): return datetime.now(timezone.utc).isoformat()
class Conflict(Exception): pass
class Missing(Exception): pass
class Forbidden(Exception): pass

class Store:
    def __init__(self,path):
        self.path=str(path)
        with self.tx() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS graphs(tenant TEXT,version INTEGER,created TEXT,digest TEXT,body TEXT,PRIMARY KEY(tenant,version));
            CREATE TABLE IF NOT EXISTS runs(tenant TEXT,id TEXT,idem TEXT,request_hash TEXT,actor TEXT,version INTEGER,graph_digest TEXT,result_digest TEXT,body TEXT,status TEXT,created TEXT,PRIMARY KEY(tenant,id),UNIQUE(tenant,idem));
            CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY AUTOINCREMENT,tenant TEXT,actor TEXT,event TEXT,ref TEXT,detail TEXT,created TEXT);
            CREATE TABLE IF NOT EXISTS outbox(tenant TEXT,id TEXT,run_id TEXT,body TEXT,created TEXT,PRIMARY KEY(tenant,id),UNIQUE(tenant,run_id));
            CREATE TABLE IF NOT EXISTS media(tenant TEXT,digest TEXT,body BLOB,metadata TEXT,PRIMARY KEY(tenant,digest));''')
    @contextmanager
    def tx(self,write=False):
        c=sqlite3.connect(self.path,timeout=15); c.row_factory=sqlite3.Row
        try:
            c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA busy_timeout=15000'); c.execute('PRAGMA foreign_keys=ON')
            if write: c.execute('BEGIN IMMEDIATE')
            yield c; c.commit()
        except BaseException: c.rollback(); raise
        finally: c.close()
    @staticmethod
    def audit(c,t,a,event,ref,detail): c.execute('INSERT INTO audit(tenant,actor,event,ref,detail,created) VALUES(?,?,?,?,?,?)',(t,a,event,ref,canonical(detail),now()))
    def graph(self,t,version=None,c=None):
        import json
        if c is None:
            with self.tx() as con: return self.graph(t,version,con)
        r=c.execute('SELECT * FROM graphs WHERE tenant=? ORDER BY version DESC LIMIT 1',(t,)).fetchone() if version is None else c.execute('SELECT * FROM graphs WHERE tenant=? AND version=?',(t,version)).fetchone()
        if not r: raise Missing('graph snapshot not found')
        body=json.loads(r['body'])
        if not hmac.compare_digest(digest(body),r['digest']): raise Conflict('snapshot integrity check failed')
        return Snapshot(version=r['version'],created_at=r['created'],digest=r['digest'],graph=Graph.model_validate(body))
    def put_graph(self,t,a,expected,g):
        with self.tx(True) as c:
            version=c.execute('SELECT COALESCE(MAX(version),0) FROM graphs WHERE tenant=?',(t,)).fetchone()[0]
            if version!=expected: raise Conflict('graph version changed')
            for asset in g.assets:
                if asset.media_digest and not c.execute('SELECT 1 FROM media WHERE tenant=? AND digest=?',(t,asset.media_digest)).fetchone(): raise Conflict('media digest not found in tenant')
            body=g.model_dump(mode='json'); d=digest(body); created=now()
            c.execute('INSERT INTO graphs VALUES(?,?,?,?,?)',(t,version+1,created,d,canonical(body)))
            self.audit(c,t,a,'graph.updated',str(version+1),{'digest':d})
            return Snapshot(version=version+1,created_at=created,digest=d,graph=g)
    @staticmethod
    def render(r):
        import json
        body=json.loads(r['body'])
        if not hmac.compare_digest(digest(body),r['result_digest']): raise Conflict('run integrity check failed')
        return {'id':r['id'],'actor':r['actor'],'graph_version':r['version'],'graph_digest':r['graph_digest'],'digest':r['result_digest'],'result':body,'status':r['status'],'created_at':r['created']}
    def by_key(self,t,a,idem,request_hash):
        with self.tx() as c:
            r=c.execute('SELECT * FROM runs WHERE tenant=? AND idem=?',(t,idem)).fetchone()
            if not r:return None
            if r['actor']!=a or r['request_hash']!=request_hash: raise Conflict('idempotency key already used')
            return self.render(r)
    def save_run(self,t,a,idem,request_hash,snap,result):
        with self.tx(True) as c:
            existing=c.execute('SELECT * FROM runs WHERE tenant=? AND idem=?',(t,idem)).fetchone()
            if existing:
                if existing['actor']!=a or existing['request_hash']!=request_hash: raise Conflict('idempotency key already used')
                return self.render(existing)
            rid=uuid.uuid4().hex; d=digest(result); status='pending_review' if result['policy']['eligible_for_review'] else 'analysis_only'
            c.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?,?,?)',(t,rid,idem,request_hash,a,snap.version,snap.digest,d,canonical(result),status,now()))
            self.audit(c,t,a,'run.created',rid,{'status':status,'digest':d})
            return self.render(c.execute('SELECT * FROM runs WHERE tenant=? AND id=?',(t,rid)).fetchone())
    def get_run(self,t,rid):
        with self.tx() as c:
            r=c.execute('SELECT * FROM runs WHERE tenant=? AND id=?',(t,rid)).fetchone()
            if not r:raise Missing('run not found')
            return self.render(r)
    def approve(self,t,a,rid,approval):
        with self.tx(True) as c:
            r=c.execute('SELECT * FROM runs WHERE tenant=? AND id=?',(t,rid)).fetchone()
            if not r:raise Missing('run not found')
            run=self.render(r)
            if a==r['actor']:raise Forbidden('independent reviewer required')
            if r['status']!='pending_review' or not hmac.compare_digest(r['result_digest'],approval.expected_digest):raise Conflict('review is stale or not eligible')
            if approval.decision=='approve':
                snap=self.graph(t,c=c)
                if snap.version!=r['version'] or snap.digest!=r['graph_digest']:raise Conflict('graph changed; rerun scenario')
                if run['result']['scenario']['as_of']!=date.today().isoformat():raise Conflict('review date expired; rerun scenario')
                if not run['result']['policy']['eligible_for_review']:raise Forbidden('policy denied')
                oid=uuid.uuid4().hex; body={'type':'manual_asset_replacement','scenario':run['result']['scenario'],'campaigns':run['result']['impact']['campaigns'],'graph_digest':snap.digest,'run_digest':run['digest'],'reviewed_by':a,'reason':approval.reason,'status':'queued_for_manual_execution'}
                c.execute('INSERT INTO outbox VALUES(?,?,?,?,?)',(t,oid,rid,canonical(body),now()))
            status='approved' if approval.decision=='approve' else 'rejected'
            c.execute('UPDATE runs SET status=? WHERE tenant=? AND id=?',(status,t,rid)); self.audit(c,t,a,'run.'+status,rid,{'reason':approval.reason,'digest':run['digest']})
            return {'id':rid,'status':status}
    def list_rows(self,t,kind):
        import json
        query={'audit':'SELECT seq,actor,event,ref,detail,created FROM audit WHERE tenant=? ORDER BY seq DESC LIMIT 200','outbox':'SELECT id,run_id,body,created FROM outbox WHERE tenant=? ORDER BY created DESC LIMIT 200','runs':'SELECT id,actor,version,result_digest,status,created FROM runs WHERE tenant=? ORDER BY created DESC LIMIT 200'}[kind]
        with self.tx() as c:
            rows=[dict(r) for r in c.execute(query,(t,))]
        for r in rows:
            for k in ('body','detail'):
                if k in r:r[k]=json.loads(r[k])
        return rows
    def save_media(self,t,a,data,meta):
        with self.tx(True) as c:
            c.execute('INSERT OR IGNORE INTO media VALUES(?,?,?,?)',(t,meta['digest'],data,canonical(meta)))
            self.audit(c,t,a,'media.ingested',meta['digest'],{'bytes':len(data)})
        return meta
    def get_media(self,t,d):
        import json
        with self.tx() as c:
            row=c.execute('SELECT body,metadata FROM media WHERE tenant=? AND digest=?',(t,d)).fetchone()
            if not row:raise Missing('media not found')
            return row['body'],json.loads(row['metadata'])
