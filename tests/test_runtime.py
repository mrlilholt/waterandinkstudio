import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from discovery_runtime import initialize,reserve,receipt,plan,mutate,STAGES,EXTERNAL
class RuntimeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.source=self.root/'original.jpg';self.source.write_bytes(b'unchanged original test bytes');self.sha=hashlib.sha256(self.source.read_bytes()).hexdigest()
  self.record=dict(id='canary',drive_id='canary',source_revision=self.sha,original_filename='Circle — 円-18x24-257.jpg',title='Circle',japanese='円',dimensions={'width':18.0,'height':24.0,'unit':'in'},priceCents=25700,availability='needs_review',tags={k:[] for k in ['subjects','visual','mood','placement','gifts']})
  self.evidence=self.root/'readback.json';self.evidence.write_text('{}');self.old={'published':[{'source_id':'other','listing_id':'old'}],'last_check_result':{'status':'awaiting_integration_contract'},'holds':[]}
  self.state,self.key=initialize(self.old,self.record,self.source)
 def test_preserves_original_state_and_activation_gate(self):
  for k,v in self.old.items():self.assertEqual(self.state[k],v)
  with self.assertRaises(ValueError):reserve(self.state,self.key,'website_listing','create')
  self.assertFalse(plan(self.state,self.key)['complete']);self.assertFalse(plan(self.state,self.key)['safe_to_purchase'])
 def test_source_hash_and_commercial_conflicts_block(self):
  for field,value in [('source_revision','wrong'),('priceCents',1),('dimensions',{'width':1,'height':1,'unit':'in'})]:
   with self.assertRaises(ValueError):initialize({},dict(self.record,**{field:value}),self.source)
  corrected=copy.deepcopy(self.record);corrected['dimensions']={'width':24.0,'height':18.0,'unit':'in'};corrected['manualOverrides']={'dimensions':corrected['dimensions']};updated,key=initialize({},corrected,self.source);self.assertEqual(updated['discovery'][key]['record']['dimensions'],corrected['dimensions'])
  corrected['dimensions']=None;corrected['manualOverrides']={'dimensions':None}
  with self.assertRaises(ValueError):initialize({},corrected,self.source)
 def test_removed_and_held_sources_cannot_initialize(self):
  for state in [{'holds':[{'source_id':'canary'}]},{'skipped_duplicates':[{'source_id':'canary','status':'removed_do_not_republish'}]}]:
   with self.assertRaises(ValueError):initialize(state,self.record,self.source)
 def test_uncertain_effect_never_repeats_blindly(self):
  state,result=reserve(self.state,self.key,'visual_analysis');self.assertEqual(result['action'],'perform_then_verify')
  with self.assertRaises(ValueError):reserve(state,self.key,'visual_analysis')
  state,result=receipt(state,self.key,'visual_analysis',self.evidence,[]);again,result=reserve(state,self.key,'visual_analysis');self.assertEqual(result['action'],'reuse_verified');self.assertEqual(again,state)
 def test_existing_artwork_cannot_create_new_provider_artifact(self):
  state,key=initialize({'published':[{'source_id':'canary','listing_id':'old'}]},self.record,self.source)
  with self.assertRaises(ValueError):reserve(state,key,'website_listing','create')
 def test_full_completion_requires_every_provider_and_rerun(self):
  state=copy.deepcopy(self.state);state['last_check_result']['status']='owner-confirmed-test-fixture'
  for stage in STAGES[4:-1]:
   state,_=reserve(state,self.key,stage,'verify');state,_=receipt(state,self.key,stage,self.evidence,['fixture:'+stage] if stage in EXTERNAL else [])
   self.assertFalse(state['discovery'][self.key]['complete'])
  state,_=reserve(state,self.key,'verification')
  with self.assertRaises(ValueError):receipt(state,self.key,'verification',self.evidence,[])
  counts={k:1 for k in ['catalog','website','book','instagram','pinterest']};report={'artwork_id':'canary','source_revision':self.sha,'expected_counts':counts,'actual_counts':counts,'rerun_new_counts':{k:0 for k in counts},'remote_readbacks_verified':True};self.evidence.write_text(json.dumps(report))
  state,_=receipt(state,self.key,'verification',self.evidence,[]);self.assertTrue(state['discovery'][self.key]['complete']);self.assertFalse(state['discovery'][self.key]['safe_to_purchase']);again,key=initialize(state,self.record,self.source);self.assertEqual(again,state)
 def test_metadata_correction_refreshes_projections_without_provider_replay(self):
  state=copy.deepcopy(self.state)
  for stage in ('visual_analysis','metadata','catalog'):
   state,_=reserve(state,self.key,stage);state,_=receipt(state,self.key,stage,self.evidence,[])
  state['discovery'][self.key]['stages']['instagram']={'status':'verified','provider_refs':['existing-post']}
  changed=copy.deepcopy(self.record);changed['availability']='sold'
  updated,key=initialize(state,changed,self.source);stages=updated['discovery'][key]['stages'];self.assertEqual(stages['catalog']['status'],'pending');self.assertEqual(stages['visual_analysis']['status'],'verified');self.assertEqual(stages['instagram']['provider_refs'],['existing-post']);self.assertFalse(updated['discovery'][key]['complete'])
 def test_operational_progress_cannot_invalidate_its_own_receipts(self):
  state=copy.deepcopy(self.state)
  for stage in ('metadata','catalog'):
   state,_=reserve(state,self.key,stage);state,_=receipt(state,self.key,stage,self.evidence,[])
  changed=copy.deepcopy(self.record);changed['processing']={'sync':'preview_verified'};changed['provenance']={'review':'new receipt'}
  updated,key=initialize(state,changed,self.source);self.assertEqual(updated['discovery'][key]['stages']['catalog']['status'],'verified');self.assertNotIn('prior_metadata_receipts',updated['discovery'][key])
 def test_file_mutation_preserves_old_fields(self):
  p=self.root/'state.json';p.write_text(json.dumps(self.old));key=mutate(p,lambda s:initialize(s,self.record,self.source));saved=json.loads(p.read_text());self.assertEqual(key,self.key)
  for k,v in self.old.items():self.assertEqual(saved[k],v)
 def test_upgrades_partial_ledger_without_losing_receipts(self):
  state=copy.deepcopy(self.state);job=state['discovery'][self.key];job['stages']={'identity':{'status':'verified','receipt':{'keep':'yes'}}};job['complete']=True
  updated,key=initialize(state,self.record,self.source);self.assertEqual(updated['discovery'][key]['stages']['identity']['receipt'],{'keep':'yes'});self.assertFalse(updated['discovery'][key]['complete']);self.assertEqual(len(updated['discovery'][key]['stages']),19)
if __name__=='__main__':unittest.main()
