"""Tests for fixed-host external model adapter configuration."""
import os,unittest
from unittest.mock import patch
from wi.providers import OpenAICompatibleAdapter,ProviderUnavailable

class ProviderAdapterTests(unittest.TestCase):
    def test_arbitrary_provider_hosts_are_rejected(self):
        with self.assertRaises(ValueError):
            OpenAICompatibleAdapter(provider="custom-host",api_key="x",daily_request_limit=1)
    def test_daily_limit_is_mandatory_and_bounded(self):
        with self.assertRaises(ValueError):
            OpenAICompatibleAdapter(provider="GroqCloud",api_key="x",daily_request_limit=0)
        with self.assertRaises(ValueError):
            OpenAICompatibleAdapter(provider="GroqCloud",api_key="x",daily_request_limit=1001)
    def test_missing_host_credential_fails_without_network(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(ProviderUnavailable):
                OpenAICompatibleAdapter.from_environment("GroqCloud",daily_request_limit=5)
    def test_adapter_is_public_only_and_uses_fixed_https_endpoint(self):
        adapter=OpenAICompatibleAdapter(provider="GroqCloud",api_key="not-a-real-key",daily_request_limit=5)
        self.assertEqual(adapter.allowed_data_classes,("PUBLIC",))
        self.assertTrue(adapter.endpoint.startswith("https://api.groq.com/"))
