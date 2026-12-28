"""Shared presentation for static builds and standalone articles."""
import re
from pathlib import Path

CSS = Path(__file__).with_name('whiskey.css').read_text(encoding='utf8')
cats=['','甘口','ハイボール','プレゼント','アイラ','和食','コーラ割り','コスパ']
titles=['','バニラの香りから始める、甘口の３本','家のハイボールに選びたい３本','予算5,000円のウイスキーギフト','煙の香りに、<br>なぜ惹かれるのか。','焼き鳥と刺身に「知多」を合わせる','モンキーショルダーをコーラで割る','3,000円以下で選ぶ、家に置きたい５本']

nav = '<nav><a href="index.html">HOME</a>' + ''.join(
    f'<a href="article{i}.html">{cats[i]}</a>' for i in (1,2,3,4,7,5,6)) + '</nav>'


def frame(body, name=''):
    active = nav.replace(f'href="{name}.html"', f'aria-current="page" href="{name}.html"')
    return f'''<header><div class="width bar"><a class="logo" href="index.html">Whiskey <i>Guide</i></a>
    {active}<details><summary>メニュー</summary>{active}</details></div></header>
    <main class="width">{body}</main>
    <footer><div class="width"><a class="logo" href="index.html">Whiskey <i>Guide</i></a>
    <small>Premium Whiskey Discoveries<br>© 2026 Whiskey Guide. All rights reserved.</small></div></footer>'''


def normalize_article_paragraphs(body):
    """Keep authored line breaks; only blank lines form separate prose paragraphs."""
    body = re.sub(r'(?m)^([ \t]*)(<strong>[^\r\n]*?)\r?$', r'\1<p>\2</p>', body)
    return re.sub(r'</p>\r?\n[ \t]*<p>', '<br>\n', body)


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
