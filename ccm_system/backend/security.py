"""Password and actor helpers."""
from __future__ import annotations
import hashlib, secrets
from datetime import timedelta
from fastapi import HTTPException
from .db import utc_now

def hash_password(password: str) -> str:
    salt=secrets.token_hex(16); digest=hashlib.sha256(f'{salt}:{password}'.encode()).hexdigest(); return f'sha256${salt}${digest}'
def verify_password(password: str, stored: str) -> bool:
    try: _,salt,digest=stored.split('$',2); return secrets.compare_digest(hashlib.sha256(f'{salt}:{password}'.encode()).hexdigest(),digest)
    except ValueError: return False
def create_session(conn, user_row) -> dict:
    token=secrets.token_urlsafe(32); now=utc_now(); expires=( __import__('datetime').datetime.now(__import__('datetime').timezone.utc)+timedelta(hours=12)).replace(microsecond=0).isoformat()
    conn.execute('INSERT INTO tbl_sessions VALUES(?,?,?,?,?,?,?)',(token,user_row['user_id'],user_row['role'],user_row['lifecycle_role'],user_row['branch_id'],now,expires)); conn.commit()
    return {'token':token,'expires_at':expires}
def resolve_actor(conn, authorization: str|None, x_user_id: str|None, x_role: str|None) -> dict:
    row=None
    if authorization and authorization.lower().startswith('bearer '):
        s=conn.execute('SELECT user_id FROM tbl_sessions WHERE token=? AND expires_at>?',(authorization[7:].strip(),utc_now())).fetchone()
        if s: row=conn.execute('SELECT * FROM tbl_users WHERE user_id=? AND status="active"',(s['user_id'],)).fetchone()
    elif x_user_id:
        row=conn.execute('SELECT * FROM tbl_users WHERE user_id=? AND status="active"',(x_user_id,)).fetchone()
    if not row or (x_role and x_role != row['role']): raise HTTPException(401,'Authentication required')
    return {k:row[k] for k in ('user_id','username','full_name','role','lifecycle_role','branch_id')}
def require_roles(actor: dict, allowed: set[str]) -> None:
    if actor.get('role') not in allowed: raise HTTPException(403,'Role not permitted')
def enforce_lifecycle_owner(actor: dict, required_owner: str, maker_id: str|None=None) -> None:
    if actor.get('lifecycle_role') != required_owner or (required_owner=='checker' and maker_id and actor.get('user_id')==maker_id): raise HTTPException(403,'Lifecycle owner check failed')
