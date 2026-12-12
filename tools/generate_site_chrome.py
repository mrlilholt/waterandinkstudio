#!/usr/bin/env python3
"""Bake shared public navigation and the original-photo hero from existing records."""
import html,json,re
from pathlib import Path
NAV_VERSION=3

def generate(root):
    root=Path(root);esc=lambda x:html.escape(str(x),quote=True)
    links=json.loads((root/'discovery/navigation.json').read_text())['links']
    menu=''.join('<a href="'+esc(x['href'])+'"'+(' target="_blank" rel="noopener noreferrer"'if x['href'].startswith('https://')else'')+'>'+esc(x['label'])+'</a>'for x in links)
    nav='<nav class="public-navigation" aria-label="Main navigation"><a class="navigation-brand" href="/">Water &amp; Ink Studio</a><a href="/gallery/">Works</a><a href="/ippuku/">Ippuku</a><div class="public-menu"><button class="public-menu-toggle" type="button" aria-expanded="false" aria-controls="studio-menu-links">Menu</button><div class="public-menu-links" id="studio-menu-links" hidden>'+menu+'</div></div><noscript><div class="navigation-fallback">'+menu+'</div></noscript></nav>'
    changed=[]
    for path in root.rglob('*.html'):
        if '.git'in path.parts or path.name.startswith('google'):continue
        old=path.read_text()
        if re.search(r'noindex',old)or path.name=='store-setup.html':continue
        text=re.sub(r'<button class="menu-toggle"[^>]*>.*?</button>','',old,flags=re.S)
        text,n=re.subn(r'<nav\b[^>]*(?:aria-label="(?:Main navigation|Studio navigation)"|class="public-navigation")[^>]*>.*?</nav>',nav,text,flags=re.S)
        if not n:text=text.replace('<body>','<body>'+nav,1)
        text=re.sub(r'(/?styles\.css)\?v=\d+',r'\1?v=7',text)
        if '/site-navigation.css'not in text:text=text.replace('</head>','<link rel="stylesheet" href="/site-navigation.css"/></head>')
        if '/site-navigation.js'not in text:text=text.replace('</body>','<script src="/site-navigation.js" defer></script></body>')
        text=re.sub(r'(/site-navigation\.(?:css|js))(?:\?v=\d+)?',lambda m:m[1]+'?v='+str(NAV_VERSION),text)
        if text!=old:path.write_text(text);changed.append(str(path))
    works=json.loads((root/'discovery/index.json').read_text())['artworks'];by={x['id']:x for x in works}
    selected=json.loads((root/'discovery/hero-selection.json').read_text())['artworkIds']
    pool=[by[x]for x in dict.fromkeys(selected)if x in by and by[x]['type']=='original'and by[x]['image'].startswith('/discovery/photos/')]
    if not pool:pool=[w for w in works if w['type']=='original'and w['image'].startswith('/discovery/photos/')][:1]
    photos=[{key:w[key]for key in ['id','title','image','alt']}for w in pool]
    for w in photos:w['href']='/gallery/?artwork='+w['id']
    (root/'discovery/hero.json').write_text(json.dumps({'artworks':photos},ensure_ascii=False,separators=(',',':'))+'\n')
    path=root/'index.html';text=path.read_text()
    if photos:
        first=photos[0];hero='<div class="hero-art" aria-label="Original artwork photographs"><div class="hero-photo-frame"><img class="hero-photo is-current" src="'+esc(first['image'])+'" alt="'+esc(first['alt'])+'" width="900" height="900" fetchpriority="high"/></div><div class="hero-art-controls"><a class="hero-art-link" href="'+esc(first['href'])+'">View artwork ↗</a><span><button class="hero-pause" type="button" hidden>Pause</button><button class="hero-next" type="button" hidden>Next</button></span></div></div>'
    else:hero='<div class="hero-art"><a href="/gallery/">Explore the works</a></div>'
    text=re.sub(r'<div class="hero-art".*?(?=<p class="hero-index")',hero+'\n        ',text,flags=re.S)
    text=re.sub(r'<p class="hero-index"[^>]*>.*?</p>','<p class="hero-index" aria-hidden="true">01 / '+str(len(photos)).zfill(2)+'</p>',text)
    if '/discovery/hero-rotation.js'not in text:text=text.replace('</body>','<script type="module" src="/discovery/hero-rotation.js"></script></body>')
    text=text.replace('src="/discovery/hero.js"','src="/discovery/hero.js?v=1"').replace('src="/discovery/hero-rotation.js"','src="/discovery/hero-rotation.js?v=1"')
    path.write_text(text)
    return {'navigation_pages':len(changed),'hero_photographs':len(photos)}

if __name__=='__main__':print(json.dumps(generate(Path(__file__).resolve().parents[1])))
