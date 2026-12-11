import copy,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from upload_discovery import parse_filename,merge_record,advance,description,save_atomic,STAGES
from catalog import project,generate,from_row
class UploadTests(unittest.TestCase):
 def setUp(self):
  self.r=dict(id='1YFNckf8du93AqGchTpL2HH_1Oh1qMhcR',source_revision='canary-source-sha256',title='The Circle of Innocence',japanese='無垢の円',dimensions={'width':18,'height':24,'unit':'in'},priceCents=25700,availability='needs_review',type='original',tags={'subjects':['enso','swing'],'visual':['negative space'],'mood':['playful'],'placement':[],'gifts':[]},manualOverrides={})
 def test_filename_formats(self):
  for filename in ['The Circle of Innocence — 無垢の円-18*24-257.jpg','The Quiet Morning - 静かな朝 - 18x24in - $250.png','Quiet Morning-18×24-250.jpeg','Quiet Morning - 18 x 24 inches - $250.webp']:
   r=parse_filename(filename);self.assertEqual(r['dimensions']['width'],18);self.assertEqual(r['dimensions']['height'],24)
  self.assertIsNone(parse_filename('Morning-18x24-250.png')['japanese'])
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
  self.assertTrue(next(iter(again['discovery'].values()))['complete']);self.assertEqual(len(effects),len(set(effects)));self.assertFalse(next(iter(again['discovery'].values()))['safe_to_purchase'])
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
  self.assertNotIn('visual_analysis',calls);self.assertNotIn('identity',calls);self.assertEqual(calls,['drive_description','catalog','search_index','verification'])
 def test_generator_honors_artist_overrides_and_sticky_sold(self):
  row={'drive_id':'stable','english_title':'Machine title','japanese_title':'','dimensions':'18 x 24','recorded_price':'257','medium':'Sumi ink on paper','authoritative_availability':'sold','tags_json':json.dumps(self.r['tags']),'manual_overrides_json':json.dumps({'title':'Artist title','availability':'available','tags':{**self.r['tags'],'subjects':['approved subject']}})}
  record=from_row(row);self.assertEqual(record['title'],'Artist title');self.assertEqual(record['availability'],'sold');self.assertEqual(record['tags']['subjects'],['approved subject'])
 def test_public_projection_drops_operational_data(self):
  r=project({**self.r,'customer':'PRIVATE','platforms':{'private':'PRIVATE'},'source_folder':'PRIVATE'});self.assertNotIn('PRIVATE',json.dumps(r));self.assertNotIn('source_revision',r)
 def test_description_separates_evidence(self):
  text=description(self.r);self.assertIn('Visible subjects: enso, swing',text);self.assertIn('Suggested display spaces:',text)
 def test_atomic_state_roundtrip(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'state.json';save_atomic(p,self.r);self.assertEqual(json.loads(p.read_text()),self.r)
if __name__=='__main__':unittest.main()
