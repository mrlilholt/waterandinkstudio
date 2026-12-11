import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from generate_approved_assets import generate
class ApprovalTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.root=self.base/'public';(self.root/'discovery').mkdir(parents=True);self.ledger=self.base/'private-ledger.json';self.catalog=self.base/'private-catalog.json';self.evidence=self.base/'synthetic-test-evidence.txt';self.evidence.write_text('Unit fixture only, not real consent or publication');self.source=self.base/'original.jpg';Image.new('RGB',(300,400)).save(self.source);self.catalog.write_text(json.dumps({'records':[{'id':'private-fixture','publicId':'wi-0000000000000000','title':'A small world','japanese':None,'source_revision':hashlib.sha256(self.source.read_bytes()).hexdigest()}]}))
 def test_no_artist_approval_or_consent_means_no_public_assets(self):
  self.ledger.write_text(json.dumps({'wallpapers':{'termsApproved':False,'items':[{'approved':True}]},'collectors':{'items':[{'approved':True,'consentReviewed':False}]}}));self.assertEqual(generate(self.ledger,self.catalog,self.root),{'wallpapers':0,'collectors':0})
 def test_exact_reviewed_derivative_only_and_no_private_data_projection(self):
  image=self.root/'assets/wallpapers/review.jpg';image.parent.mkdir(parents=True);Image.new('RGB',(30,40)).save(image);digest=hashlib.sha256(image.read_bytes()).hexdigest();item={'approved':True,'artwork_id':'private-fixture','privateApprovalEvidence':str(self.evidence),'preview':'/assets/wallpapers/review.jpg','download':'/assets/wallpapers/review.jpg','alt':'A painting.','fileHashes':{'preview':digest,'download':digest},'sourcePath':str(self.source),'privateCustomer':'DO_NOT_PUBLISH'};doc={'wallpapers':{'termsApproved':True,'terms':'Artist-approved fixture terms.','privateTermsApprovalEvidence':str(self.evidence),'items':[item]}};self.ledger.write_text(json.dumps(doc));self.assertEqual(generate(self.ledger,self.catalog,self.root)['wallpapers'],1);public=(self.root/'discovery/wallpapers.json').read_text();self.assertNotIn('private-fixture',public);self.assertNotIn('DO_NOT_PUBLISH',public);self.assertNotIn(str(self.evidence),public)
  image.write_bytes(b'changed after review')
  with self.assertRaises(ValueError):generate(self.ledger,self.catalog,self.root)
if __name__=='__main__':unittest.main()
