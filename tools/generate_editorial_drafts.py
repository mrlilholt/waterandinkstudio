#!/usr/bin/env python3
"""Generate private, factual Etsy metadata review drafts. Never calls Etsy."""
import argparse,json,datetime
from pathlib import Path
from artist_identity import DISPLAY

def drafts(machine,index):
    private={r['publicId']:r for r in machine['records']}
    result=[]
    for work in index['artworks']:
        record=private[work['id']];tags=['original artwork']
        for subject in work['tags']['subjects']:
            tag=subject+' art'
            if len(tag)<=20 and tag not in tags:tags.append(tag)
        if 'monochrome'in work['tags']['visual']:tags.append('monochrome art')
        tags=list(dict.fromkeys(tags))[:13]
        opening=work['title']+(' (archive working title)'if work.get('titleStatus')=='archive_working_title'else'')
        if work.get('japanese'):opening+=' / '+work['japanese']
        opening+='.'
        if work.get('medium'):opening+=' '+work['medium']+'.'
        opening+=' Depicted forms: '+', '.join(work['tags']['subjects'])+'.'if work['tags']['subjects']else''
        opening+=' Artist: '+DISPLAY+'.'
        result.append({'artwork_id':record['id'],'public_id':work['id'],'official_title':work['title'],'japanese':work.get('japanese'),'title_status':work.get('titleStatus'),'status':'DRAFT_ONLY; verify existing Etsy identity, inventory and missing physical facts before editing','tags':tags,'description_opening':opening,'photo_note':work.get('imageNote')or'Use the reviewed artwork photograph; preserve original bytes privately and remove private image metadata from any derivative.','availability':work['availability'],'dimensions':work['dimensions'],'medium':work.get('medium')})
    return {'date':datetime.date.today().isoformat(),'no_listing_creation':True,'no_fees':True,'sourceDigest':machine['sourceDigest'],'artist':DISPLAY,'drafts':result}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',required=True);p.add_argument('--index',default='discovery/index.json');p.add_argument('--output',required=True,help='Private output path outside the public repository');a=p.parse_args();output=Path(a.output).resolve();repo=Path(__file__).resolve().parents[1]
    if output==repo or repo in output.parents:p.error('Drafts include private canonical IDs and must stay outside the public repository')
    result=drafts(json.loads(Path(a.catalog).read_text()),json.loads(Path(a.index).read_text()));output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'drafts':len(result['drafts']),'sourceDigest':result['sourceDigest'],'listing_changes':0,'fees':0}))
