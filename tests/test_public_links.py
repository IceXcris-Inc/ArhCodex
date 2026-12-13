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
        for text in ('<table onclick="bad()">', '<td style="background:url(https://example.org)">',
                     '<table/onclick="bad()">', '<td/style="background:url(https://example.org)">',
                     '<table title="a>b" onclick="bad()">', '<table background="https://example.org/x.png">',
                     '<td rowspan="1" colspan="1" onmouseover="bad()">'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(AssertionError, "HTML attribute"):
                    check_markdown(text, "documents/TEST.md", set())
    def test_empty_destination_rejected(self):
        for text in ("[x]( )", "[x]()", "![]()"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(AssertionError, "Empty link"):
                    check_markdown(text, "documents/TEST.md", set())
    def test_remote_nested_label_rejected(self):
        with self.assertRaisesRegex(AssertionError, "External image"):
            check_markdown("![figure [detail]](https://example.org/a.png)", "documents/TEST.md", set())
    def test_anchor_image_rejected(self):
        with self.assertRaisesRegex(AssertionError, "Invalid image anchor"):
            check_markdown("![img](#anchor)", "documents/TEST.md", set())
    def test_inert_html_and_math_preserved(self):
        check_markdown('<table><tr><td rowspan="2" colspan="3">q < 420; m<sub>1</sub></td></tr></table><br/>',
                       "documents/TEST.md", set())
    def test_unknown_html_rejected(self):
        for text in ('<svg onload="bad()">', '<video src="https://example.org/v">', '<meta http-equiv="refresh">'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(AssertionError, "Active or unreviewable HTML"):
                    check_markdown(text, "documents/TEST.md", set())
    def test_balanced_destination(self):
        check_markdown("[official](https://example.org/a(b)c)", "documents/TEST.md", set())
    def test_structural_html_literals_allowed(self):
        check_markdown(
            '<div><h2>Titlu</h2><h3>Secțiune</h3><h4>Subsecțiune</h4>'
            '<p><span class="arhcodex-list-label">a)</span> <span>Text</span></p></div>',
            "documents/TEST.md",
            set(),
        )
    def test_structural_html_rejects_alternate_class_attributes_and_self_closing(self):
        for text in (
            '<span class="other-label">a)</span>',
            '<div class="arhcodex-list-label">x</div>',
            '<div id="sec1">x</div>',
            '<h2 title="heading">Titlu</h2>',
            '<span data-kind="note">x</span>',
            '<div/>',
            '<span/>',
            '<span class="arhcodex-list-label"/>',
            '<h2/>',
        ):
            with self.subTest(text=text):
                with self.assertRaisesRegex(AssertionError, "structural HTML"):
                    check_markdown(text, "documents/TEST.md", set())
