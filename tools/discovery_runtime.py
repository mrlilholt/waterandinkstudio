#!/usr/bin/env python3
"""File-backed stage receipts for the EXISTING agent conversation.
No scheduler, network calls, provider creation, credentials or paid inference.
The existing agent reserves a stage, uses its existing tools, verifies readback,
then records the receipt. Uncertain in-progress effects must be verified first.
"""
import argparse,copy,fcntl,hashlib,json,tempfile,os
from pathlib import Path
from upload_discovery import parse_filename,source_action,WORKFLOW_STAGES
from catalog import validate,project
STAGES=WORKFLOW_STAGES
EXTERNAL={'mockup','website_listing','book','instagram','pinterest'}
DEPS={'filename':['detect'],'identity':['filename'],'duplicate_check':['identity'],'visual_analysis':['duplicate_check'],'metadata':['identity'],'drive_description':['metadata'],'drive_search':['drive_description'],'catalog':['metadata'],'search_index':['catalog'],'mockup':['identity','duplicate_check'],'website_listing':['identity','duplicate_check'],'book':['identity','duplicate_check'],'instagram':['identity','duplicate_check'],'pinterest':['identity','duplicate_check'],'discovery_search':['search_index'],'related':['search_index'],'ippuku':['search_index'],'verification':list(STAGES[:-1])}

def job_key(record):return record['id']+':'+record['source_revision']

def metadata_digest(record):
    # Operational receipt/progress changes cannot invalidate their own stages.
    return hashlib.sha256(json.dumps(project(record),sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def initialize(state,record,source):
    validate(record);actual=hashlib.sha256(Path(source).read_bytes()).hexdigest()
    if actual!=record['source_revision']:raise ValueError('Original source hash mismatch')
    parsed=parse_filename(record['original_filename']);decision=source_action(record.get('drive_id')or record['id'],state,actual)
    if decision['action'] in ('hold','skip_removed','skip_scope','superseded'):raise ValueError('Existing source hold: '+str(decision))
    if decision['action']=='alias' and decision.get('canonical_id')!=record['id']:raise ValueError('Resolve the known primary artwork before initialization')
    for field in ('dimensions','priceCents'):
        approved_override=record.get(field) is not None and record.get('manualOverrides',{}).get(field)==record[field]
        if parsed[field]!=record.get(field) and not approved_override:raise ValueError('Filename/commercial conflict: '+field)
    state=copy.deepcopy(state);key=job_key(record);jobs=state.setdefault('discovery',{})
    digest=metadata_digest(record)
    if key in jobs:
        job=jobs[key]
        for stage in STAGES:job['stages'].setdefault(stage,{'status':'pending','attempts':0})
        job.setdefault('initial_action',decision['action'])
        prior_digest=job.get('metadata_digest') or metadata_digest(job.get('record',record))
        if prior_digest!=digest:
            for stage in ('metadata','drive_description','drive_search','catalog','search_index','discovery_search','related','ippuku','verification'):
                prior=job['stages'][stage]
                if prior['status']=='in_progress':raise ValueError('Reconcile the in-progress metadata stage before changing its record')
                job.setdefault('prior_metadata_receipts',[]).append({'stage':stage,'metadata_digest':prior_digest,'receipt':prior})
                job['stages'][stage]={'status':'pending','attempts':prior.get('attempts',0)}
        job['record']=record;job['metadata_digest']=digest
        job['complete']=all(job['stages'][s]['status']=='verified' for s in STAGES)
        return state,key
    job={'artwork_id':record['id'],'drive_id':record.get('drive_id')or record['id'],'revision':actual,'source_path':str(Path(source).resolve()),'initial_action':decision['action'],'record':record,'metadata_digest':digest,'stages':{},'complete':False,'safe_to_purchase':False}
    for stage in STAGES:job['stages'][stage]={'status':'pending','attempts':0}
    for stage in ('detect','filename','identity','duplicate_check'):job['stages'][stage]={'status':'verified','attempts':1,'receipt':{'verified':True,'source_hash':actual,'basis':'Existing source policy, exact original bytes, parsed filename and permanent identity','source_action':decision}}
    jobs[key]=job;return state,key

def plan(state,key):
    job=state['discovery'][key];result=[]
    gate=state.get('last_check_result',{}).get('status')=='awaiting_integration_contract'
    for stage in STAGES:
        item=job['stages'].get(stage,{'status':'pending'});ready=all(job['stages'].get(dep,{}).get('status')=='verified'for dep in DEPS.get(stage,[]));reason=''
        if stage in EXTERNAL and gate:ready=False;reason='Existing integration activation gate retained; wire and confirm the existing conversation first'
        if stage in EXTERNAL and job['initial_action']!='process_new':reason='Existing artwork: verify/reuse provider receipts; do not create new artifacts'
        result.append({'stage':stage,'status':item['status'],'ready':ready and item['status']=='pending','reason':reason,'provider_refs':item.get('provider_refs',[])})
    return {'job':key,'complete':job.get('complete',False),'safe_to_purchase':False,'stages':result}

def reserve(state,key,stage,operation='verify'):
    if stage not in STAGES:raise ValueError('Unknown stage')
    state=copy.deepcopy(state);job=state['discovery'][key];item=job['stages'][stage]
    if item['status']=='verified':return state,{'action':'reuse_verified','receipt':item}
    if item['status']=='in_progress':raise ValueError('Uncertain prior effect: inspect the provider and record its existing receipt before retrying')
    if not all(job['stages'].get(dep,{}).get('status')=='verified'for dep in DEPS.get(stage,[])):raise ValueError('Stage dependencies not verified')
    if stage in EXTERNAL and state.get('last_check_result',{}).get('status')=='awaiting_integration_contract':raise ValueError('Existing activation gate has not been cleared by the owner conversation')
    if stage in EXTERNAL and operation=='create' and job['initial_action']!='process_new':raise ValueError('Cannot create another provider artifact for an existing artwork')
    item.update(status='in_progress',attempts=item.get('attempts',0)+1,operation=operation,idempotency_key=key+':'+stage)
    return state,{'action':'perform_then_verify','idempotency_key':item['idempotency_key'],'operation':operation}

def receipt(state,key,stage,evidence,provider_refs):
    if stage not in STAGES:raise ValueError('Unknown stage')
    state=copy.deepcopy(state);job=state['discovery'][key];item=job['stages'][stage];path=Path(evidence)
    if not path.is_file():raise ValueError('Readback evidence file is required')
    if item['status']=='verified':return state,{'action':'reuse_verified','receipt':item}
    if item['status']!='in_progress':raise ValueError('Reserve the stage before an effect or verification')
    if stage in EXTERNAL and not provider_refs:raise ValueError('Actual provider output references are required')
    if stage=='verification':
        report=json.loads(path.read_text());expected=report.get('expected_counts',{});actual=report.get('actual_counts',{});rerun=report.get('rerun_new_counts',{})
        required={'catalog','website','book','instagram','pinterest'}
        if set(expected)!=required or actual!=expected or set(rerun)!=required or any(v!=0 for v in rerun.values()) or not report.get('remote_readbacks_verified'):raise ValueError('Complete provider counts and duplicate-free rerun evidence are required')
        if any(type(v)is not int or v<1 for v in expected.values()):raise ValueError('Expected counts must come from the existing approved recipe')
        if report.get('source_revision')!=job['revision'] or report.get('artwork_id')!=job['artwork_id']:raise ValueError('Wrong canary in verification evidence')
    item.update(status='verified',provider_refs=provider_refs,receipt={'verified':True,'evidence_path':str(path.resolve()),'evidence_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    job['discovery_complete']=all(job['stages'][s]['status']=='verified'for s in ('identity','visual_analysis','drive_description','catalog','search_index'))
    job['complete']=all(job['stages'][s]['status']=='verified'for s in STAGES);job['safe_to_purchase']=False
    return state,{'stage':stage,'verified':True,'complete':job['complete']}

def mutate(path,action):
    path=Path(path)
    with path.with_suffix(path.suffix+'.discovery.lock').open('w')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);before=path.read_bytes();state=json.loads(before);updated,result=action(state)
        # Refuse concurrent legacy writes that do not use this advisory lock.
        if path.read_bytes()!=before:raise RuntimeError('State changed concurrently; reload and reconcile')
        handle,tmp=tempfile.mkstemp(prefix='.discovery-',dir=path.parent)
        try:
            with os.fdopen(handle,'w')as file:json.dump(updated,file,ensure_ascii=False,indent=2);file.write('\n')
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--state',required=True);sub=parser.add_subparsers(dest='command',required=True)
    init=sub.add_parser('init');init.add_argument('--record',required=True);init.add_argument('--source',required=True)
    read=sub.add_parser('plan');read.add_argument('--job',required=True)
    claim=sub.add_parser('reserve');claim.add_argument('--job',required=True);claim.add_argument('--stage',required=True);claim.add_argument('--operation',choices=['verify','create','update'],default='verify')
    done=sub.add_parser('receipt');done.add_argument('--job',required=True);done.add_argument('--stage',required=True);done.add_argument('--evidence',required=True);done.add_argument('--provider-ref',action='append',default=[])
    args=parser.parse_args()
    if args.command=='plan':result=plan(json.loads(Path(args.state).read_text()),args.job)
    elif args.command=='init':result=mutate(args.state,lambda state:initialize(state,json.loads(Path(args.record).read_text()),args.source))
    elif args.command=='reserve':result=mutate(args.state,lambda state:reserve(state,args.job,args.stage,args.operation))
    else:result=mutate(args.state,lambda state:receipt(state,args.job,args.stage,args.evidence,args.provider_ref))
    print(json.dumps(result,ensure_ascii=False,indent=2))
