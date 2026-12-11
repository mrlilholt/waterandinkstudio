#!/usr/bin/env python3
"""Generate public manifests from the EXISTING private content-approval ledger.
Does not copy/upload photographs, infer consent or accept a license. The owner
prepares only approved derivatives at the agreed public paths, then verifies.
"""
import argparse,hashlib,json,re
from PIL import Image
from pathlib import Path

def generate(ledger,catalog,root):
    ledger_path=Path(ledger);root=Path(root).resolve()
    if ledger_path.resolve().is_relative_to(root):raise ValueError('Keep the private approval ledger outside the public repository')
    ledger=json.loads(ledger_path.read_text());catalog=json.loads(Path(catalog).read_text());by_id={r['id']:r for r in catalog['records']};out={}
    def proof(value):
        path=Path(value or '')
        if not path.is_file() or not path.stat().st_size or path.resolve().is_relative_to(root):raise ValueError('Actual private approval evidence must stay outside the public repository')
    for kind in ['wallpapers','collectors']:
        source=ledger.get(kind,{})
        doc={'version':1,'items':[]}
        if kind=='wallpapers':
            doc.update(termsApproved=source.get('termsApproved')is True,terms=source.get('terms','')if source.get('termsApproved')is True else '')
            if doc['termsApproved']:
                if not doc['terms'].strip():raise ValueError('Artist-approved personal-use terms required')
                proof(source.get('privateTermsApprovalEvidence'))
        for item in source.get('items',[]):
            if item.get('approved')is not True:continue
            if kind=='wallpapers' and not doc['termsApproved']:continue
            if kind=='collectors' and not all(item.get(key)is True for key in ['consentReviewed','photographerPermission','collectorPermission','websiteConsent']):continue
            if kind=='collectors':proof(item.get('privateConsentEvidence'))
            proof(item.get('privateApprovalEvidence'))
            work=by_id[item['artwork_id']]
            public={'approved':True,'artworkId':work['publicId'],'title':work['title'],'japanese':work.get('japanese'),'alt':item['alt'],'preview':item['preview'],'caption':item.get('caption','')if item.get('captionApproved')is True else''}
            fields=['preview','download']if kind=='wallpapers'else['preview']
            for field in fields:
                value=item[field]
                if not re.fullmatch('/assets/'+kind+r'/[a-z0-9-]+\.(jpg|jpeg|png|webp)',value):raise ValueError('Unsafe public derivative path')
                path=root/value.lstrip('/')
                if not path.is_file() or not path.resolve().is_relative_to(root):raise ValueError('Approved derivative missing or outside public assets')
                if hashlib.sha256(path.read_bytes()).hexdigest()!=item.get('fileHashes',{}).get(field):raise ValueError('Derivative differs from the exact approved image')
                with Image.open(path)as image:
                    if image.getexif() or any(k in image.info for k in ['exif','xmp','XML:com.adobe.xmp','comment']):raise ValueError('Private image metadata must be removed')
                    if max(image.size)>(1920 if kind == 'wallpapers' else 1600):raise ValueError('Approved derivative exceeds public resolution limit')
                public[field]=value
            if kind=='wallpapers':
                original=Path(item.get('sourcePath',''))
                if not original.is_file() or hashlib.sha256(original.read_bytes()).hexdigest()!=work.get('source_revision'):raise ValueError('Verified private artwork source required')
                with Image.open(original)as master,Image.open(root/item['download'].lstrip('/'))as derivative:
                    if derivative.width*derivative.height>=master.width*master.height:raise ValueError('Do not release original-resolution artwork')
            if kind=='collectors':public.update(consentReviewed=True,credit=(item.get('credit')if item.get('creditApproved')is True else None)or'Shared with permission. Collector unnamed.')
            doc['items'].append(public)
        out[kind]=doc
    for kind,doc in out.items():(root/'discovery'/(kind+'.json')).write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
    return {kind:len(doc['items'])for kind,doc in out.items()}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--ledger',required=True);parser.add_argument('--catalog',required=True);parser.add_argument('--root',default='.');args=parser.parse_args();print(json.dumps(generate(args.ledger,args.catalog,args.root)))
