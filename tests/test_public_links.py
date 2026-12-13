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
    def test_archived_table_column_widths(self):
        check_markdown('<table><colgroup><col width="8"><col width="219"></colgroup><tr><td>Cell</td></tr></table>', "documents/TEST.md", set())
        for text in ('<col width="0">', '<col width="10000">', '<col width="10%">',
                     '<col width="8" width="9">', '<col width="8" onclick="bad()">',
                     '<col width="8" style="background:url(https://example.org)">',
                     '<colgroup width="8">', '<colgroup onmouseover="bad()">'):
            with self.subTest(text=text), self.assertRaisesRegex(AssertionError, "HTML attribute"):
                check_markdown(text, "documents/TEST.md", set())

    def test_unknown_html_rejected(self):
        for text in ('<svg onload="bad()">', '<video src="https://example.org/v">', '<meta http-equiv="refresh">'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(AssertionError, "Active or unreviewable HTML"):
                    check_markdown(text, "documents/TEST.md", set())
    def test_balanced_destination(self):
        check_markdown("[official](https://example.org/a(b)c)", "documents/TEST.md", set())

    def test_exact_archived_formatting_allowed(self):
        check_markdown('<div><h2>Section</h2><h3>Title</h3><h4>Annex</h4>'
                       '<span class="arhcodex-list-label">a)</span></div>',
                       "documents/TEST.md", set())
        for text in ('<span class="other">', '<div onclick="bad()">',
                     '<span class="arhcodex-list-label" style="color:red">',
                     '<h2 id="arbitrary">'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(AssertionError, "HTML attribute"):
                    check_markdown(text, "documents/TEST.md", set())

    def test_reference_definition_escaped_label_rejected(self):
        for definition in (r"[a\]b]: https://example.org/a.png",
                           r"> [a\]b]: https://example.org/a.png",
                           r"- [a\]b]: https://example.org/a.png"):
            with self.subTest(definition=definition):
                with self.assertRaisesRegex(AssertionError, "explicit inline links"):
                    check_markdown("![a](#anchor)\n"+definition, "documents/TEST.md", set())

    def test_malformed_comment_rejected(self):
        with self.assertRaisesRegex(AssertionError, "HTML declaration"):
            check_markdown("<!--><img src=https://example.org/a.png>", "documents/TEST.md", set())
