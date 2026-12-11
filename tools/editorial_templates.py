#!/usr/bin/env python3
"""Render factual editorial starting points using the central artist identity.
Outputs drafts only; never sends, schedules, or edits historical publications.
"""
import argparse,json
from pathlib import Path
from artist_identity import DISPLAY,IDENTITY

def render(kind,work=None):
    if kind=='signature':return f"{DISPLAY}\nWater & Ink Studio\n{IDENTITY['email']}"
    if kind=='book-credit':return DISPLAY
    if kind in ('bio','press'):
        return f"{DISPLAY} is the artist behind Water & Ink Studio. Explore the studio's original artwork at https://waterandinkstudio.netlify.app/gallery/."
    if not work:raise ValueError('Caption requires a canonical public artwork record')
    title=work['title'];japanese=work.get('japanese');label=' (archive working title)' if work.get('titleStatus')=='archive_working_title' else ''
    lines=[title+label]
    if japanese:lines.append(japanese)
    lines.extend(['',DISPLAY])
    if work.get('imageNote'):lines.extend(['',work['imageNote']])
    lines.extend(['','https://waterandinkstudio.netlify.app/gallery/?artwork='+work['id']])
    return '\n'.join(lines)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('kind',choices=['signature','bio','press','book-credit','caption']);parser.add_argument('--artwork',help='Public artwork ID from the current index');parser.add_argument('--index',default=str(Path(__file__).resolve().parents[1]/'discovery/index.json'));args=parser.parse_args();work=None
    if args.kind=='caption':
        works=json.loads(Path(args.index).read_text())['artworks'];work=next((w for w in works if w['id']==args.artwork),None)
        if work is None:parser.error('--artwork must identify a current public artwork')
    print(render(args.kind,work))
