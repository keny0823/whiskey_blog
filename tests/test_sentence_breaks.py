"""Regression checks for generated and existing Japanese sentence boundaries."""
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(root))
from whiskey_layout import format_sentence_breaks, frame, standalone

BR = '<br class="sentence-break">'

class SentenceBreakTest(unittest.TestCase):
    def check(self, source, expected):
        rendered = format_sentence_breaks(source)
        self.assertEqual(rendered, expected)
        self.assertEqual(rendered.replace(BR, ''), source)
        self.assertEqual(format_sentence_breaks(rendered), rendered)

    def test_sentence_boundaries(self):
        s = '<p>\u4e00\u672c\u3067\u3059\u3002\u6b21\u306e\u6587\u3067\u3059\u3002</p>'
        self.check(s, s.replace('\u3002\u6b21', '\u3002'+BR+'\u6b21'))

    def test_quoted_parenthetical_and_decimal(self):
        s = '<p>\u300c\u4f8b\u6587\u3002\u300d\u3068\u3044\u3046\u3002\u6b21\u306f\uff08\u4f8b\u3002\uff09\u6570\u5024 4.5\u3002</p>'
        self.check(s, s.replace('\u3046\u3002\u6b21', '\u3046\u3002'+BR+'\u6b21'))

    def test_inline_and_url(self):
        s = '<p><strong>\u5b8c\u4e86\u3002</strong><a href="https://example.org/4.5">\u6b21\u306e\u6587\u3002</a></p>'
        self.check(s, s.replace('</strong><a', '</strong>'+BR+'<a'))

    def test_explicit_source_line(self):
        s = '<p>\u300c\u8a71\u2026\u300d\n\u6b21\u306e\u6587\u3002</p>'
        self.check(s, s.replace('\n', BR+'\n'))

    def test_comma_never_forces_line(self):
        s = '<p>\u305d\u3057\u3066\u3001\n\u6b21\u306e\u8a71\u3002</p>'
        self.check(s, s)

    def test_conjunction(self):
        s = '<p>\u4e00\u672c\u3067\u3059\u3002\u3057\u304b\u3057\u3001\u6b21\u306e\u6587\u3067\u3059\u3002</p>'
        self.check(s, s.replace('\u3002\u3057', '\u3002'+BR+'\u3057'))
        s = '<p>\u30b9\u30c8\u30ec\u30fc\u30c8\u3001\u307e\u305f\u306f\u6c34\u3002</p>'
        self.check(s, s)

    def test_existing_break(self):
        s = '<p>\u5b8c\u4e86\u3002<br>\u6b21\u306e\u6587\u3002</p>'
        self.check(s, s)

    def test_frame_and_standalone(self):
        body = '<h1>\u4f8b</h1><p>\u5b8c\u4e86\u3002\u6b21\u306e\u6587\u3002</p>'
        for html in (frame(body), standalone(body)):
            self.assertEqual(html.count(BR), 1)
            self.assertIn('jp-unit', html)

    def test_existing_output(self):
        for path in (root/'public').rglob('*.html'):
            with self.subTest(path=path):
                source = path.read_text(encoding='utf8')
                self.assertEqual(format_sentence_breaks(source), source)
                self.assertEqual((root/'docs'/path.relative_to(root/'public')).read_text(encoding='utf8'), source)

if __name__ == '__main__':
    unittest.main()
