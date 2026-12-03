"""Explicit static-token reference auth. Supply distinct secrets via deployment configuration."""
import json,os,hmac
from dataclasses import dataclass
from fastapi import HTTPException, Request
from .models import ID
from pydantic import TypeAdapter
@dataclass(frozen=True)
class Principal:
    tenant:str; actor:str; role:str

def load_tokens(raw=None):
    data=json.loads(raw if raw is not None else os.environ['CREATIVEGRAPH_TOKENS']); result=[]; seen=set()
    if not isinstance(data,list) or not data: raise ValueError('nonempty token configuration required')
    for item in data:
        token=item['token']; tenant=TypeAdapter(ID).validate_python(item['tenant']); actor=TypeAdapter(ID).validate_python(item['actor']); role=item['role']
        if not isinstance(token,str) or len(token)<32 or token in seen or role not in ('analyst','reviewer','admin','viewer'):raise ValueError('invalid token or role configuration')
        seen.add(token); result.append((token,Principal(tenant,actor,role)))
    return result

def authenticate(request:Request):
    header=request.headers.get('authorization',''); token=header[7:] if header.startswith('Bearer ') else ''
    principal=None
    for secret,p in request.app.state.tokens:
        if hmac.compare_digest(secret.encode(),token.encode()):principal=p
    if principal is None:raise HTTPException(401,'valid bearer token required',headers={'WWW-Authenticate':'Bearer'})
    return principal

def require(p,*roles):
    if p.role not in roles:raise HTTPException(403,'insufficient role')
