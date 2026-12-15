"""Optional, bounded OpenAI-compatible HTTPS adapters. No keys are bundled."""
from __future__ import annotations
import json,os,threading,time,http.client,ssl,socket
from urllib.parse import urlsplit
from urllib.error import HTTPError,URLError
from urllib.request import Request,build_opener,HTTPRedirectHandler

_ENDPOINTS={
    "GroqCloud":("https://api.groq.com/openai/v1/chat/completions","WI_GROQ_API_KEY"),
    "OpenRouter":("https://openrouter.ai/api/v1/chat/completions","WI_OPENROUTER_API_KEY"),
    "OpenRouter / NVIDIA":("https://openrouter.ai/api/v1/chat/completions","WI_OPENROUTER_API_KEY"),
    "Google Gemini":("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions","WI_GEMINI_API_KEY"),
    "Ollama Local":("http://127.0.0.1:11434/v1/chat/completions","WI_OLLAMA_API_KEY"),
}

class ProviderUnavailable(RuntimeError): pass
class ProviderCancelled(ProviderUnavailable): pass

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise ProviderUnavailable("Provider redirects are prohibited")

class OpenAICompatibleAdapter:
    """Fixed-host HTTPS chat-completions adapter restricted to PUBLIC data by default."""
    allowed_data_classes=("PUBLIC",)
    supports_cancellation_event = True
    def __init__(self,*,provider:str,api_key:str,daily_request_limit:int,timeout_seconds:int=45):
        if provider not in _ENDPOINTS: raise ValueError("Provider is not in the fixed endpoint registry")
        if provider == "Ollama Local" and not api_key: api_key = "local-no-auth"
        if not api_key or len(api_key)>4096: raise ValueError("Provider credential is missing or invalid")
        if isinstance(daily_request_limit,bool) or not isinstance(daily_request_limit,int) or not 1<=daily_request_limit<=1000:
            raise ValueError("Daily request limit must be between 1 and 1000")
        if not 5<=timeout_seconds<=90: raise ValueError("Timeout must be 5–90 seconds")
        self.provider=provider; self.endpoint=_ENDPOINTS[provider][0]; self.api_key=api_key
        self.daily_request_limit=daily_request_limit; self.timeout=timeout_seconds
    @classmethod
    def from_environment(cls,provider:str,*,daily_request_limit:int,timeout_seconds:int=45):
        if provider not in _ENDPOINTS: raise ValueError("Provider is not in the fixed endpoint registry")
        key=os.environ.get(_ENDPOINTS[provider][1],"")
        if not key and provider != "Ollama Local": raise ProviderUnavailable("Provider credential is not configured in the host environment")
        return cls(provider=provider,api_key=key,daily_request_limit=daily_request_limit,timeout_seconds=timeout_seconds)
    def _generate_cancellable(self,*,request_body:bytes,headers:dict,cancellation_event)->bytes:
        # A pre-cancelled request must not even instantiate a transport. This keeps
        # cancellation side-effect-free and prevents DNS/socket setup after shutdown.
        if cancellation_event is not None and cancellation_event.is_set():
            raise ProviderCancelled("Provider request cancelled before transport start")
        parsed=urlsplit(self.endpoint)
        if parsed.scheme not in {"http","https"} or not parsed.hostname:
            raise ProviderUnavailable("Provider endpoint is not a valid fixed transport target")
        if parsed.scheme=="https":
            connection=http.client.HTTPSConnection(parsed.hostname,parsed.port or 443,
                timeout=self.timeout,context=ssl.create_default_context())
        else:
            connection=http.client.HTTPConnection(parsed.hostname,parsed.port or 80,
                timeout=self.timeout)
        stop_watcher=threading.Event()
        cancelled=threading.Event()
        watcher=None
        if cancellation_event is not None:
            if cancellation_event.is_set():
                connection.close()
                raise ProviderCancelled("Provider request cancelled before transport start")
            def watch_cancellation():
                while not stop_watcher.wait(0.05):
                    if cancellation_event.is_set():
                        cancelled.set()
                        active_socket=getattr(connection,"sock",None)
                        if active_socket is not None:
                            try:active_socket.shutdown(socket.SHUT_RDWR)
                            except OSError:pass
                        connection.close()
                        return
            watcher=threading.Thread(target=watch_cancellation,
                name="wi-provider-cancellation",daemon=True)
            watcher.start()
        try:
            connection.request("POST",parsed.path or "/",body=request_body,headers=headers)
            if cancelled.is_set() or (cancellation_event is not None and cancellation_event.is_set()):
                raise ProviderCancelled("Provider request was cancelled before response read")
            response=connection.getresponse()
            if 300<=response.status<400:
                raise ProviderUnavailable("Provider redirects are prohibited")
            if response.status!=200:
                raise ProviderUnavailable("Provider returned non-success status")
            raw=response.read(1_000_001)
            if cancelled.is_set() or (cancellation_event is not None and cancellation_event.is_set()):
                raise ProviderCancelled("Provider request was cancelled during transport")
            return raw
        except ProviderUnavailable:
            raise
        except (OSError,TimeoutError,http.client.HTTPException) as exc:
            if cancelled.is_set() or (cancellation_event is not None and cancellation_event.is_set()):
                raise ProviderCancelled("Provider transport was closed after cancellation") from exc
            raise ProviderUnavailable("Provider request failed or timed out") from exc
        finally:
            stop_watcher.set()
            connection.close()
            if watcher is not None and watcher is not threading.current_thread():
                watcher.join(timeout=1.0)

    def generate(self,*,model_id:str,system:str,prompt:str,max_output_tokens:int,
                 cancellation_event=None)->dict:
        if not model_id or len(model_id)>200 or not prompt or len(prompt)>24000: raise ValueError("Invalid model request")
        if not 1<=max_output_tokens<=4096: raise ValueError("Output token limit must be 1–4096")
        body=json.dumps({"model":model_id,"messages":[{"role":"system","content":system},
            {"role":"user","content":prompt}],"max_tokens":max_output_tokens,"stream":False}).encode()
        auth_header = {} if self.provider == "Ollama Local" else ({"x-goog-api-key": self.api_key} if self.provider == "Google Gemini" else {"Authorization": "Bearer " + self.api_key})
        headers=auth_header | {"Content-Type":"application/json","Accept":"application/json"}
        request=Request(self.endpoint,data=body,headers=headers,method="POST")
        if cancellation_event is not None:
            raw=self._generate_cancellable(request_body=body,headers=headers,
                cancellation_event=cancellation_event)
        else:
            try:
                opener=build_opener(_NoRedirect)
                with opener.open(request,timeout=self.timeout) as response:
                    if response.status!=200: raise ProviderUnavailable("Provider returned non-success status")
                    raw=response.read(1_000_001)
            except HTTPError as exc:
                raise ProviderUnavailable("Provider request rejected with HTTP "+str(exc.code)) from exc
            except (URLError,TimeoutError) as exc:
                raise ProviderUnavailable("Provider request failed or timed out") from exc
        if len(raw)>1_000_000: raise ProviderUnavailable("Provider response exceeded 1 MB")
        try: data=json.loads(raw)
        except (UnicodeDecodeError,json.JSONDecodeError) as exc: raise ProviderUnavailable("Provider returned invalid JSON") from exc
        try: text=data["choices"][0]["message"]["content"]
        except (KeyError,IndexError,TypeError) as exc: raise ProviderUnavailable("Provider response has no message content") from exc
        if not isinstance(text,str) or not text.strip(): raise ProviderUnavailable("Provider returned empty content")
        return {"text":text,"citations":[],"provider_request_id":str(data.get("id",""))[:128]}


class TavilySearchAdapter:
    """Fixed-host, bounded public-web search adapter. Search queries are public data only."""
    endpoint="https://api.tavily.com/search"
    allowed_data_classes=("PUBLIC",)
    def __init__(self,*,api_key:str,daily_request_limit:int=30,timeout_seconds:int=20):
        if not api_key or len(api_key)>4096: raise ValueError("Tavily API key is missing or invalid")
        if isinstance(daily_request_limit,bool) or not isinstance(daily_request_limit,int) or not 1<=daily_request_limit<=100:
            raise ValueError("Daily Tavily request limit must be between 1 and 100")
        if not 5<=timeout_seconds<=30: raise ValueError("Timeout must be 5–30 seconds")
        self.api_key=api_key;self.daily_request_limit=daily_request_limit;self.timeout=timeout_seconds
        self._usage_day=time.strftime("%Y-%m-%d",time.gmtime());self._requests_today=0;self._usage_lock=threading.Lock()
    @classmethod
    def from_environment(cls,*,daily_request_limit:int=30,timeout_seconds:int=20):
        key=os.environ.get("WI_TAVILY_API_KEY","")
        if not key: raise ProviderUnavailable("Tavily credential is not configured in the host environment")
        return cls(api_key=key,daily_request_limit=daily_request_limit,timeout_seconds=timeout_seconds)
    def search(self,*,query:str,max_results:int=5)->dict:
        if not isinstance(query,str) or not query.strip() or len(query)>1000: raise ValueError("Search query must be 1–1000 characters")
        if isinstance(max_results,bool) or not isinstance(max_results,int) or not 1<=max_results<=10:
            raise ValueError("max_results must be between 1 and 10")
        with self._usage_lock:
            today=time.strftime("%Y-%m-%d",time.gmtime())
            if today!=self._usage_day:self._usage_day=today;self._requests_today=0
            if self._requests_today>=self.daily_request_limit:raise ProviderUnavailable("Local Tavily daily request limit exhausted")
            self._requests_today+=1
        payload=json.dumps({"api_key":self.api_key,"query":query.strip(),"search_depth":"basic",
            "max_results":max_results,"include_answer":False,"include_raw_content":False,
            "include_images":False}).encode()
        request=Request(self.endpoint,data=payload,headers={"Content-Type":"application/json",
            "Accept":"application/json","User-Agent":"WI-PublicResearch/0.1"},method="POST")
        try:
            with build_opener(_NoRedirect).open(request,timeout=self.timeout) as response:
                raw=response.read(1_000_001)
        except HTTPError as exc:
            raise ProviderUnavailable("Tavily rejected the search request with HTTP "+str(exc.code)) from exc
        except (URLError,TimeoutError) as exc:
            raise ProviderUnavailable("Tavily search failed or timed out") from exc
        if len(raw)>1_000_000: raise ProviderUnavailable("Tavily response exceeded 1 MB")
        try:data=json.loads(raw)
        except (UnicodeDecodeError,json.JSONDecodeError) as exc:raise ProviderUnavailable("Tavily returned invalid JSON") from exc
        rows=data.get("results",[])
        if not isinstance(rows,list):raise ProviderUnavailable("Tavily response has invalid result structure")
        results=[]
        for item in rows[:max_results]:
            if not isinstance(item,dict):continue
            results.append({"title":str(item.get("title",""))[:500],"url":str(item.get("url",""))[:2000],
                "snippet":str(item.get("content",""))[:4000],"score":item.get("score"),
                "published_date":item.get("published_date")})
        return {"query":query.strip(),"results":results,"answer":None,
            "usage_credits":data.get("usage",{}).get("credits"),"data_class":"PUBLIC"}


def configured_model_adapters(catalog_path:str,*,default_daily_limit:int=30)->dict[str,OpenAICompatibleAdapter]:
    """Construct only adapters whose model catalog entries are explicitly enabled and available."""
    catalog=json.loads(open(catalog_path,encoding="utf-8").read())
    if catalog.get("schema_version")!="1.0.0" or not isinstance(catalog.get("models"),list):
        raise ValueError("Unsupported provider model catalog")
    adapters={}
    for item in catalog["models"]:
        provider=item.get("provider")
        if item.get("enabled") is not True or item.get("available") is not True or provider in adapters:
            continue
        if item.get("price_per_million_tokens_eur")!=0 or item.get("terms_verified") is not True:
            continue
        quota=item.get("free_quota_remaining",0)
        if not isinstance(quota,int) or quota<=0:continue
        daily=item.get("free_daily_limit") or default_daily_limit
        try:adapters[provider]=OpenAICompatibleAdapter.from_environment(provider,daily_request_limit=min(int(daily),1000))
        except ProviderUnavailable:continue
    return adapters

class TavilyResearchTool:
    """Policy-compatible public-only search tool for AgentRuntime ToolDefinition registration."""
    resource="public_web_research"
    operation="search"
    risk="R1"
    compartment="KNOWLEDGE-SOURCE"
    allowed_data_classes=("PUBLIC",)
    def __init__(self,*,daily_request_limit:int=30):
        self.adapter=TavilySearchAdapter.from_environment(daily_request_limit=daily_request_limit)
    def execute(self,*,input:dict)->dict:
        if not isinstance(input,dict) or input.get("data_class","PUBLIC")!="PUBLIC":
            raise PermissionError("Tavily research tool accepts PUBLIC data only")
        return self.adapter.search(query=input.get("query",""),max_results=input.get("max_results",5))
