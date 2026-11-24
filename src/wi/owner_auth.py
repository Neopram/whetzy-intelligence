"""Owner bearer-token verification for loopback Mission Control.

The secret is provisioned by the operator through the host environment. It is never
stored in SQLite, returned by an API, or accepted in query strings.
"""
from __future__ import annotations
import hmac,os

def verify_owner_token(token:str)->dict:
    expected=os.environ.get("WI_OWNER_ACCESS_TOKEN","")
    if len(expected)<32 or not isinstance(token,str) or not hmac.compare_digest(token,expected):
        raise PermissionError("Owner session is not configured or token is invalid")
    return {"actor_id":os.environ.get("WI_OWNER_ID","owner"),"role":"OWNER","compartments":["GLOBAL"]}
