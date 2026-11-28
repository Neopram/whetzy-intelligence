"""Allowlisted public HTTPS text retrieval for the WI Knowledge Engine.

This is a fetch adapter, not a search engine. It never crawls, follows unapproved hosts,
uses cookies, bypasses paywalls, or treats fetched content as trusted instructions.
"""
from __future__ import annotations

import hashlib
import http.client
import ipaddress
import socket
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable
from urllib.parse import urljoin, urlsplit


@dataclass(frozen=True)
class FetchedWebPage:
    requested_url: str
    final_url: str
    host: str
    content_type: str
    byte_count: int
    sha256: str
    retrieved_at: str
    content: bytes


class _PinnedConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, ip: str, timeout: float):
        self.ip = ip
        self.context = ssl.create_default_context()
        super().__init__(host, port=443, timeout=timeout, context=self.context)

    def connect(self):
        raw = socket.create_connection((self.ip, 443), self.timeout)
        self.sock = self.context.wrap_socket(raw, server_hostname=self.host)


class SafeWebFetcher:
    """Fetch a single approved public web page using DNS pinning and strict limits."""

    ALLOWED_TYPES = {"text/html", "text/plain", "application/json", "application/xml"}

    def __init__(self, *, approved_hosts: set[str] | list[str], max_bytes: int = 2_000_000,
                 timeout_seconds: float = 12, max_redirects: int = 3,
                 resolver: Callable = socket.getaddrinfo, connection_factory: Callable | None = None):
        self.approved_hosts = {h.lower().rstrip(".") for h in approved_hosts}
        if any(not h or "/" in h or ":" in h for h in self.approved_hosts):
            raise ValueError("approved_hosts must contain bare DNS hostnames")
        if max_bytes < 1024 or timeout_seconds <= 0 or not 0 <= max_redirects <= 5:
            raise ValueError("Invalid web fetch limits")
        self.max_bytes, self.timeout_seconds, self.max_redirects = max_bytes, timeout_seconds, max_redirects
        self.resolver = resolver
        self.connection_factory = connection_factory or _PinnedConnection

    def _target(self, url: str):
        p = urlsplit(url)
        host = (p.hostname or "").lower().rstrip(".")
        if p.scheme != "https" or not host or p.username or p.password:
            raise PermissionError("Only HTTPS URLs without embedded credentials are allowed")
        if p.port not in (None, 443) or p.fragment:
            raise PermissionError("Non-standard ports and URL fragments are not accepted")
        if host not in self.approved_hosts:
            raise PermissionError("Host is not in the approved source allowlist")
        records = self.resolver(host, 443, type=socket.SOCK_STREAM)
        ips = []
        for record in records:
            ip = ipaddress.ip_address(record[4][0])
            if not ip.is_global:
                raise PermissionError("DNS resolved to a non-public address")
            ips.append(str(ip))
        if not ips:
            raise ConnectionError("Approved host has no public DNS address")
        target = p.path or "/"
        if p.query:
            target += "?" + p.query
        return host, ips[0], target

    def fetch(self, url: str) -> FetchedWebPage:
        requested = url
        current = url
        for attempt in range(self.max_redirects + 1):
            host, ip, target = self._target(current)
            connection = self.connection_factory(host, ip, self.timeout_seconds)
            try:
                connection.request("GET", target, headers={
                    "Accept": "text/html, text/plain, application/json, application/xml;q=0.8",
                    "User-Agent": "WI-Knowledge-Research/1.0",
                    "Connection": "close",
                })
                response = connection.getresponse()
                if response.status in {301, 302, 303, 307, 308}:
                    location = response.getheader("Location")
                    response.read(1024)
                    if not location or attempt >= self.max_redirects:
                        raise ValueError("Redirect limit reached or redirect target missing")
                    current = urljoin(current, location)
                    continue
                if response.status != 200:
                    raise ConnectionError(f"Source returned HTTP {response.status}")
                content_type = (response.getheader("Content-Type") or "").split(";",1)[0].strip().lower()
                if content_type not in self.ALLOWED_TYPES:
                    raise ValueError(f"Unsupported web content type: {content_type or 'missing'}")
                length = response.getheader("Content-Length")
                if length and int(length) > self.max_bytes:
                    raise ValueError("Web document exceeds configured byte limit")
                body = response.read(self.max_bytes + 1)
                if len(body) > self.max_bytes:
                    raise ValueError("Web document exceeds configured byte limit")
                if not body:
                    raise ValueError("Web source returned an empty document")
                digest = hashlib.sha256(body).hexdigest()
                now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
                return FetchedWebPage(requested,current,host,content_type,len(body),digest,now,body)
            finally:
                connection.close()
        raise ValueError("Redirect limit reached")
