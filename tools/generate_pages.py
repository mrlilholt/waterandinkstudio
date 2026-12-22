#!/usr/bin/env python3
"""Generate public detail pages only from the validated public catalog projection.
Existing artist-reviewed /paintings/title.html pages are never overwritten.
New URLs derive from permanent IDs, so later title corrections keep their URLs.
"""
import argparse,hashlib,html,json,re
from pathlib import Path
from PIL import Image

from catalog import detail_path as page_path
from artist_identity import DISPLAY,PERSON
from artwork_structured_data import artwork_data

def update_curated_purchase(path, work):
    """Update only the verified commerce block on existing artist-reviewed pages."""
    if work.get('availability')!='available' or not work.get('purchaseUrl'):return False
    if not re.fullmatch(r'https://buy\.stripe\.com/[A-Za-z0-9_]+',work['purchaseUrl']):raise ValueError('Verified Stripe URL required')
    if type(work.get('priceCents'))is not int or work['priceCents']<=0:raise ValueError('Confirmed price required')
    source=path.read_text();start='<!-- studio-purchase-start -->';end='<!-- studio-purchase-end -->'
    block=f'{start}<p class="meta">Available. <a href="{html.escape(work["purchaseUrl"],quote=True)}" target="_blank" rel="noopener noreferrer">Purchase · ${work["priceCents"]/100:g}</a></p>{end}'
    if start in source:updated=re.sub(re.escape(start)+'.*?'+re.escape(end),lambda m:block,source,count=1,flags=re.S)
    else:
        old='<p class="meta">For current availability and purchase inquiries, contact the studio.</p>'
        if old not in source:raise ValueError('Curated page purchase placement requires review: '+str(path))
        updated=source.replace(old,block,1)
    if updated==source:return False
    path.write_text(updated);return True

def generate(index,root):
    root=Path(root);works=json.loads(Path(index).read_text())['artworks'];written=[]
    for work in works:
        target=page_path(work);path=root/target.lstrip('/')
        if path.exists() and not path.name.startswith('artwork-'):
            update_curated_purchase(path,work)
            continue
        esc=lambda value:html.escape(str(value or ''),quote=True)
        d=work.get('dimensions');size=f"{d['width']:g} × {d['height']:g} inches" if d else 'Physical dimensions awaiting confirmation'
        price=f"Recorded price: USD {work['priceCents']/100:g}" if isinstance(work.get('priceCents'),int) else 'Price awaiting confirmation'
        status='Sold. This painting remains in the archive.' if work['availability']=='sold' else ('Available. Original artwork.' if work['availability']=='available' else 'Please ask the studio for purchase details.')
        purchase=f'<p><a class="quiet-button" href="{esc(work["purchaseUrl"])}" target="_blank" rel="noopener noreferrer">Purchase · ${work["priceCents"]/100:g}</a></p>' if work['availability']=='available' and work.get('purchaseUrl') else ''
        with Image.open(root/work['image'].lstrip('/')) as photo:width,height=photo.size
        ld=artwork_data(work,target,width,height)
        structured=json.dumps(ld,ensure_ascii=False).replace('<','\\u003c')
        content=f'''<!-- generated: Water & Ink catalog v1 -->
<!doctype html><html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/><meta name="robots" content="index,follow"/><meta name="referrer" content="no-referrer"/><title>{esc(work['title'])}{(' | '+esc(work['japanese'])) if work.get('japanese') else ''} | Water &amp; Ink Studio</title><meta name="description" content="{esc(work['alt'])}"/><link rel="canonical" href="https://waterandinkstudio.netlify.app{target}"/><link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Fraunces:opsz,wght@9..144,400;9..144,500&family=Zen+Kaku+Gothic+New:wght@400;500&display=swap" rel="stylesheet"/><link rel="stylesheet" href="/styles.css?v=5"/><link rel="stylesheet" href="/discovery/discovery.css"/><script type="application/ld+json">{structured}</script></head><body><main class="discovery-shell"><nav class="discovery-nav" aria-label="Studio navigation"><a href="/">Water &amp; Ink Studio</a><a href="/gallery/">Works</a><a href="/exhibitions/">Exhibitions</a><a href="/ippuku/">Ippuku</a></nav><div class="discovery-detail"><img src="{esc(work['image'])}" alt="{esc(work['alt'])}" width="{width}" height="{height}"/><div><p class="eyebrow">Original artwork photograph</p><h1>{esc(work['title'])}{('<span lang="ja">'+esc(work['japanese'])+'</span>') if work.get('japanese') else ''}</h1>{('<p>Archive working title</p>') if work.get('titleStatus')=='archive_working_title' else ''}{('<p>'+esc(work['imageNote'])+'</p>') if work.get('imageNote') else ''}<p>{esc(work.get('medium') or 'Medium awaiting confirmation')}<br/>{size}<br/>{price}</p><p>{status}</p>{purchase}<p><a class="quiet-link" href="mailto:waterandinkstudio@gmail.com">Ask the studio about this painting</a></p><p><a class="quiet-link" href="/gallery/?artwork={esc(work['id'])}">Related discoveries</a></p></div></div><footer>© {esc(DISPLAY)}</footer></main></body></html>'''
        path.parent.mkdir(exist_ok=True,parents=True);path.write_text(content);written.append(target)
    active={str((root/path.lstrip('/')).resolve()) for path in written}
    for stale in (root/'paintings').glob('artwork-*.html'):
        if str(stale.resolve()) not in active and '<!-- generated: Water & Ink catalog v1 -->' in stale.read_text():
            stale.write_text('<!-- generated: Water & Ink catalog v1 -->\n<!doctype html><html lang="en"><head><meta charset="utf-8"/><meta name="robots" content="noindex,follow"/><title>Artwork review | Water &amp; Ink Studio</title></head><body><main><h1>Artwork details are being reviewed.</h1><p><a href="/gallery/">Explore the collection</a></p></main></body></html>')
    from generate_identity import generate as generate_identity
    generate_identity(root)
    if (root/'discovery/navigation.json').exists():
        from generate_site_chrome import generate as generate_site_chrome
        generate_site_chrome(root)
    # Include only real, indexable HTML pages. Pending permission pages and
    # stale artwork review stubs remain outside the sitemap.
    urls=[]
    for page in sorted(root.rglob('*.html')):
        if '.git' in page.parts:continue
        text=page.read_text()
        relative=page.relative_to(root).as_posix()
        if 'noindex' in text or relative=='store-setup.html' or re.fullmatch(r'google[a-f0-9]+\.html',relative):continue
        if relative=='index.html':relative=''
        elif relative.endswith('/index.html'):relative=relative[:-10]
        urls.append('https://waterandinkstudio.netlify.app/'+relative)
    sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+html.escape(url)+'</loc></url>\n' for url in urls)+'</urlset>\n'
    (root/'sitemap.xml').write_text(sitemap)
    return written

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--index',default='discovery/index.json');p.add_argument('--root',default='.');a=p.parse_args();print(json.dumps({'generated':generate(a.index,a.root)}))
