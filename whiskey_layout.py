"""Shared presentation for static builds and standalone articles."""
import re
from pathlib import Path

CSS = Path(__file__).with_name('whiskey.css').read_text(encoding='utf8')
cats=['','甘口','ハイボール','プレゼント','アイラ','和食','コーラ割り','コスパ']
titles=['','バニラの香りから始める、甘口の３本','家のハイボールに選びたい３本','予算5,000円のウイスキーギフト','煙の香りに、<br>なぜ惹かれるのか。','焼き鳥と刺身に「知多」を合わせる','モンキーショルダーをコーラで割る','3,000円以下で選ぶ、家に置きたい５本']

nav = '<nav><a href="index.html">HOME</a>' + ''.join(
    f'<a href="article{i}.html">{cats[i]}</a>' for i in (1,2,3,4,7,5,6)) + '</nav>'



_JP_TERMS = (
    'アイラ島','アイラ・モルト','スコットランド','ジャパニーズ','スコッチウイスキー',
    '角ハイボール','家飲み','飲み方','飲みやすい','価格破壊','正露丸','焼き鳥','刺身','初心者','香り','一杯','一本','魔法','プレゼント','銘柄','甘口','甘み','後味','入門書','電子書籍',
    'グレンモーレンジィ','メーカーズマーク','サントリー','タリスカー','グレンフィディック',
    'グレンリベット','マッカラン','モンキーショルダー','シーバスリーガル','ボウモア',
    'アードベッグ','ラフロイグ','ラガヴーリン','バランタイン','ジョニーウォーカー',
    'ブラックラベル','デュワーズ','ハイランドパーク','グレンドロナック','オールドパー',
    'ジャパニーズハーモニー','シングルモルト','ブレンデッド','グレーンウイスキー','バーボン',
    'ウイスキー','ハイボール','トゥワイスアップ','オン・ザ・ロック','カスクストレングス',
    'ダブルカスク','シェリー樽','ピートスモーク','ピーテッド','ノンピート','ノンエイジ',
    'テイスティング','バーテンダー','アルコールアタック','アルコール','キャラメル','バニラ',
    'はちみつ','ハチミツ','蜂蜜','ミズナラ','コンビニ','ペアリング','ジンジャーエール','コーラ割り',
    'グレンフィディック','シングルカスク','電子書籍','ウイスキーギフト','アフィリエイト',
)
_JP_SPECIAL = re.compile('|'.join(map(re.escape,sorted(set(_JP_TERMS),key=len,reverse=True)))+
    r'|[0-9０-９][0-9０-９,，.．]*(?:円|年|本|歳|代|選|度|％|%)?(?:以下|以上|前後)?'
    r'|[ァ-ヺー]+(?:・[ァ-ヺー]+)*')
_JP_CHAR = re.compile(r'[\u3005\u3040-\u30ff\u3400-\u9fff]')
_JP_CLOSE = '、。，．！？…・：；）］｝〉》」』】〕〗〙〛!?.,:;)]}”’'
_JP_OPEN = '（［｛〈《「『【〔〖〘〚([{“‘'
try:
    from janome.tokenizer import Tokenizer
    _jp_tokenizer = Tokenizer()
except ImportError:
    _jp_tokenizer = None


def _jp_atoms(text):
    """Tokenize visible prose without touching HTML attributes or entities."""
    atoms=[]
    def plain(chunk):
        if not chunk: return
        def fallback(piece):
            for word in re.findall(r'[一-龯々〆ヵヶ]+|[ぁ-ゖ]+|[A-Za-z0-9]+|.',piece,re.S):
                atoms.append((word,['名詞','','','']))
        # Preserve whitespace that the Japanese morphological analyzer may omit.
        for piece in re.split(r'(\s+)',chunk):
            if not piece: continue
            if piece.isspace():
                atoms.append((piece,['記号','空白','','']))
            elif _jp_tokenizer:
                ts=list(_jp_tokenizer.tokenize(piece))
                if ''.join(t.surface for t in ts)!=piece:
                    fallback(piece)
                else:
                    for t in ts:
                        atoms.append((t.surface,t.part_of_speech.split(',')))
            else:
                fallback(piece)
    pos=0
    for match in _JP_SPECIAL.finditer(text):
        plain(text[pos:match.start()])
        special=match.group()
        # A digit followed by a very long katakana group is uncommon: the general
        # fallback allows the containing words to reflow.
        if len(special)>14 and not special in _JP_TERMS:
            plain(special)
        else:
            atoms.append((special,['名詞','固有名詞','','']))
        pos=match.end()
    plain(text[pos:])
    return atoms


def _jp_units(text):
    """Readable small lexical/bunsetsu units; attached particles/punctuation stay with words."""
    if not _JP_CHAR.search(text): return text
    parts=[]
    buf=''
    prev=[]
    def emit():
        nonlocal buf
        if buf:
            # Preserve every original character; wrap only Japanese content, not whitespace.
            if _JP_CHAR.search(buf):
                parts.append('<span class="jp-unit">'+buf+'</span>')
            else:
                parts.append(buf)
            buf=''
    for value,pos in _jp_atoms(text):
        if value.isspace():
            emit();parts.append(value);prev=[];continue
        cat=pos[0] if pos else ''
        sub=pos[1] if len(pos)>1 else ''
        punct=all(c in _JP_CLOSE for c in value)
        attach=(cat in ('助詞','助動詞') or sub in ('接尾','非自立') or punct)
        # Attach punctuation to the preceding word, keep opening marks with the next
        # word, cap long groups so cards don't overflow on tablet/phone.
        if buf and not attach and not all(c in _JP_OPEN for c in buf):
            emit()
        if buf and len(buf)+len(value)>16 and not punct and not all(c in _JP_OPEN for c in buf):
            emit()
        buf+=value
        if punct: emit()
        prev=pos
    emit()
    return ''.join(parts)



def format_sentence_breaks(body):
    """Preserve sentence boundaries and authored prose line breaks without altering text.

    Only visible paragraph/list-item text is considered. Japanese quotation and
    parenthesis contents do not split; URLs, attributes and decimal points are
    untouched. Existing explicit line breaks are retained.
    """
    def block(match):
        opening, text, closing = match.groups()
        units = list(re.finditer(r'<[^>]+>|&(?:#[0-9]+|#x[0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]+);|[^<&]+|[<&]', text))
        opens = '「『（【〈《〔〖〘〚('
        closes = '」』）】〉》〕〗〙〛)'
        pairs = dict(zip(opens, closes))
        stack = []
        pending = None
        authored = None
        last = ''
        inserts = []
        for token in units:
            value = token.group()
            if value.startswith('<'):
                if re.match(r'<br\b', value, flags=re.I):
                    pending = authored = None
                    last = ''
                elif re.match(r'</', value) and pending is not None:
                    pending = token.end()
                elif re.match(r'</', value) and authored is not None:
                    authored = token.end()
                continue
            if value.startswith('&') and value.endswith(';'):
                if pending is not None:
                    inserts.append(pending)
                pending = authored = None
                last = value
                continue
            for i, ch in enumerate(value):
                pos = token.start()+i
                if ch.isspace():
                    if ch == '\n' and not stack and last and last in '\u3002\uff01\uff1f\u2026\u300d\u300f':
                        if pending is None:
                            authored = pos
                    continue
                if pending is not None:
                    inserts.append(pending)
                elif authored is not None:
                    inserts.append(authored)
                pending = authored = None
                if ch in pairs:
                    stack.append(pairs[ch])
                elif stack and ch == stack[-1]:
                    stack.pop()
                elif not stack and ch in '\u3002\uff01\uff1f':
                    pending = pos+1
                last = ch
        for pos in sorted(set(inserts), reverse=True):
            text = text[:pos]+'<br class="sentence-break">'+text[pos:]
        return opening+text+closing
    return re.sub(r'(<(?:p|li)\b[^>]*>)(.*?)(</(?:p|li)>)', block, body, flags=re.S|re.I)


def format_japanese_prose(body):
    """Markup for natural wrapping with a proper-word fallback in browsers without auto-phrase."""
    # Frame HTML is a controlled fragment. Split tags verbatim, never alter URLs,
    # attributes, entities, existing image/heading markup or text contents.
    body=re.sub(r'(<section><h2>)(.*?)(<small>)',r'\1<span class="section-label">\2</span>\3',body,flags=re.S)
    chunks=re.split(r'(<[^>]+>|&(?:#[0-9]+|#x[0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]+);)',body)
    return ''.join(c if c.startswith('<') or c.startswith('&') else _jp_units(c) for c in chunks)


def frame(body, name=''):
    body = format_sentence_breaks(body)
    body = format_japanese_prose(body)
    active = nav.replace(f'href="{name}.html"', f'aria-current="page" href="{name}.html"')
    return f'''<header><div class="width bar"><a class="logo" href="index.html">Whiskey <i>Guide</i></a>
    {active}<details><summary>メニュー</summary>{active}</details></div></header>
    <main class="width">{body}</main>
    <footer><div class="width"><a class="logo" href="index.html">Whiskey <i>Guide</i></a>
    <small>Premium Whiskey Discoveries<br>© 2026 Whiskey Guide. All rights reserved.</small></div></footer>'''


def normalize_article_paragraphs(body):
    """Keep source paragraphs together; sentence breaks are restored by frame()."""
    body = re.sub(r'(?m)^([ \t]*)(<strong>[^\r\n]*?)\r?$', r'\1<p>\2</p>', body)
    return re.sub(r'</p>\r?\n[ \t]*<p>', '\n', body)


def reading(body, cover='', related=''):
    links = []
    def anchor(match):
        key = f'part{len(links)+1}'
        label = re.sub('<[^>]+>', '', match[2])
        links.append(f'<a href="#{key}">{label}</a>')
        return f'<h2{match[1]} id="{key}">{match[2]}</h2>'
    body = re.sub(r'<h2([^>]*)>(.*?)</h2>', anchor, body)
    if not links:
        return cover + f'<article>{body}</article>' + related
    return (cover + '<div class="reading"><aside id="contents"><small>CONTENTS　目次</small>'
            + ''.join(links) + f'</aside><article>{body}</article></div>' + related)


def standalone(body):
    lead, rest = body.split('</h1>', 1)
    return frame(reading(rest, '<div class="intro">' + lead + '</h1></div>')
                 + '<a href="product.html">電子書籍（商品）</a>')


def pages(articles):
    by_name = {a['order']: a for a in articles}
    known = {f'article{i}': i for i in range(1,8)}
    def photo(a):
        match = re.search(r'<img src="(images/[^"]+)"', a['body'])
        return match[1] if match else ''

    def tile(a):
        i = known.get(a['order'], 0)
        src = photo(a)
        image = f'<div class="photo"><img class="pic{i}" src="{src}" alt=""></div>' if src else ''
        return (f'<a class="tile" href="{a["url"]}">{image}<span class="tag">{cats[i] or "記事"}</span>'
                f'<h3>{titles[i] or a["title"]}</h3><p>{a["desc"]}</p></a>')

    def section(name, eng, items):
        if not items:
            return ''
        return (f'<section><h2>{name}<small>{eng}</small></h2><div class="tiles">'
                + ''.join(map(tile, items)) + '</div></section>')

    def select(ids):
        return [by_name[f'article{i}'] for i in ids if f'article{i}' in by_name]

    home = '<h1 class="sr">Whiskey Guide</h1>'
    feature = by_name.get('article4')
    extra = [a for a in articles if a['order'] not in known]
    if feature and photo(feature):
        home += f'''<a href="article4.html" class="feature"><div class="photo">
        <img src="{photo(feature)}" alt="暖炉のそばに並ぶアイラのウイスキー"></div>
        <div class="copy"><small>FEATURE　 /　アイラ特集</small><h2>{titles[4]}</h2>
        <p>焚き火を思わせる香りの奥に、レモンのような甘み。アイラ島の３本は、どう違うのでしょう。</p>
        <b>特集を読む　 ⟶</b></div></a>'''
    elif feature:
        extra.append(feature)
    home += section('新着記事', 'NEW', extra)
    home += section('今夜の一杯を探す', 'AT HOME', select([5,6,7]))
    home += section('一本の選び方', 'BOTTLE GUIDE', select([1,2,3]))
    home += '<p class="end">初心者から通まで。あなたにぴったりの一杯が見つかるウイスキーメディア。</p>'
    result = {'index': frame(home, 'index')}
    for name, a in by_name.items():
        i = known.get(name, 0)
        body = a['body'].strip()
        heading, sep, body = body.partition('</h1>')
        if not sep:
            body, heading = heading, '<h1>' + a['title']
        heading = heading.replace('「アイラ・モルト」','<span>「アイラ・モルト」</span>')
        image = ''
        match = re.search(r'<div[^>]*>\s*(<img [^>]*class="content-image"[^>]*>)\s*</div>', body)
        if match and i >= 4:
            css = 'scene' if i in (4,7) else ''
            tag = re.sub(' style="[^"]*"', '', match[1]).replace('loading="lazy"', 'loading="eager"')
            image = f'<div class="{css}">{tag}</div>'
            body = body.replace(match[0], '', 1)
        elif i and photo(a):
            image = f'<div class="bottle"><img src="{photo(a)}" alt=""></div>'
        layout = 'cover' if image else 'intro'
        jump = '<a class="jump" href="#contents">目次へ　↓</a>' if '<h2>' in body else ''
        cover = (f'<div class="{layout}"><div><small><a href="index.html">HOME</a>　 /　{cats[i] or "記事"}</small>'
                 f'{heading}</h1>{jump}</div>{image}</div>')
        related = section('あわせて読みたい', 'READ NEXT', select([j for j in (5,6,7,4) if j != i])[:3])
        result[name] = frame(reading(body, cover, related), name)
    return result
