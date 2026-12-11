#!/usr/bin/env python3
"""Prepare the website derivative for an eligible canonical original record.
The existing upload agent calls this inside search-index preparation, not a new job.
"""
import argparse,hashlib,json,os,tempfile
from pathlib import Path
from PIL import Image,ImageOps

def prepare(source,record,root):
    source=Path(source);root=Path(root);raw=source.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    if digest!=record.get('source_revision'):raise ValueError('Wrong original source bytes')
    if record.get('recordRole','primary')!='primary' or record.get('publicationHold') or record.get('processing',{}).get('public_projection')=='held':raise ValueError('Held/alias record cannot create a public image')
    if record.get('type')!='original':raise ValueError('Original-artwork derivative only')
    name=hashlib.sha256(record['id'].encode()).hexdigest()[:16]+'.jpg';target=root/'discovery/photos'/name
    if source.resolve()==target.resolve():raise ValueError('Cannot overwrite original')
    with Image.open(source) as original:
        if original.mode not in ('RGB','L'):raise ValueError('Non-RGB/gray source needs a reviewed color/transparency conversion')
        profile=original.info.get('icc_profile') if original.mode=='RGB' else None
        image=ImageOps.exif_transpose(original).convert('RGB');image.thumbnail((900,900),Image.Resampling.LANCZOS);size=image.size
        target.parent.mkdir(parents=True,exist_ok=True);handle,tmp=tempfile.mkstemp(prefix='.photo-',suffix='.jpg',dir=target.parent);os.close(handle)
        try:
            image.save(tmp,'JPEG',quality=88,optimize=True,icc_profile=profile)
            with Image.open(tmp) as check:
                if check.getexif() or max(check.size)>900:raise ValueError('Unsafe derivative metadata/dimensions')
            os.replace(tmp,target)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise RuntimeError('Source changed while preparing derivative')
    return {'image':'/discovery/photos/'+name,'width':size[0],'height':size[1],'source_sha256':digest,'derivative_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'original_unchanged':True,'exif_removed':True}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source',required=True);parser.add_argument('--record',required=True);parser.add_argument('--root',default='.');args=parser.parse_args();print(json.dumps(prepare(args.source,json.loads(Path(args.record).read_text()),args.root),indent=2))
