"""Tests for bounded RSS and Atom parsing."""
import unittest
from wi.feed_ingestion import parse_feed


class FeedParserTests(unittest.TestCase):
    def test_parses_rss_items(self):
        body=b"""<?xml version="1.0"?><rss version="2.0"><channel><title>Example</title>
        <item><title>Notice</title><link>https://docs.example.org/notice</link>
        <guid>notice-1</guid><description>New official notice</description>
        <pubDate>Tue, 24 Nov 2026 00:00:00 GMT</pubDate></item></channel></rss>"""
        items=parse_feed(body)
        self.assertEqual(len(items),1)
        self.assertEqual(items[0].title,"Notice")
        self.assertEqual(items[0].item_id,"notice-1")

    def test_parses_atom_items(self):
        body=b"""<feed xmlns="http://www.w3.org/2005/Atom"><title>Feed</title><entry>
        <title>Update</title><id>tag:example.org,2026:update</id>
        <link href="https://docs.example.org/update" rel="alternate"/>
        <summary>Summary text</summary><updated>2026-11-24T00:00:00Z</updated>
        </entry></feed>"""
        item=parse_feed(body)[0]
        self.assertEqual(item.title,"Update")
        self.assertIn("Summary",item.summary)

    def test_rejects_dtd_entities_oversize_and_invalid_xml(self):
        with self.assertRaises(ValueError): parse_feed(b"<!DOCTYPE rss [<!ENTITY x 'boom'>]><rss/>")
        with self.assertRaises(ValueError): parse_feed(b"x"*20,max_bytes=10)
        with self.assertRaises(ValueError): parse_feed(b"<rss>")

    def test_caps_item_count(self):
        body=b"<rss><channel>" + b"".join(
            b"<item><title>T</title><link>https://example.org/x</link></item>" for _ in range(5)
        ) + b"</channel></rss>"
        self.assertEqual(len(parse_feed(body,max_items=2)),2)


if __name__=="__main__": unittest.main()
