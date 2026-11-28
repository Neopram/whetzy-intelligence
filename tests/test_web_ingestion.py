"""Tests for the allowlisted, DNS-pinned web fetch adapter."""
import socket
import unittest

from wi.web_ingestion import SafeWebFetcher


class Response:
    def __init__(self, status=200, body=b"<html>safe</html>", headers=None):
        self.status=status
        self.body=body
        self.headers=headers or {"Content-Type":"text/html","Content-Length":str(len(body))}
    def getheader(self,name): return self.headers.get(name)
    def read(self,size=-1): return self.body[:size] if size>=0 else self.body


class Connection:
    def __init__(self,response): self.response=response; self.closed=False
    def request(self,*args,**kwargs): self.request_args=(args,kwargs)
    def getresponse(self): return self.response
    def close(self): self.closed=True


def public_resolver(host,port,type):
    return [(socket.AF_INET,socket.SOCK_STREAM,6,"",("93.184.216.34",port))]


class SafeWebFetcherTests(unittest.TestCase):
    def test_fetches_approved_https_and_hashes_content(self):
        connection=Connection(Response())
        fetcher=SafeWebFetcher(approved_hosts={"docs.example.org"},resolver=public_resolver,
            connection_factory=lambda *args: connection)
        page=fetcher.fetch("https://docs.example.org/article")
        self.assertEqual(page.byte_count,len(b"<html>safe</html>"))
        self.assertEqual(len(page.sha256),64)
        self.assertTrue(connection.closed)

    def test_rejects_unapproved_and_non_https(self):
        fetcher=SafeWebFetcher(approved_hosts=set(),resolver=public_resolver)
        with self.assertRaises(PermissionError): fetcher.fetch("https://evil.example/x")
        fetcher=SafeWebFetcher(approved_hosts={"docs.example.org"},resolver=public_resolver)
        with self.assertRaises(PermissionError): fetcher.fetch("http://docs.example.org/x")

    def test_rejects_private_dns_and_unsupported_content(self):
        def private(host,port,type):
            return [(socket.AF_INET,socket.SOCK_STREAM,6,"",("127.0.0.1",port))]
        fetcher=SafeWebFetcher(approved_hosts={"docs.example.org"},resolver=private)
        with self.assertRaises(PermissionError): fetcher.fetch("https://docs.example.org/x")
        bad=Connection(Response(headers={"Content-Type":"application/octet-stream"}))
        fetcher=SafeWebFetcher(approved_hosts={"docs.example.org"},resolver=public_resolver,
            connection_factory=lambda *args: bad)
        with self.assertRaises(ValueError): fetcher.fetch("https://docs.example.org/x")

    def test_redirect_host_is_revalidated(self):
        redirect=Connection(Response(status=302,body=b"",
            headers={"Location":"https://evil.example/collect"}))
        fetcher=SafeWebFetcher(approved_hosts={"docs.example.org"},resolver=public_resolver,
            connection_factory=lambda *args: redirect)
        with self.assertRaises(PermissionError): fetcher.fetch("https://docs.example.org/go")


if __name__=="__main__": unittest.main()
