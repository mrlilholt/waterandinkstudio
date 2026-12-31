import copy,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from upload_discovery import parse_filename,merge_record,advance,description,save_atomic,STAGES,source_action
from catalog import project,generate,from_row
class UploadTests(unittest.TestCase):
 def setUp(self):
  self.r=dict(id='fixture-canary-source-id',source_revision='canary-source-sha256',title='The Circle of Innocence',japanese='無垢の円',dimensions={'width':18,'height':24,'unit':'in'},priceCents=25700,availability='needs_review',type='original',tags={'subjects':['enso','swing'],'visual':['negative space'],'mood':['playful'],'placement':[],'gifts':[]},manualOverrides={})
 def test_filename_formats(self):
  for filename in ['The Circle of Innocence — 無垢の円-18*24-257.jpg','The Quiet Morning - 静かな朝 - 18x24in - $250.png','Quiet Morning-18×24-250.jpeg','Quiet Morning - 18 x 24 inches - $250.webp']:
   r=parse_filename(filename);self.assertEqual(r['dimensions']['width'],18);self.assertEqual(r['dimensions']['height'],24)
  self.assertIsNone(parse_filename('Morning-18x24-250.png')['japanese'])
 def test_artist_operational_suffixes_preserved(self):
  sold=parse_filename('Paper Wings — 紙の翼-10*13-236 (SOLD - do not create a stripe listing).jpg')
  self.assertTrue(sold['sold']);self.assertEqual(sold['priceCents'],23600)
  damaged=parse_filename('Yozakura — 夜桜-15*24-227 (damage during production).jpg')
  self.assertEqual(damaged['sourceNotes'],['damage during production']);self.assertFalse(damaged['sold'])
  self.assertEqual(parse_filename('The Weight of Time\\n時の重み-15*24-354.jpg')['japanese'],'時の重み')
  with self.assertRaises(ValueError):parse_filename('Unknown-15*24-227 (unverified note).jpg')
 def test_sold_series_filename(self):
  r=parse_filename('Old Friends: Ensō No. 8 旧友・円相 八-15*24-225-sold.jpg');self.assertTrue(r['sold']);self.assertEqual(r['title'],'Old Friends: Ensō No. 8');self.assertEqual(r['japanese'],'旧友・円相 八');self.assertEqual(r['priceCents'],22500)
 def test_unsafe_filename_rejected(self):
  for n in ['Morning.png','Morning-unknown-25.png','-18x24-25.png']:
   with self.assertRaises(ValueError):parse_filename(n)
 def test_sold_and_manual_overrides_survive(self):
  old={**self.r,'availability':'sold','manualOverrides':{'title':'Approved title','availability':'available'}};r=merge_record(old,{**self.r,'availability':'available','title':'Machine suggestion'});self.assertEqual(r['availability'],'sold');self.assertEqual(r['title'],'Approved title')
 def test_retry_does_not_repeat_successful_effects(self):
  effects=[];receipts=[]
  def callback(stage):
   def run(r,key):effects.append(key);return {'verified':True,'stage':stage}
   return run
  adapters={s:callback(s) for s in STAGES};adapters['drive_description']=lambda r,k:(_ for _ in ()).throw(RuntimeError('temporary Drive failure'))
  state=advance({'existing_social_receipt':'keep'},self.r,adapters,lambda s:receipts.append(copy.deepcopy(s)))
  self.assertFalse(next(iter(state['discovery'].values()))['complete']);self.assertEqual(state['existing_social_receipt'],'keep')
  adapters['drive_description']=callback('drive_description');again=advance(state,self.r,adapters,lambda s:receipts.append(copy.deepcopy(s)))
  self.assertTrue(next(iter(again['discovery'].values()))['discovery_complete']);self.assertFalse(next(iter(again['discovery'].values()))['complete']);self.assertEqual(len(effects),len(set(effects)));self.assertFalse(next(iter(again['discovery'].values()))['safe_to_purchase'])
  self.assertEqual(again,advance(again,self.r,adapters,lambda s:None))
 def test_vision_failure_is_pending_not_invented(self):
  state=advance({},self.r,{'identity':lambda r,k:{'verified':True}},lambda s:None);job=next(iter(state['discovery'].values()));self.assertEqual(job['stages']['visual_analysis']['status'],'retry');self.assertNotIn('catalog',job['stages'])
 def test_metadata_change_reuses_visual_analysis_but_refreshes_projections(self):
  calls=[]
  def adapter(stage):
   def run(r,key):calls.append(stage);return {'verified':True}
   return run
  adapters={s:adapter(s) for s in STAGES};state=advance({},self.r,adapters,lambda s:None);calls.clear()
  changed=copy.deepcopy(self.r);changed['availability']='sold';state=advance(state,changed,adapters,lambda s:None)
  self.assertNotIn('visual_analysis',calls);self.assertNotIn('identity',calls);self.assertEqual(calls,['drive_description','catalog','search_index','projection_verification'])
 def test_generator_honors_artist_overrides_and_sticky_sold(self):
  row={'drive_id':'stable','english_title':'Machine title','japanese_title':'','dimensions':'18 x 24','recorded_price':'257','medium':'Sumi ink on paper','authoritative_availability':'sold','tags_json':json.dumps(self.r['tags']),'manual_overrides_json':json.dumps({'title':'Artist title','availability':'available','tags':{**self.r['tags'],'subjects':['approved subject']}})}
  record=from_row(row);self.assertEqual(record['title'],'Artist title');self.assertEqual(record['availability'],'sold');self.assertEqual(record['tags']['subjects'],['approved subject'])
 def test_existing_removed_alias_and_hold_guards(self):
  state={'skipped_duplicates':[{'source_id':'removed','status':'removed_do_not_republish'},{'source_id':'alias','duplicate_of_source_id':'primary'}],'holds':[{'source_id':'held','reason':'Needs original'}]}
  self.assertEqual(source_action('removed',state)['action'],'skip_removed');self.assertEqual(source_action('alias',state)['canonical_id'],'primary');self.assertEqual(source_action('held',state)['action'],'hold')
  for ident in ['removed','alias','held']:
   calls=[];r={**self.r,'id':ident,'drive_id':ident};result=advance(state,r,{stage:lambda r,k:calls.append(k) for stage in STAGES},lambda s:None);self.assertEqual(calls,[]);self.assertIn(ident,result['discovery_exceptions'])
 def test_metadata_timestamp_cannot_create_a_second_artwork(self):
  state={'published':[{'source_id':'known','listing_id':'existing-listing','version':'old-modified-time'}],'discovery_integration':{'source_hashes':{'known':'same-bytes'}}}
  decision=source_action('known',state,'same-bytes');self.assertEqual(decision['action'],'metadata_only');self.assertEqual(decision['existing_listing_id'],'existing-listing');self.assertEqual(source_action('known',state,'new-bytes')['action'],'update_existing');self.assertEqual(source_action('new',state,'hash')['action'],'process_new')
 def test_commercial_conflicts_never_overwrite_existing_facts(self):
  incoming={**self.r,'priceCents':99900,'dimensions':{'width':36,'height':36,'unit':'in'},'availability':'available'};merged=merge_record(self.r,incoming);self.assertEqual(merged['priceCents'],25700);self.assertEqual(merged['dimensions'],self.r['dimensions']);self.assertEqual(merged['availability'],'needs_review');self.assertIn('priceCents',merged['processing']['conflicting_fields'])
 def test_missing_machine_values_cannot_erase_verified_facts(self):
  result=merge_record(self.r,{'japanese':None,'priceCents':None,'dimensions':None,'medium':None})
  for key in ('japanese','priceCents','dimensions'):self.assertEqual(result[key],self.r[key])
 def test_catalog_alias_rows_are_not_duplicate_artworks(self):
  import csv
  with tempfile.TemporaryDirectory() as d:
   base={'original_filename':'Known title-18x24-257.jpg','drive_id':'primary','canonical_artwork_id':'permanent','record_role':'primary','english_title':'Known title','japanese_title':'','dimensions':'18 x 24','recorded_price':'257','medium':'Sumi ink','authoritative_availability':'needs_review','tags_json':json.dumps(self.r['tags']),'public_photo':'/photo.jpg'}
   alias={**base,'drive_id':'alias','canonical_artwork_id':'permanent','record_role':'alias'};path=Path(d)/'catalog.csv'
   with path.open('w',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=list(base));writer.writeheader();writer.writerows([base,alias])
   machine=Path(d)/'machine.json';result=generate(path,Path(d)/'public',machine);self.assertEqual(result['valid_records'],1);self.assertEqual(result['source_aliases'],1);doc=json.loads(machine.read_text());self.assertEqual(doc['records'][0]['id'],'permanent');self.assertEqual(doc['sourceAliases'][0]['source_drive_id'],'alias')
 def test_public_projection_drops_operational_data(self):
  r=project({**self.r,'customer':'PRIVATE','platforms':{'private':'PRIVATE'},'source_folder':'PRIVATE'});self.assertNotIn('PRIVATE',json.dumps(r));self.assertNotIn('source_revision',r)
 def test_description_separates_evidence(self):
  text=description(self.r);self.assertIn('Visible subjects: enso, swing',text);self.assertIn('Suggested display spaces:',text)
 def test_atomic_state_roundtrip(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'state.json';save_atomic(p,self.r);self.assertEqual(json.loads(p.read_text()),self.r)
if __name__=='__main__':unittest.main()

class QuotedInchFilenameTests(unittest.TestCase):
 def test_inch_marks_on_both_dimensions_preserve_filename_facts(self):
  for name,width,height in [('The Journey Within – 内なる旅 – 85″ × 18″-595.jpg',85,18),('The Rhythm of Being – 存在のリズム – 18″ × 66″-395.jpg',18,66)]:
   r=parse_filename(name);self.assertEqual(r['dimensions'],{'width':float(width),'height':float(height),'unit':'in'});self.assertTrue(r['japanese']);self.assertFalse(r['sold'])
  with self.assertRaises(ValueError):parse_filename('Unconfirmed - 18cm x 66cm-395.jpg')
