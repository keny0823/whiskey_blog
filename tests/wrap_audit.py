"""Check every published source page at desktop/mobile widths in both wrap modes."""
from pathlib import Path
import argparse, json, os, re, sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(root))
from whiskey_layout import _JP_TERMS, _EDITORIAL_PLAN

WIDTHS = (390, 768, 900, 1024, 1280, 1366, 1440, 1600, 1920)
js=r"""({terms,plan})=>{let sentenceBreaks=[],sentenceErrors=[],over=document.documentElement.scrollWidth-innerWidth,bad=[...document.images].filter(x=>!x.naturalWidth).length,split=[],punct=[],orphans=[],count=0,exact=[];
for(let d of document.querySelectorAll('main .jp-unit')){
 const rects=[...d.getClientRects()].filter(x=>x.width>0 && x.height>0);
 if(rects.length<1)continue;
 count++;
 const ys=new Set(rects.map(x=>Math.round(x.y)));
 if(ys.size>1)split.push({text:d.textContent,ys:[...ys]});
 for (const term of terms) if (d.textContent.includes(term)) exact.push([term,[...ys]]);
}
for(const el of document.querySelectorAll('main p,main h1:not(.sr),main h2,main h3,main aside a,main li')){
 if(el.getBoundingClientRect().width<2)continue;
 const lines=new Map(),tree=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let t;
 while(t=tree.nextNode()){
  for(let i=0;i<t.length;i++){
   let ch=t.textContent[i];if(/\s/.test(ch))continue;
   const r=document.createRange();r.setStart(t,i);r.setEnd(t,i+1);
   const b=r.getBoundingClientRect();if(!b.width||!b.height)continue;
   const y=Math.round(b.y),item=lines.get(y)||[];item.push([b.x,ch]);lines.set(y,item);
  }
 }
 let positions=[];
 for(const [y,row] of lines){for(const [x,ch] of row.sort((a,b)=>a[0]-b[0]))positions.push({y,ch});}
 const plain=positions.map(x=>x.ch).join('');
 for(const term of terms){
  for(let start=plain.indexOf(term);start>=0;start=plain.indexOf(term,start+term.length)){
   const ys=[...new Set(positions.slice(start,start+term.length).map(x=>x.y))];
   exact.push([term,ys]);
   if(ys.length>1)split.push({text:term,ys});
  }
 }
 if(el.matches('p,li')){
  const chars=[],walk=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let node;
  while(node=walk.nextNode()){
   for(let i=0;i<node.length;i++){
    const ch=node.textContent[i];if(/\s/.test(ch))continue;
    const range=document.createRange();range.setStart(node,i);range.setEnd(node,i+1);const r=range.getBoundingClientRect();
    if(r.width&&r.height)chars.push({ch,y:Math.round(r.y),node,i});
   }
  }
  const key=chars.map(c=>c.ch).join(''),expected=new Set(plan[key]||[]),reviewed=Object.hasOwn(plan,key);
  const opens='\u300c\u300e\uff08\u3010\u3008\u300a\u3014\u3016\u3018\u301a(',closes='\u300d\u300f\uff09\u3011\u3009\u300b\u3015\u3017\u3019\u301b)',stack=[];
  for(let i=0;i<chars.length-1;i++){
   const c=chars[i],n=chars[i+1];
   if(opens.includes(c.ch))stack.push(closes[opens.indexOf(c.ch)]);
   else if(stack.length&&stack.at(-1)===c.ch)stack.pop();
   const between=document.createRange();between.setStart(c.node,c.i+1);between.setEnd(n.node,n.i);
   const explicit=!!between.cloneContents().querySelector('br');
   if(explicit){
    sentenceBreaks.push([c.y,n.y]);
    if(c.ch==='\u3001'||stack.length||n.y<=c.y||(reviewed&&!expected.has(i+1)))
     sentenceErrors.push({text:el.textContent.slice(0,100),end:c.ch,next:n.ch,unexpectedBreak:true});
   }
   if(expected.has(i+1)&&!explicit)
    sentenceErrors.push({text:el.textContent.slice(0,100),end:c.ch,next:n.ch,missingReviewedBreak:true});
  }
 }
 let ss=[...lines.values()].map(row=>row.sort((a,b)=>a[0]-b[0]).map(x=>x[1]).join('')).filter(Boolean);
 ss.forEach((l,i)=>{
  if('、。，．！？）］｝〉》」』】〕〗〙〛!?.,:;)]}'.includes(l[0])&&i>0)punct.push({line:l,body:el.textContent.slice(0,65)});
  if('（［｛〈《「『【〔〖〘〚([{'.includes(l.at(-1))&&i<ss.length-1)punct.push({line:l,body:el.textContent.slice(0,65)});
 });
 if(ss.length>1&&ss.at(-1).length<=1)orphans.push({lines:ss,body:el.textContent.slice(0,65)});
}
return {sentenceBreaks,sentenceErrors,over,bad,split,punct,orphans,count,exact,autoPhrase:CSS.supports('word-break','auto-phrase'),copyBreak:document.querySelector('.copy p')?getComputedStyle(document.querySelector('.copy p')).wordBreak:null}}"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--term', action='append', default=[], help='Additional required phrase regression (must exist on a page)')
    parser.add_argument('--report', type=Path, help='Optional JSON report output path')
    parser.add_argument('--browser', help='Browser executable; defaults to installed Edge or Playwright Chromium')
    args = parser.parse_args()
    terms = sorted(set(_JP_TERMS) | set(args.term) | {'アイラ島'})
    files = sorted((root/'public').rglob('*.html'))
    if not files:
        raise RuntimeError('No public HTML files; generate the site before auditing')
    edge = Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe'
    browser = args.browser or (str(edge) if edge.is_file() else None)
    issues = []
    found = {}
    totals = {}
    sentences = {}
    with sync_playwright() as p:
        options = dict(headless=True, args=['--no-first-run','--disable-background-networking'])
        if browser:
            options['executable_path'] = browser
        b = p.chromium.launch(**options)
        for mode in ('native', 'fallback'):
            count = 0
            sentence_count = 0
            for w in WIDTHS:
                pg = b.new_page(viewport={'width':w,'height':1000})
                pg.route(re.compile('^https?://'),lambda route:route.abort())
                for f in files:
                    pg.goto(f.as_uri(),wait_until='load')
                    pg.locator('img').evaluate_all("(images)=>images.forEach(i=>i.loading='eager')")
                    pg.wait_for_function("Array.from(document.images).every(i=>i.complete)",timeout=15000)
                    if mode == 'fallback':
                        pg.add_style_tag(content='main,main *{word-break:normal!important}')
                    data=pg.evaluate(js, dict(terms=terms,plan=_EDITORIAL_PLAN))
                    count += data['count']
                    sentence_count += len(data['sentenceBreaks'])
                    for term, ys in data['exact']:
                        found[term] = found.get(term,0)+1
                    failures = data['over']>1 or data['bad'] or data['split'] or data['punct'] or data['orphans'] or data['sentenceErrors']
                    if f.name=='index.html':
                        expected = 'normal' if mode=='fallback' or not data['autoPhrase'] else 'auto-phrase'
                        failures = failures or data['copyBreak']!=expected
                    print(mode,w,f.relative_to(root),'units',data['count'],'over',data['over'],'split',len(data['split']),'punct',len(data['punct']),'orphans',len(data['orphans']),'editorial breaks',len(data['sentenceBreaks']),'editorial errors',len(data['sentenceErrors']),flush=True)
                    if failures:
                        issues.append((mode,w,str(f.relative_to(root)),data))
                pg.close()
            totals[mode] = count
            sentences[mode] = sentence_count
        b.close()
    missing = sorted(set(args.term+['アイラ島'])-set(found))
    result = dict(pages=len(files), screens=len(files)*len(WIDTHS)*2, totals=totals, sentences=sentences, issues=issues, required_terms_missing=missing, seen_terms=found)
    if args.report:
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print('SUMMARY',json.dumps({**result,'issues':len(issues),'seen_terms':len(found)},ensure_ascii=False),flush=True)
    if issues:
        print(json.dumps(issues,ensure_ascii=False)[:20000])
    return int(bool(issues or missing))

if __name__ == '__main__':
    raise SystemExit(main())
