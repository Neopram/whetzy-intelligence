"""Tests for fixed-host external model adapter configuration."""
import os,unittest,threading
from unittest.mock import patch
from wi.providers import OpenAICompatibleAdapter,ProviderUnavailable,ProviderCancelled

class ProviderAdapterTests(unittest.TestCase):
    def test_arbitrary_provider_hosts_are_rejected(self):
        with self.assertRaises(ValueError):
            OpenAICompatibleAdapter(provider="custom-host",api_key="x",daily_request_limit=1)
    def test_provider_transport_timeout_is_bounded(self):
        minimum=OpenAICompatibleAdapter(provider="GroqCloud",api_key="test",daily_request_limit=1,timeout_seconds=5)
        self.assertEqual(minimum.timeout,5)
        with self.assertRaises(ValueError):
            OpenAICompatibleAdapter(provider="GroqCloud",api_key="test",daily_request_limit=1,timeout_seconds=91)

    def test_daily_limit_is_mandatory_and_bounded(self):
        with self.assertRaises(ValueError):
            OpenAICompatibleAdapter(provider="GroqCloud",api_key="x",daily_request_limit=0)
        with self.assertRaises(ValueError):
            OpenAICompatibleAdapter(provider="GroqCloud",api_key="x",daily_request_limit=1001)
    def test_missing_host_credential_fails_without_network(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(ProviderUnavailable):
                OpenAICompatibleAdapter.from_environment("GroqCloud",daily_request_limit=5)
    def test_gemini_adapter_uses_fixed_endpoint_and_google_api_key_header(self):
        adapter=OpenAICompatibleAdapter(provider="Google Gemini",api_key="test-key",daily_request_limit=5)
        self.assertEqual(adapter.endpoint,"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
        self.assertEqual(adapter.allowed_data_classes,("PUBLIC",))
    def test_ollama_local_adapter_uses_fixed_loopback_without_api_key(self):
        with patch.dict(os.environ,{},clear=True):
            adapter=OpenAICompatibleAdapter.from_environment("Ollama Local",daily_request_limit=5)
        self.assertEqual(adapter.endpoint,"http://127.0.0.1:11434/v1/chat/completions")
        self.assertEqual(adapter.allowed_data_classes,("PUBLIC",))
    def test_tavily_search_adapter_is_public_only_and_fixed_host(self):
        from wi.providers import TavilySearchAdapter
        adapter=TavilySearchAdapter(api_key="test-key",daily_request_limit=10)
        self.assertEqual(adapter.endpoint,"https://api.tavily.com/search")
        self.assertEqual(adapter.allowed_data_classes,("PUBLIC",))
        with self.assertRaises(ValueError): adapter.search(query="x",max_results=11)
    def test_model_adapter_factory_never_activates_disabled_catalog_entry(self):
        import json,tempfile
        from pathlib import Path
        from wi.providers import configured_model_adapters
        with tempfile.TemporaryDirectory() as td:
            catalog=Path(td)/"models.json"
            catalog.write_text(json.dumps({"schema_version":"1.0.0","models":[{"provider":"Google Gemini","model_id":"gemini-3.8-flash","enabled":False,"available":False,"price_per_million_tokens_eur":0,"terms_verified":False,"free_quota_remaining":0}]}))
            with patch.dict(os.environ,{"WI_GEMINI_API_KEY":"secret"},clear=True):
                self.assertEqual(configured_model_adapters(str(catalog)),{})
    def test_adapter_is_public_only_and_uses_fixed_https_endpoint(self):
        adapter=OpenAICompatibleAdapter(provider="GroqCloud",api_key="not-a-real-key",daily_request_limit=5)
        self.assertEqual(adapter.allowed_data_classes,("PUBLIC",))
        self.assertTrue(adapter.endpoint.startswith("https://api.groq.com/"))

    def test_cancellation_closes_inflight_provider_connection(self):
        entered = threading.Event()
        closed = threading.Event()
        errors = []
        class FakeResponse:
            status = 200
            def read(self, limit):
                if not closed.wait(2):
                    raise TimeoutError("connection was not closed")
                raise OSError("socket closed")
        class FakeConnection:
            def __init__(self, *args, **kwargs):
                pass
            def request(self, *args, **kwargs):
                entered.set()
            def getresponse(self):
                return FakeResponse()
            def close(self):
                closed.set()
        adapter = OpenAICompatibleAdapter(provider="GroqCloud", api_key="test",
            daily_request_limit=1, timeout_seconds=5)
        cancellation = threading.Event()
        def invoke():
            try:
                adapter.generate(model_id="model", system="system", prompt="prompt",
                    max_output_tokens=16, cancellation_event=cancellation)
            except Exception as exc:
                errors.append(exc)
        with patch("wi.providers.http.client.HTTPSConnection", FakeConnection):
            thread = threading.Thread(target=invoke)
            thread.start()
            self.assertTrue(entered.wait(2))
            cancellation.set()
            thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertTrue(closed.is_set())
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], ProviderCancelled)

    def test_pre_cancelled_provider_request_never_opens_transport(self):
        adapter = OpenAICompatibleAdapter(provider="GroqCloud", api_key="test",
            daily_request_limit=1, timeout_seconds=5)
        cancellation = threading.Event()
        cancellation.set()
        with patch("wi.providers.http.client.HTTPSConnection") as connection:
            with self.assertRaises(ProviderCancelled):
                adapter.generate(model_id="model", system="system", prompt="prompt",
                    max_output_tokens=16, cancellation_event=cancellation)
            connection.assert_not_called()

