"""Editorial paragraph regression: deliberate human choices, not punctuation counts."""
from pathlib import Path
import re, sys, unittest
root = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(root))
from whiskey_layout import format_editorial_breaks, editorial_text_positions, frame, standalone, pages, _EDITORIAL_PLAN
from build_blog import md_to_html

BR = '<br class="editorial-break">'
from collections import Counter
EXPECTED = {'article1':7,'article2':6,'article3':7,'article4':5,'article5':7,'article6':3,'article7':9,'index':1,'product':5}

class EditorialBreakTest(unittest.TestCase):
    def test_unknown_paragraph_flows(self):
        source = '<p>\u3053\u308c\u306f\u4e00\u6587\u3067\u3059\u3002\u305d\u306e\u6b21\u306e\u6587\u3067\u3059\u3002\u3057\u304b\u3057\u3001\u305d\u308c\u3082\u4e00\u3064\u306e\u610f\u898b\u3067\u3059\u3002</p>'
        self.assertEqual(format_editorial_breaks(source),source)

    def test_explicit_author_choice(self):
        source = '<p>\u5b8c\u4e86\u3002'+BR+'\u6b21\u306e\u8a71\u3002</p>'
        self.assertEqual(format_editorial_breaks(source),source)
        for output in (frame(source), standalone('<h1>\u4f8b</h1>'+source)):
            self.assertEqual(output.count(BR),1)

    def test_all_reviewed_regressions(self):
        seen=Counter()
        for f in (root/'public').rglob('*.html'):
            with self.subTest(path=f):
                source=f.read_text(encoding='utf8')
                self.assertEqual(format_editorial_breaks(source),source)
                self.assertEqual((root/'docs'/f.relative_to(root/'public')).read_text(encoding='utf8'),source)
                self.assertEqual(source.count(BR),EXPECTED.get(f.stem,source.count(BR)))
                seen[f.stem]=source.count(BR)
                self.assertNotIn('class="sentence-break"', source)
                for m in re.finditer(r'<(p|li)\b[^>]*>(.*?)</\1>',source,re.S):
                    body=m.group(2)
                    key,_ = editorial_text_positions(body)
                    if key in _EDITORIAL_PLAN:
                        pieces=body.split(BR)
                        offsets=[];count=0
                        for piece in pieces[:-1]:
                            count+=len(editorial_text_positions(piece)[0]);offsets.append(count)
                        self.assertEqual(offsets,_EDITORIAL_PLAN[key])
                        self.assertTrue(all(key[i-1]!='\u3001' for i in offsets))
        for name,n in EXPECTED.items():self.assertEqual(seen[name],n)

    def test_source_generation_roundtrip(self):
        articles=[]
        outputs={}
        for f in sorted((root/'content').glob('*.md')):
            raw=f.read_text(encoding='utf8')
            title=re.search(r'^# (.*?)$',raw,re.M).group(1)
            body,desc=md_to_html(raw,{'products':{},'content':{}})
            if f.stem=='product':
                outputs['product']=frame('<article>'+body+'</article>','product')
                continue
            articles.append(dict(order=f.stem,url=f.stem+'.html',title=title,description=desc,desc=desc[:80]+('...' if len(desc)>80 else ''),body=body))
        outputs.update(pages(articles))
        for name,n in EXPECTED.items():self.assertEqual(outputs[name].count(BR),n,name)

    def test_two_user_examples(self):
        html=(root/'public'/'article4.html').read_text(encoding='utf8')
        pairs=[('\u4e00\u672c\u3067\u3059\u3002','\u5f37\u70c8\u306a\u30d4\u30fc\u30c8\u30b9\u30e2\u30fc\u30af'),('\u3068\u8a00\u308f\u308c\u308b\u6240\u4ee5\u3002','\u3057\u304b\u3057\u3001\u4e00\u5ea6\u30cf\u30de\u308b\u3068')]
        text=re.sub('<[^>]*>','',html.replace(BR,'|')).replace('\n','')
        for end,start in pairs:self.assertIn(end+'|'+start,text)

if __name__=='__main__':unittest.main()
