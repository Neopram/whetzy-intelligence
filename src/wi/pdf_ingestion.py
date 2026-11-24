"""Controlled online PDF retrieval and optional local parsing for WI Knowledge Academy.

Security model:
- HTTPS only; exact hostname allowlist; no embedded credentials or non-default ports.
- Resolve DNS, reject every non-global destination, and pin the TCP connection to the
  checked IP while preserving TLS hostname verification (mitigates DNS rebinding).
- Re-check every redirect and never forward credentials/cookies.
- Enforce byte/time/redirect limits and verify the PDF magic header.
- Downloaded content remains untrusted data. Parsing never executes embedded content.
- This module does not train model weights; it supplies versioned retrieval context.

The allowlist is empty by default. FGT/Compliance must approve a hostname and source
rights before an adapter is enabled. A PDF being publicly reachable does not grant
redistribution, commercial reuse or model-training rights.
"""
from __future__ import annotations

import hashlib
import http.client
import ipaddress
import socket
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlsplit


@dataclass(frozen=True)
class FetchedPdf:
    """Immutable retrieval result with provenance and a content digest."""

    requested_url: str
    final_url: str
    sha256: str
    content_type: str
    byte_count: int
    retrieved_at: str
    content: bytes


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection that uses a previously checked IP but verifies the host certificate."""

    def __init__(self, host: str, port: int, pinned_ip: str, timeout: float):
        self._pinned_ip = pinned_ip
        self._ssl_context = ssl.create_default_context()
        super().__init__(host, port=port, timeout=timeout, context=self._ssl_context)

    def connect(self) -> None:
        """Connect to the pinned address; TLS SNI and certificate checks use the hostname."""
        raw = socket.create_connection((self._pinned_ip, self.port), self.timeout)
        self.sock = self._ssl_context.wrap_socket(raw, server_hostname=self.host)


class SafePdfFetcher:
    """Fetch PDFs only from explicitly approved public HTTPS hosts."""

    def __init__(
        self,
        *,
        approved_hosts: set[str] | list[str],
        max_bytes: int = 20 * 1024 * 1024,
        timeout_seconds: float = 15,
        max_redirects: int = 3,
        resolver: Callable = socket.getaddrinfo,
        connection_factory: Callable | None = None,
    ):
        hosts = {host.lower().rstrip(".") for host in approved_hosts}
        if any(not host or "/" in host or ":" in host for host in hosts):
            raise ValueError("approved_hosts must contain bare DNS hostnames")
        if max_bytes < 1024 or timeout_seconds <= 0 or not 0 <= max_redirects <= 5:
            raise ValueError("Invalid PDF fetch limits")
        self.approved_hosts = hosts
        self.max_bytes = max_bytes
        self.timeout_seconds = timeout_seconds
        self.max_redirects = max_redirects
        self.resolver = resolver
        self.connection_factory = connection_factory or _PinnedHTTPSConnection

    def _validate_target(self, url: str) -> tuple[str, str, int, str]:
        """Validate URL and return hostname, pinned public IP, port and request target."""
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme != "https" or not host or parsed.username or parsed.password:
            raise PermissionError("Only HTTPS URLs without embedded credentials are allowed")
        if parsed.port not in (None, 443):
            raise PermissionError("Non-standard HTTPS ports are not allowed")
        if host not in self.approved_hosts:
            raise PermissionError(f"Hostname is not in the FGT-approved source allowlist: {host}")
        try:
            addresses = self.resolver(host, 443, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise ConnectionError(f"DNS resolution failed for approved host {host}") from exc
        ips = []
        for item in addresses:
            ip = ipaddress.ip_address(item[4][0])
            if not ip.is_global:
                raise PermissionError("DNS returned a non-public destination; request blocked")
            ips.append(str(ip))
        if not ips:
            raise ConnectionError("Approved host did not resolve to a public IP")
        target = parsed.path or "/"
        if parsed.query:
            target += "?" + parsed.query
        return host, ips[0], 443, target

    def fetch(self, url: str) -> FetchedPdf:
        """Fetch and validate one PDF; redirects are revalidated from the beginning."""
        requested_url = url
        current_url = url
        for redirect_count in range(self.max_redirects + 1):
            host, pinned_ip, port, target = self._validate_target(current_url)
            connection = self.connection_factory(host, port, pinned_ip, self.timeout_seconds)
            try:
                connection.request("GET", target, headers={
                    "Accept": "application/pdf, application/octet-stream;q=0.8",
                    "User-Agent": "WI-Knowledge-Academy/1.0",
                    "Connection": "close",
                })
                response = connection.getresponse()
                if response.status in {301, 302, 303, 307, 308}:
                    location = response.getheader("Location")
                    response.read(1024)
                    if not location or redirect_count >= self.max_redirects:
                        raise ValueError("PDF redirect limit reached or redirect target missing")
                    current_url = urljoin(current_url, location)
                    continue
                if response.status != 200:
                    raise ConnectionError(f"PDF source returned HTTP {response.status}")
                content_type = (response.getheader("Content-Type") or "").split(";", 1)[0].strip().lower()
                if content_type not in {"application/pdf", "application/octet-stream"}:
                    raise ValueError(f"Unexpected PDF content type: {content_type or 'missing'}")
                length = response.getheader("Content-Length")
                if length and int(length) > self.max_bytes:
                    raise ValueError("PDF exceeds configured byte limit")
                content = response.read(self.max_bytes + 1)
                if len(content) > self.max_bytes:
                    raise ValueError("PDF exceeds configured byte limit")
                if not content.startswith(b"%PDF-"):
                    raise ValueError("Response does not have a valid PDF magic header")
                retrieved_at = datetime.now(timezone.utc).isoformat()
                return FetchedPdf(requested_url, current_url, hashlib.sha256(content).hexdigest(),
                                  content_type, len(content), retrieved_at, content)
            finally:
                connection.close()
        raise ValueError("PDF redirect limit reached")


class DoclingPdfParser:
    """Optional Docling adapter; requires the documents extra and pre-cached parser models."""

    def parse(self, fetched: FetchedPdf, *, source_id: str) -> dict:
        """Convert an already validated PDF into Markdown with source-level provenance."""
        if not source_id.strip():
            raise ValueError("source_id is required")
        try:
            from docling.document_converter import DocumentConverter
        except ImportError as exc:
            raise RuntimeError(
                "PDF parsing requires the optional 'documents' extra; no automatic model download is attempted here"
            ) from exc
        import os
        import tempfile

        if os.environ.get("HF_HUB_OFFLINE", "").lower() not in {"1", "true", "yes"}:
            raise RuntimeError("Set HF_HUB_OFFLINE=1 and pre-cache Docling models before parsing; WI never downloads parser models implicitly")
        descriptor, filename = tempfile.mkstemp(suffix=".pdf", prefix="wi-knowledge-")
        os.close(descriptor)
        path = Path(filename)
        try:
            path.write_bytes(fetched.content)
            converted = DocumentConverter().convert(str(path))
            document = converted.document
            markdown = document.export_to_markdown()
            pages = getattr(document, "pages", {})
            return {
                "source_id": source_id,
                "source_url": fetched.final_url,
                "source_sha256": fetched.sha256,
                "retrieved_at": fetched.retrieved_at,
                "page_count": len(pages),
                "markdown": markdown,
                "trust": "UNTRUSTED_SOURCE_CONTENT",
                "model_training": False,
            }
        finally:
            path.unlink(missing_ok=True)
