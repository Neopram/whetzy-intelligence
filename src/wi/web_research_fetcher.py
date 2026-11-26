"""Allowlisted, DNS-pinned HTTPS research fetcher. Disabled unless Owner configures domain policy."""
from __future__ import annotations
import hashlib,http.client,ipaddress,json,socket,ssl
from datetime import datetime,timezone
from urllib.parse import urljoin,urlsplit
from dataclasses import dataclass

class FetchDenied(PermissionError): pass
class FetchFailed(RuntimeError): pass

@dataclass(frozen=True)
class FetchResult:
    requested_url:str
    final_url:str
    status:int
    content_type:str
    body:bytes
    sha256:str
    fetched_at:str

def _public_addresses(host:str,port:int=443)->list[str]:
    try: records=socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
    except OSError as exc: raise FetchFailed("DNS resolution failed") from exc
    addresses=sorted({record[4][0].split("%",1)[0] for record in records})
    if not addresses: raise FetchDenied("Host has no address records")
    for value in addresses:
        ip=ipaddress.ip_address(value)
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            raise FetchDenied("DNS answer includes a non-public address")
    return addresses

class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self,host:str,pinned_ip:str,*,timeout:int,context):
        super().__init__(host,443,timeout=timeout,context=context)
        self.pinned_ip=pinned_ip
    def connect(self):
        raw=socket.create_connection((self.pinned_ip,443),self.timeout)
        self.sock=self._context.wrap_socket(raw,server_hostname=self.host)

class AllowlistedResearchFetcher:
    """Fetch only exact pre-approved domains with public-IP pinning and no redirects by default."""
    def __init__(self,domain_policy:dict[str,dict],*,max_bytes:int=2_000_000,timeout_seconds:int=15,max_redirects:int=2):
        if not isinstance(domain_policy,dict):raise ValueError("Domain policy must be an object")
        if not 1024<=max_bytes<=5_000_000 or not 3<=timeout_seconds<=30 or not 0<=max_redirects<=3:
            raise ValueError("Fetcher limits outside safe bounds")
        self.policy={}
        for host,policy in domain_policy.items():
            normalized=host.lower().rstrip(".")
            if not normalized or "/" in normalized or ":" in normalized or not isinstance(policy,dict):raise ValueError("Invalid exact hostname policy")
            required=("terms_reviewed","robots_reviewed","license_reviewed")
            if any(policy.get(k) is not True for k in required):raise FetchDenied("Domain terms, robots and license review must be complete")
            self.policy[normalized]=policy
        self.max_bytes=max_bytes;self.timeout=timeout_seconds;self.max_redirects=max_redirects
        self.context=ssl.create_default_context()

    def fetch(self,url:str)->FetchResult:
        requested=url
        for redirect in range(self.max_redirects+1):
            parsed=urlsplit(url);host=(parsed.hostname or "").lower().rstrip(".")
            if parsed.scheme!="https" or not host or parsed.username or parsed.password or parsed.port not in (None,443):
                raise FetchDenied("Only credential-free HTTPS URLs on port 443 are accepted")
            policy=self.policy.get(host)
            if policy is None:raise FetchDenied("Hostname is not on the Owner-reviewed allowlist")
            path=parsed.path or "/"
            allowed_paths=policy.get("allowed_paths",[])
            if allowed_paths and not any(path.startswith(p) for p in allowed_paths):
                raise FetchDenied("URL path is outside the reviewed path allowlist")
            addresses=_public_addresses(host)
            connection=_PinnedHTTPSConnection(host,addresses[0],timeout=self.timeout,context=self.context)
            target=path+("?"+parsed.query if parsed.query else "")
            try:
                connection.request("GET",target,headers={"Host":host,"User-Agent":"WI-ResearchFetcher/0.1",
                    "Accept":"text/html,text/plain,application/pdf","Accept-Encoding":"identity","Connection":"close"})
                response=connection.getresponse()
                if response.status in (301,302,303,307,308):
                    location=response.getheader("Location")
                    if not location or redirect>=self.max_redirects:raise FetchDenied("Redirect missing or redirect limit reached")
                    url=urljoin(url,location);continue
                if response.status!=200:raise FetchFailed("Source returned HTTP "+str(response.status))
                ctype=(response.getheader("Content-Type") or "").split(";",1)[0].strip().lower()
                if ctype not in {"text/html","text/plain","application/pdf"}:raise FetchDenied("Unsupported research content type")
                length=response.getheader("Content-Length")
                if length and int(length)>self.max_bytes:raise FetchDenied("Source exceeds configured response limit")
                chunks=[];total=0
                while True:
                    chunk=response.read(min(65536,self.max_bytes+1-total))
                    if not chunk:break
                    total+=len(chunk)
                    if total>self.max_bytes:raise FetchDenied("Source exceeds configured response limit")
                    chunks.append(chunk)
                body=b"".join(chunks)
                return FetchResult(requested,url,response.status,ctype,body,hashlib.sha256(body).hexdigest(),
                    datetime.now(timezone.utc).isoformat())
            except (OSError,http.client.HTTPException,ssl.SSLError) as exc:
                raise FetchFailed("HTTPS research fetch failed") from exc
            finally:
                connection.close()
        raise FetchDenied("Redirect limit reached")
