#!/usr/bin/env python3
"""Validate the Drive CSV snapshot and generate its read-only JSON projections.
Usage: python3 tools/catalog.py /path/to/artwork_catalog.csv --output discovery
No network, credentials, image modifications, or independent catalog edits.
"""
import argparse,csv,hashlib,json,math,re
from pathlib import Path
ALLOWED={'available','sold','reserved','not_for_sale','needs_review'}
def positive(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0

def validate(record):
    assert record.get('id') and record.get('title'), 'Identity and title required'
    assert record['availability'] in ALLOWED, 'Invalid availability'
    d=record.get('dimensions')
    assert d is None or (positive(d['width']) and positive(d['height']) and d.get('unit')=='in'), 'Invalid physical dimensions'
    p=record.get('priceCents');assert p is None or type(p) is int and p>0,'Invalid USD cents'
    assert isinstance(record.get('tags'),dict),'Structured tags required'
    for field in ('subjects','visual','mood','placement','gifts'):
        assert isinstance(record['tags'].get(field),list) and all(isinstance(t,str) and len(t)<=80 for t in record['tags'][field]), 'Invalid tags'
    return record

def public_id(canonical_id):
    return 'wi-'+hashlib.sha256(canonical_id.encode()).hexdigest()[:16]

def detail_path(record):
    provided=record.get('detailPage') or ''
    if re.fullmatch(r'/paintings/[a-z0-9-]+\.html',provided):return provided
    existing=record.get('websiteUrl') or ''
    if re.fullmatch(r'/paintings/[a-z0-9-]+\.html',existing):return existing
    return '/paintings/artwork-'+hashlib.sha256(record['id'].encode()).hexdigest()[:16]+'.html'

def project(record):
    validate(record)
    keys=('id','title','japanese','romaji','dimensions','priceCents','medium','availability','type','collections','tags','websiteUrl','image','alt','ippukuEligible','dateAdded','titleStatus','aliases','imageNote')
    public={key:record.get(key) for key in keys}
    rules=json.loads((Path(__file__).resolve().parents[1]/'discovery/collections.json').read_text())['collections']
    labels=[rule['label'] for rule in rules if any(value in (record.get('collections')or[]) for value in rule.get('collections',[])) or any(value in record['tags'].get(field,[]) for field in ('subjects','visual','mood') for value in rule.get(field,[]))]
    public['collections']=list(dict.fromkeys((record.get('collections')or[])+labels))
    url=record.get('purchaseUrl') or ''
    if record['availability']=='available' and type(record.get('priceCents')) is int and re.fullmatch(r'https://buy\.stripe\.com/[A-Za-z0-9_]+',url):public['purchaseUrl']=url
    public['id']=public_id(record['id'])
    public['websiteUrl']=record.get('websiteUrl') if re.fullmatch(r'/paintings/[a-z0-9-]+\.html',record.get('websiteUrl') or '') else '/gallery/?artwork='+public['id']
    public['detailPage']=detail_path(record)
    return public

def from_row(row):
    d=re.fullmatch(r'(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)',row['dimensions'])
    try:price=round(float(row['recorded_price'])*100)
    except (ValueError,TypeError):price=None
    record=dict(id=row.get('canonical_artwork_id') or row['drive_id'],title=row['english_title'],japanese=row['japanese_title'] or None,romaji=row.get('romaji') or None,dimensions={'width':float(d[1]),'height':float(d[2]),'unit':'in'} if d else None,priceCents=price,medium=row['medium'] or None,availability=row.get('authoritative_availability') or 'needs_review',type=row.get('artwork_type') or 'original',collections=json.loads(row.get('collections_json') or '[]'),tags=json.loads(row.get('tags_json') or '{"subjects":[],"visual":[],"mood":[],"placement":[],"gifts":[]}'),websiteUrl=row.get('public_url'),image=row.get('public_photo'),alt=row.get('alt_text'),ippukuEligible=row.get('ippuku_eligible')=='YES',dateAdded=row.get('date_added') or None,created=row.get('artist_created_date') or None,recordRole=row.get('record_role') or 'primary',publicationHold=row.get('publication_hold')=='YES' or json.loads(row.get('processing_json') or '{}').get('publication_hold') is True)
    for key,value in json.loads(row.get('manual_overrides_json') or '{}').items():
        if key in {'title','japanese','romaji','dimensions','priceCents','medium','availability','type','collections','tags','alt','ippukuEligible'}:
            if key!='availability' or record['availability']!='sold':record[key]=value
    provenance=json.loads(row.get('metadata_provenance_json') or '{}')
    record['titleStatus']=provenance.get('title',{}).get('status','recorded')
    record['aliases']=provenance.get('title_aliases',[])
    record['imageNote']='Recovered photograph from the studio book archive.' if provenance.get('book_recovery') else ('Recovered photograph from the studio website archive.' if provenance.get('historical_web_recovery') else None)
    record['purchaseUrl']=json.loads(row.get('platform_ids_json') or '{}').get('stripe_payment_url')
    return validate(record)

def generate(source,output,machine_output=None):
    with Path(source).open(encoding='utf-8-sig',newline='') as source_file:rows=list(csv.DictReader(source_file))
    records=[];seen=set()
    ids=[row['drive_id'] for row in rows]
    assert all(ids) and len(set(ids))==len(ids), 'Missing or duplicate permanent artwork ID'
    for row in rows:
        if row.get('record_role') in ('alias','excluded'):continue
        if not row['english_title'].strip() and not json.loads(row.get('manual_overrides_json') or '{}').get('title'):continue
        record=from_row(row);assert record['id'] not in seen,'Duplicate permanent ID';seen.add(record['id']);records.append(record)
    # Historical title fields can contain condition notes. Hold affected records
    # rather than publishing operational text as part of an official title.
    def public_eligible(record):
        return bool(record['image']) and not record.get('publicationHold') and not re.search(r'\b(ripped|torn|damaged|production|unconfirmed|needs.review)\b', (record.get('title') or '')+' '+(record.get('japanese') or ''),re.I)
    public=[project(r) for r in records if public_eligible(r)]
    assert len({r['id'] for r in public})==len(public),'Public identifier collision'
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(Path(source).read_bytes()).hexdigest()
    publicdoc={'schemaVersion':1,'sourceDigest':digest,'availabilityPolicy':'Unknown inventory cannot be purchased from discovery','artworks':public}
    (output/'index.json').write_text(json.dumps(publicdoc,ensure_ascii=False,separators=(',',':'))+'\n')
    if machine_output:
        detailed=[]
        aliases=[]
        for row in rows:
            if row.get('record_role') in ('alias','excluded'):
                aliases.append({'source_drive_id':row['drive_id'],'canonical_artwork_id':row.get('canonical_artwork_id') or None,'status':row['record_role'],'reason':row.get('publication_hold_reason'),'source_filename':row['original_filename'],'source_revision':row.get('source_sha256') or None})
                continue
            if not row['english_title'].strip() and not json.loads(row.get('manual_overrides_json') or '{}').get('title'):continue
            record=from_row(row)
            record.update(drive_id=row['drive_id'],original_filename=row['original_filename'],source_folder=row.get('source_folder') or None,source_revision=row.get('source_sha256') or None,provenance=json.loads(row.get('metadata_provenance_json') or '{}'),manualOverrides=json.loads(row.get('manual_overrides_json') or '{}'),processing={**json.loads(row.get('processing_json') or '{}'),'public_projection':'eligible' if public_eligible(record) else 'held'},source_quality=row.get('source_quality') or None,condition_review=json.loads(row.get('condition_review_json') or '{}'),platforms=json.loads(row.get('platform_ids_json') or '{}'))
            record['publicId']=public_id(record['id']);detailed.append(record)
        Path(machine_output).write_text(json.dumps({'schemaVersion':1,'readOnly':True,'authority':'Existing authenticated Drive artwork_catalog.csv; identity is recorded in the owner runtime private configuration','sourceDigest':digest,'records':detailed,'sourceAliases':aliases,'unresolvedRows':[row for row in rows if not row['english_title'].strip() and not json.loads(row.get('manual_overrides_json') or '{}').get('title')]},ensure_ascii=False,indent=2)+'\n')

    return {'source_sha256':digest,'rows':len(rows),'valid_records':len(records),'source_aliases':sum(row.get('record_role') in ('alias','excluded') for row in rows),'public_original_photos':len(public)}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('source');parser.add_argument('--output',default='discovery');parser.add_argument('--machine-output');args=parser.parse_args();print(json.dumps(generate(args.source,args.output,args.machine_output)))
