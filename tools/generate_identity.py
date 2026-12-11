#!/usr/bin/env python3
"""Bake the central identity into static HTML, preserving artwork and external URLs."""
import html,json,re
from pathlib import Path
from artist_identity import DISPLAY,PERSON
def structured(value):
    if isinstance(value,list):return [structured(x) for x in value]
    if not isinstance(value,dict):return value
    value={k:structured(v) for k,v in value.items()}
    if value.get('@type')=='Person' and value.get('name') in ['Addison Lilholt','Kinoko Mori']:
        value.update(PERSON)
    return value
def generate(root):
    changed=[]
    pattern=r'Addison Lilholt(?:, also known as Kinoko Mori| &amp; Kinoko Mori| & Kinoko Mori| \| Kinoko Mori)?(?: \| 森キノコ)?'
    for path in Path(root).rglob('*.html'):
        if '.git' in path.parts or path.name.startswith('google'):continue
        old=path.read_text();parts=re.split(r'(<script\b[^>]*>.*?</script>)',old,flags=re.S|re.I)
        for i,part in enumerate(parts):
            if part.lower().startswith('<script'):
                if re.search(r'type=["\']application/ld\+json',part):
                    part=re.sub(r'(?<=>)(.*)(?=</script>)',lambda m:json.dumps(structured(json.loads(m[1])),ensure_ascii=False).replace('<','\\u003c'),part,flags=re.S)
            else:part=re.sub(pattern,DISPLAY,part)
            parts[i]=part
        text=''.join(parts)
        # Every actual HTML page carries attribution even without JavaScript.
        if '<footer' not in text:
            text=text.replace('</body>','<footer><p>© '+html.escape(DISPLAY)+'</p></footer></body>')
        elif not re.search(r'<footer\b[^>]*>.*?'+re.escape(DISPLAY),text,re.S):
            text=text.replace('</footer>','<p>© '+html.escape(DISPLAY)+'</p></footer>')
        if text!=old:path.write_text(text);changed.append(str(path))
    return changed
if __name__=='__main__':print(json.dumps({'updated':len(generate(Path(__file__).resolve().parents[1]))}))
