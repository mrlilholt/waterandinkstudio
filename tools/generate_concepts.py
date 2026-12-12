#!/usr/bin/env python3
"""Render the vocabulary page from the same sourced pool used by Ippuku."""
import html,json,re
from pathlib import Path

def generate(root):
    root=Path(root);doc=json.loads((root/'discovery/concepts.json').read_text());entries=[c for c in doc['concepts'] if c.get('reviewed')]
    esc=lambda text:html.escape(str(text),quote=True)
    assert len({c['id'] for c in entries})==len(entries)
    for c in entries:
        assert re.fullmatch('[a-z-]+',c['id']) and c['source'].startswith('https://') and c['href'].startswith('/')
    articles=''.join(f'<article id="{esc(c["id"])}"><h2><span lang="ja">{esc(c["japanese"])}</span> · {esc(c["reading"])}</h2><p>{esc(c["meaning"])} {esc(c["note"])}</p><p><a class="quiet-link" href="{esc(c["href"])}">{esc(c["linkText"])}</a></p><p class="discovery-count">Meaning: <a href="{esc(c["source"])}">{esc(c["sourceLabel"])}</a></p></article>' for c in entries)
    path=root/'vocabulary/index.html';s=path.read_text();start=s.index('<div id="discovery-content">');end=s.index('<footer>',start)
    content='<div id="discovery-content"><h1>A few words.</h1><p>These short definitions offer a starting point. Their meaning depends on context.</p><div class="notes-list">'+articles+'</div></div>'
    path.write_text(s[:start]+content+s[end:])
    from generate_identity import generate as generate_identity
    generate_identity(root)
    if (root/'discovery/navigation.json').exists():
        from generate_site_chrome import generate as generate_site_chrome
        generate_site_chrome(root)
    return len(entries)
if __name__=='__main__':print(json.dumps({'reviewed_concepts':generate(Path(__file__).resolve().parents[1])}))
