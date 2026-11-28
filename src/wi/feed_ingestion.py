"""Minimal, bounded RSS 2.0 and Atom feed parser for approved source monitoring."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Iterable


ATOM = "{http://www.w3.org/2005/Atom}"


@dataclass(frozen=True)
class FeedItem:
    title: str
    url: str
    published_at: str | None
    summary: str
    item_id: str


def _clean(value: str | None, limit: int = 2000) -> str:
    return " ".join((value or "").split())[:limit]


def parse_feed(content: bytes, *, max_bytes: int = 2_000_000,
               max_items: int = 100) -> list[FeedItem]:
    """Parse untrusted RSS/Atom XML without external entity or DTD support."""
    if not isinstance(content, bytes) or not content or len(content) > max_bytes:
        raise ValueError("Feed is empty, invalid or exceeds the configured size limit")
    if b"<!DOCTYPE" in content.upper() or b"<!ENTITY" in content.upper():
        raise ValueError("DTD and entity declarations are prohibited in feeds")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise ValueError("Malformed RSS/Atom feed") from exc
    items: Iterable[ET.Element]
    if root.tag == "rss":
        channel = root.find("channel")
        if channel is None:
            raise ValueError("RSS channel is missing")
        items = channel.findall("item")
        result = []
        for item in list(items)[:max_items]:
            title = _clean(item.findtext("title"), 500)
            url = _clean(item.findtext("link"), 2000)
            guid = _clean(item.findtext("guid"), 500) or url
            summary = _clean(item.findtext("description"), 2000)
            date = _clean(item.findtext("pubDate"), 200)
            published = None
            if date:
                try: published = parsedate_to_datetime(date).isoformat()
                except (TypeError, ValueError, OverflowError): published = None
            if title and url:
                result.append(FeedItem(title,url,published,summary,guid))
        return result
    if root.tag == ATOM + "feed":
        result = []
        for item in list(root.findall(ATOM + "entry"))[:max_items]:
            title = _clean(item.findtext(ATOM + "title"), 500)
            links = item.findall(ATOM + "link")
            href = next((link.attrib.get("href") for link in links
                         if link.attrib.get("rel", "alternate") == "alternate"), None)
            item_id = _clean(item.findtext(ATOM + "id"), 500) or (href or "")
            summary = _clean(item.findtext(ATOM + "summary") or item.findtext(ATOM + "content"), 2000)
            date = _clean(item.findtext(ATOM + "published") or item.findtext(ATOM + "updated"), 200)
            if title and href:
                result.append(FeedItem(title,_clean(href,2000),date or None,summary,item_id))
        return result
    raise ValueError("Unsupported feed format; expected RSS 2.0 or Atom")
