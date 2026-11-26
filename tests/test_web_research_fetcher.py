"""Tests for default-deny allowlisted research fetching."""
import unittest
from unittest.mock import patch
from wi.web_research_fetcher import AllowlistedResearchFetcher,FetchDenied

class WebResearchFetcherTests(unittest.TestCase):
 def test_empty_allowlist_denies_every_external_host(self):
  fetcher=AllowlistedResearchFetcher({})
  with self.assertRaises(FetchDenied):fetcher.fetch("https://example.com/")
 def test_domain_requires_terms_robots_and_license_review(self):
  with self.assertRaises(FetchDenied):
   AllowlistedResearchFetcher({"example.com":{"terms_reviewed":True}})
 def test_non_https_and_nonstandard_ports_are_rejected(self):
  policy={"example.com":{"terms_reviewed":True,"robots_reviewed":True,"license_reviewed":True}}
  fetcher=AllowlistedResearchFetcher(policy)
  with self.assertRaises(FetchDenied):fetcher.fetch("http://example.com/")
  with self.assertRaises(FetchDenied):fetcher.fetch("https://example.com:8443/")
 def test_path_scope_is_enforced_before_dns_or_network(self):
  policy={"example.com":{"terms_reviewed":True,"robots_reviewed":True,"license_reviewed":True,"allowed_paths":["/research/"]}}
  fetcher=AllowlistedResearchFetcher(policy)
  with self.assertRaises(FetchDenied):fetcher.fetch("https://example.com/admin")
