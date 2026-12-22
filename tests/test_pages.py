import json,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from generate_pages import generate,page_path
class DetailPageTests(unittest.TestCase):
 def setUp(self):
  self.work=dict(id='stable-drive-id',title='Ink & space',japanese='余白',dimensions={'width':18,'height':24,'unit':'in'},priceCents=25700,availability='needs_review',medium='Sumi ink on paper',image='/discovery/photos/test.jpg',alt='A brush circle on paper.',websiteUrl='/gallery/?artwork=stable-drive-id')
 def setup_files(self,d):
  root=Path(d);(root/'discovery/photos').mkdir(parents=True);Image.new('RGB',(300,400),'white').save(root/'discovery/photos/test.jpg');(root/'index.json').write_text(json.dumps({'artworks':[self.work]}));return root
 def test_bilingual_page_is_safe_and_has_stable_url(self):
  with tempfile.TemporaryDirectory() as d:
   root=self.setup_files(d);paths=generate(root/'index.json',root);content=(root/paths[0].lstrip('/')).read_text();self.assertIn('Ink &amp; space',content);self.assertIn('lang="ja">余白',content);self.assertIn('18 × 24 inches',content);self.assertIn('ask the studio for purchase details',content);self.assertNotIn('buy.stripe.com',content);self.assertIn('index,follow',content);self.assertNotIn('noindex',content);self.assertEqual(page_path(self.work),page_path({**self.work,'title':'Corrected title'}))
   self.work['medium']=None;self.work['dimensions']=None;(root/'index.json').write_text(json.dumps({'artworks':[self.work]}));generate(root/'index.json',root);unknown=(root/paths[0].lstrip('/')).read_text();self.assertIn('Medium awaiting confirmation',unknown);self.assertIn('Physical dimensions awaiting confirmation',unknown);self.assertNotIn('artMedium',unknown)
 def test_reviewed_existing_pages_are_unchanged(self):
  with tempfile.TemporaryDirectory() as d:
   root=self.setup_files(d);self.work['websiteUrl']='/paintings/approved.html';(root/'index.json').write_text(json.dumps({'artworks':[self.work]}));(root/'paintings').mkdir();p=root/'paintings/approved.html';p.write_text('Artist reviewed original page');generate(root/'index.json',root);self.assertEqual(p.read_text(),'Artist reviewed original page')
 def test_stale_generated_page_becomes_review_stub(self):
  with tempfile.TemporaryDirectory() as d:
   root=self.setup_files(d);paths=generate(root/'index.json',root);(root/'index.json').write_text('{"artworks":[]}');generate(root/'index.json',root);content=(root/paths[0].lstrip('/')).read_text();self.assertIn('details are being reviewed',content);self.assertNotIn('USD 257',content);self.assertNotIn(paths[0],(root/'sitemap.xml').read_text())
 def test_sold_is_an_archive_not_a_purchase(self):
  with tempfile.TemporaryDirectory() as d:
   self.work['availability']='sold';root=self.setup_files(d);paths=generate(root/'index.json',root);content=(root/paths[0].lstrip('/')).read_text();self.assertIn('Sold. This painting remains in the archive.',content);self.assertNotIn('"offers"',content)
 def test_verified_curated_purchase_is_idempotent_and_sold_stays_unchanged(self):
  from generate_pages import update_curated_purchase
  with tempfile.TemporaryDirectory() as d:
   page=Path(d)/'curated.html';original='<article><h1>Reviewed title</h1><p class="meta">For current availability and purchase inquiries, contact the studio.</p></article>';page.write_text(original)
   work={**self.work,'availability':'available','purchaseUrl':'https://buy.stripe.com/verified'}
   self.assertTrue(update_curated_purchase(page,work));after=page.read_text();self.assertIn('Purchase · $257',after);self.assertIn('<h1>Reviewed title</h1>',after);self.assertFalse(update_curated_purchase(page,work));self.assertEqual(page.read_text(),after)
   page.write_text(original);self.assertFalse(update_curated_purchase(page,{**work,'availability':'sold'}));self.assertEqual(page.read_text(),original)
if __name__=='__main__':unittest.main()
