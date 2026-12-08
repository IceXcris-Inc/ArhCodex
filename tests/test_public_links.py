"""Security regression probes; synthetic fixtures only."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_public import check_markdown, https_url

class PublicLinkTests(unittest.TestCase):
    def test_https_url_rejects_credentials_controls_and_wrong_ports(self):
        for url in ("http://example.org", "https://u:p@example.org", "https://example.org:8080", "https://example.org:bad", "https://example.org/\\evil", "https://example.org/\nfoo", "https://"):
            with self.subTest(url=url):
                self.assertFalse(https_url(url))
        self.assertTrue(https_url("https://legislatie.just.ro/Public/DetaliiDocument/1234"))
    def test_remote_image_rejected(self):
        with self.assertRaisesRegex(AssertionError, "External image"):
            check_markdown("![figure](https://example.org/a.png)", "documents/TEST.md", set())
    def test_approved_local_image_and_source_link(self):
        check_markdown("![figure](TEST/a.png)\n[official](https://example.org)", "documents/TEST.md", {"documents/TEST/a.png"})
    def test_active_attribute_rejected(self):
        for text in ('<table onclick="bad()">', '<td style="background:url(https://example.org)">'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(AssertionError, "Active HTML attribute"):
                    check_markdown(text, "documents/TEST.md", set())
    def test_empty_destination_rejected(self):
        with self.assertRaises(AssertionError):
            check_markdown("[x]( )", "documents/TEST.md", set())
