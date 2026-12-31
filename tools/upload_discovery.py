"""Discovery stage adapter for the EXISTING upload runtime, not a new scheduler.
Call advance(state, record, adapters) with the existing persistent state and
existing authenticated Drive/catalog/site functions. Persist the returned state
atomically after every callback. No automatic Etsy or social scheduling here.
"""
import copy,hashlib,json,re
from pathlib import Path
from catalog import validate,project
WORKFLOW_STAGES=('detect','filename','identity','duplicate_check','visual_analysis','metadata','drive_description','drive_search','catalog','search_index','mockup','website_listing','book','instagram','pinterest','discovery_search','related','ippuku','verification')
STAGES=('identity','visual_analysis','drive_description','catalog','search_index','projection_verification')

def parse_filename(filename):
    stem=re.sub(r'\.(?:jpe?g|png|webp|heic|tiff?)$','',filename,flags=re.I)
    notes=[]
    suffix=re.search(r'\s*\((damage during production|SOLD - do not create a stripe listing)\)\s*$',stem,re.I)
    if suffix:
        notes.append(suffix[1]);stem=stem[:suffix.start()].rstrip()
    if re.search(r'\s*-\s*sold\s*$',stem,re.I):
        notes.append('SOLD');stem=re.sub(r'\s*-\s*sold\s*$','',stem,flags=re.I).rstrip()
    stem=stem.replace('\\n','\n')
    m=re.search(r'\s*[-–—]\s*(\d+(?:\.\d+)?)\s*(?:inches|inch|in|["″])?\s*(?:x|×|\*)\s*(\d+(?:\.\d+)?)\s*(?:inches|inch|in|["″])?\s*[-–—]\s*\$?\s*(\d+(?:\.\d+)?)\s*$',stem,re.I)
    if not m:raise ValueError('Filename requires verified title-width x height-price')
    title=stem[:m.start()].strip();parts=re.split(r'\s*[—–|]\s*|\s+-\s+(?=[\u3000-\u9fff])|(?<=[0-9])\s+(?=[\u3000-\u9fff])|\n',title,maxsplit=1)
    if not parts[0].strip():raise ValueError('English title missing')
    return {'title':parts[0].strip(),'japanese':parts[1].strip() if len(parts)>1 else None,'dimensions':{'width':float(m[1]),'height':float(m[2]),'unit':'in'},'priceCents':round(float(m[3])*100), 'sourceNotes':notes, 'sold':any(n.upper().startswith('SOLD') for n in notes)}

def source_action(source_id,state,content_hash=None):
    for entry in state.get('ignored_files',[]):
        if entry.get('source_id')==source_id:return {'action':'skip_scope','reason':entry.get('reason')}
    for entry in state.get('holds',[]):
        if entry.get('source_id')==source_id:return {'action':'hold','reason':entry.get('reason')}
    for entry in state.get('skipped_duplicates',[]):
        if entry.get('source_id')==source_id:return {'action':'skip_removed' if entry.get('status')=='removed_do_not_republish' else 'alias','canonical_id':entry.get('duplicate_of_source_id'),'reason':entry.get('reason')}
    for entry in state.get('superseded_sources',[]):
        if entry.get('source_id')==source_id:return {'action':'superseded','canonical_id':entry.get('replacement_source_id'),'reason':entry.get('reason')}
    for entry in state.get('published',[]):
        if entry.get('source_id')==source_id:
            known=state.get('discovery_integration',{}).get('source_hashes',{}).get(source_id)
            return {'action':'metadata_only' if content_hash and known==content_hash else 'update_existing','existing_listing_id':entry.get('listing_id'),'reason':'Existing artwork; preserve provider IDs and never create a second artwork/page/post from a metadata timestamp'}
    return {'action':'process_new'}

def merge_record(existing,incoming):
    merged={**copy.deepcopy(existing),**copy.deepcopy(incoming)};conflicts=[]
    for key in ('title','japanese','dimensions','priceCents','medium','type'):
        if existing.get(key) is not None and incoming.get(key) is None:
            merged[key]=copy.deepcopy(existing[key])
        elif existing.get(key) is not None and incoming.get(key) is not None and existing[key]!=incoming[key]:
            merged[key]=copy.deepcopy(existing[key]);conflicts.append(key)
    # A visual/metadata retry cannot promote unreviewed availability.
    if existing.get('availability') in ('needs_review','reserved','not_for_sale') and incoming.get('availability')=='available':merged['availability']=existing['availability']
    if existing.get('availability')=='sold' or incoming.get('availability')=='sold':merged['availability']='sold'
    for key,value in existing.get('manualOverrides',{}).items():
        if key!='availability' or merged.get('availability')!='sold':merged[key]=copy.deepcopy(value)
    if conflicts:
        merged['processing']={**merged.get('processing',{}),'conflicting_fields':conflicts,'review':'needs_review'}
        if merged['availability']!='sold':merged['availability']='needs_review'
    merged['manualOverrides']=copy.deepcopy(existing.get('manualOverrides',{}));return validate(merged)

def description(record):
    lines=[record['title']+((' / '+record['japanese']) if record.get('japanese') else ''),'Artwork ID: '+record['id']]
    if record.get('dimensions'):lines.append(f"Physical size: {record['dimensions']['width']} x {record['dimensions']['height']} inches")
    lines.extend(['Availability: '+record['availability'],'Visible subjects: '+', '.join(record['tags']['subjects']),'Visual attributes: '+', '.join(record['tags']['visual']),'Curatorial mood suggestions: '+', '.join(record['tags']['mood']),'Suggested display spaces: '+', '.join(record['tags']['placement']),'Gift interest suggestions: '+', '.join(record['tags']['gifts'])])
    return '\n'.join(lines)

def advance(state,record,adapters,persist):
    state=copy.deepcopy(state)
    action=source_action(record.get('drive_id') or record['id'],state,record.get('source_revision'))
    if action['action'] in ('hold','skip_removed','skip_scope','superseded') or action['action']=='alias' and record['id']!=action.get('canonical_id'):
        state.setdefault('discovery_exceptions',{})[record.get('drive_id') or record['id']]=action;persist(state);return state
    validate(record);ledger=state.setdefault('discovery',{});key=record['id']+':'+record['source_revision'];job=ledger.setdefault(key,{'stages':{},'artwork_id':record['id'],'revision':record['source_revision']})
    for stage in STAGES:
        prior=job['stages'].get(stage,{})
        fingerprint=record['source_revision'] if stage in ('identity','visual_analysis') else hashlib.sha256(json.dumps(project(record),sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        if prior.get('status')=='verified' and prior.get('fingerprint')==fingerprint:continue
        try:
            callback=adapters.get(stage)
            if callback is None:raise RuntimeError('Existing runtime adapter unavailable: '+stage)
            receipt=callback(record,key+':'+stage+':'+fingerprint)
            if not isinstance(receipt,dict) or receipt.get('verified') is not True:raise RuntimeError('Missing verified readback receipt')
            job['stages'][stage]={'status':'verified','fingerprint':fingerprint,'attempts':prior.get('attempts',0)+1,'receipt':receipt}
        except Exception as error:
            job['stages'][stage]={'status':'retry','attempts':prior.get('attempts',0)+1,'error':str(error)[:200]}
            persist(state)
            # Discovery errors are independent of the old mockup/book/social pipeline.
            # Identity conflict still blocks publishing/purchase of this artwork.
            job['safe_to_purchase']=False
            if stage in ('identity','visual_analysis'):break
        persist(state)
    job['discovery_complete']=all(job['stages'].get(s,{}).get('status')=='verified' for s in STAGES)
    job['complete']=all(job['stages'].get(s,{}).get('status')=='verified' for s in WORKFLOW_STAGES)
    job['safe_to_purchase']=False  # Discovery never grants commerce approval.
    persist(state);return state

def save_atomic(path,state):
    path=Path(path);tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
