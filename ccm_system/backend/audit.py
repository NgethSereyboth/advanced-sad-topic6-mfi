"""Tamper-evident audit log."""
import hashlib, json
from .db import utc_now
def append_audit(conn, event_type: str, entity_type: str, entity_id: str, actor: dict, payload: dict) -> dict:
    prev=conn.execute('SELECT entry_hash FROM tbl_audit_logs ORDER BY log_id DESC LIMIT 1').fetchone(); prev_hash=prev['entry_hash'] if prev else ''
    created=utc_now(); data={'event_type':event_type,'entity_type':entity_type,'entity_id':entity_id,'actor_id':actor.get('user_id'),'actor_role':actor.get('role'),'branch_id':actor.get('branch_id'),'payload_json':json.dumps(payload,sort_keys=True,separators=(',',':')),'prev_hash':prev_hash,'created_at':created}
    digest=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    cur=conn.execute('INSERT INTO tbl_audit_logs(event_type,entity_type,entity_id,actor_id,actor_role,branch_id,payload_json,prev_hash,entry_hash,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(event_type,entity_type,entity_id,actor.get('user_id'),actor.get('role'),actor.get('branch_id'),data['payload_json'],prev_hash,digest,created)); conn.commit(); return {'log_id':cur.lastrowid,'entry_hash':digest}
def verify_hash_chain(conn) -> dict:
    prev=''; rows=conn.execute('SELECT * FROM tbl_audit_logs ORDER BY log_id').fetchall()
    for row in rows:
        data={k:row[k] for k in ('event_type','entity_type','entity_id','actor_id','actor_role','branch_id','payload_json','prev_hash','created_at')}
        digest=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if row['prev_hash']!=prev or row['entry_hash']!=digest: return {'valid':False,'total_entries':len(rows),'broken_at_log_id':row['log_id'],'message':'Hash chain verification failed'}
        prev=row['entry_hash']
    return {'valid':True,'total_entries':len(rows),'broken_at_log_id':None,'message':'Hash chain valid'}
