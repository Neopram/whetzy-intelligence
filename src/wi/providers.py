"""Optional, bounded OpenAI-compatible HTTPS adapters. No keys are bundled."""
from __future__ import annotations
import json,os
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

class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise ProviderUnavailable("Provider redirects are prohibited")

class OpenAICompatibleAdapter:
    """Fixed-host HTTPS chat-completions adapter restricted to PUBLIC data by default."""
    allowed_data_classes=("PUBLIC",)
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
    def generate(self,*,model_id:str,system:str,prompt:str,max_output_tokens:int)->dict:
        if not model_id or len(model_id)>200 or not prompt or len(prompt)>24000: raise ValueError("Invalid model request")
        if not 1<=max_output_tokens<=4096: raise ValueError("Output token limit must be 1–4096")
        body=json.dumps({"model":model_id,"messages":[{"role":"system","content":system},
            {"role":"user","content":prompt}],"max_tokens":max_output_tokens,"stream":False}).encode()
        auth_header = {} if self.provider == "Ollama Local" else ({"x-goog-api-key": self.api_key} if self.provider == "Google Gemini" else {"Authorization": "Bearer " + self.api_key})
        request=Request(self.endpoint,data=body,headers=auth_header | {
            "Content-Type":"application/json","Accept":"application/json"},method="POST")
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
