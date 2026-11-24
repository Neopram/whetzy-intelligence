"""Tests for allowlisted PDF retrieval and untrusted document parsing boundaries."""
import socket
import unittest
from urllib.parse import urlsplit

from wi.pdf_ingestion import SafePdfFetcher


class FakeResponse:
    def __init__(self, status=200, body=b"%PDF-1.7\nfixture", headers=None):
        self.status = status
        self.body = body
        self.headers = headers or {"Content-Type": "application/pdf", "Content-Length": str(len(body))}
    def getheader(self, name):
        return self.headers.get(name)
    def read(self, size=-1):
        return self.body[:size] if size >= 0 else self.body


class FakeConnection:
    def __init__(self, response):
        self.response = response
        self.closed = False
        self.request_args = None
    def request(self, method, target, headers):
        self.request_args = (method, target, headers)
    def getresponse(self):
        return self.response
    def close(self):
        self.closed = True


def public_resolver(host, port, type):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]


class PdfFetcherTests(unittest.TestCase):
    def test_retrieves_pdf_from_exact_approved_host_and_hashes_it(self):
        body = b"%PDF-1.7\nsafe fixture"
        connection = FakeConnection(FakeResponse(body=body))
        fetcher = SafePdfFetcher(approved_hosts={"docs.example.org"},
            resolver=public_resolver,
            connection_factory=lambda host, port, ip, timeout: connection)
        result = fetcher.fetch("https://docs.example.org/reports/guide.pdf")
        self.assertEqual(result.byte_count, len(body))
        self.assertEqual(result.final_url, "https://docs.example.org/reports/guide.pdf")
        self.assertEqual(len(result.sha256), 64)
        self.assertTrue(connection.closed)

    def test_rejects_unapproved_hosts_and_http(self):
        fetcher = SafePdfFetcher(approved_hosts=set(), resolver=public_resolver)
        with self.assertRaises(PermissionError):
            fetcher.fetch("https://docs.example.org/guide.pdf")
        approved = SafePdfFetcher(approved_hosts={"docs.example.org"}, resolver=public_resolver)
        with self.assertRaises(PermissionError):
            approved.fetch("http://docs.example.org/guide.pdf")

    def test_rejects_non_public_dns_targets(self):
        def private_resolver(host, port, type):
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.8", port))]
        fetcher = SafePdfFetcher(approved_hosts={"docs.example.org"}, resolver=private_resolver)
        with self.assertRaises(PermissionError):
            fetcher.fetch("https://docs.example.org/guide.pdf")

    def test_rejects_non_pdf_payload_and_oversized_documents(self):
        html = FakeConnection(FakeResponse(body=b"<html>not a pdf</html>",
            headers={"Content-Type": "application/pdf", "Content-Length": "20"}))
        fetcher = SafePdfFetcher(approved_hosts={"docs.example.org"}, resolver=public_resolver,
            connection_factory=lambda *args: html)
        with self.assertRaises(ValueError):
            fetcher.fetch("https://docs.example.org/guide.pdf")
        large = FakeConnection(FakeResponse(body=b"%PDF-" + b"x" * 2000))
        small_limit = SafePdfFetcher(approved_hosts={"docs.example.org"}, max_bytes=1024,
            resolver=public_resolver, connection_factory=lambda *args: large)
        with self.assertRaises(ValueError):
            small_limit.fetch("https://docs.example.org/large.pdf")

    def test_redirect_target_must_also_be_allowlisted(self):
        redirect = FakeConnection(FakeResponse(status=302, body=b"",
            headers={"Location": "https://evil.example/collect.pdf"}))
        fetcher = SafePdfFetcher(approved_hosts={"docs.example.org"}, resolver=public_resolver,
            connection_factory=lambda *args: redirect)
        with self.assertRaises(PermissionError):
            fetcher.fetch("https://docs.example.org/redirect.pdf")


if __name__ == "__main__":
    unittest.main()
