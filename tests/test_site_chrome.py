import json,re,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from generate_site_chrome import generate

class SiteChromeTests(unittest.TestCase):
 def test_every_public_destination_is_in_shared_navigation_and_private_tools_are_absent(self):
  root=Path(__file__).resolve().parents[1];links=json.loads((root/'discovery/navigation.json').read_text())['links'];paths={x['href']for x in links};hubs={'/'if p==root/'index.html'else'/'+str(p.parent.relative_to(root))+'/'for p in root.rglob('index.html')if '.git'not in p.parts};self.assertTrue(hubs<=paths);self.assertNotIn('/studio.html',paths);self.assertNotIn('/store-setup.html',paths)
  for path in root.rglob('*.html'):
   text=path.read_text()
   if 'noindex'in text or path.name.startswith('google'):continue
   self.assertEqual(text.count('<nav class="public-navigation"'),1,str(path));self.assertIn('href="/ippuku/"',text);self.assertIn('Select pieces on Etsy',text)
 def test_generation_skips_withdrawn_hero_selections_and_is_idempotent(self):
  with tempfile.TemporaryDirectory()as d:
   root=Path(d);(root/'discovery').mkdir();(root/'index.html').write_text('<html><head></head><body><nav aria-label="Main navigation"></nav><div class="hero-art"></div><p class="hero-index">old</p></body></html>');(root/'private.html').write_text('<meta name="robots" content="noindex">private')
   (root/'discovery/navigation.json').write_text(json.dumps({'links':[{'label':'Ippuku','href':'/ippuku/'}]}));(root/'discovery/hero-selection.json').write_text(json.dumps({'artworkIds':['removed','wi-0123456789abcdef','wi-0123456789abcdef']}));(root/'discovery/index.json').write_text(json.dumps({'artworks':[{'id':'wi-0123456789abcdef','type':'original','title':'Verified original','image':'/discovery/photos/0123456789abcdef.jpg','alt':'Actual photograph'}]}));generate(root);first=(root/'index.html').read_text();generate(root);self.assertEqual((root/'index.html').read_text(),first);pool=json.loads((root/'discovery/hero.json').read_text())['artworks'];self.assertEqual(len(pool),1);self.assertNotIn('removed',first);self.assertEqual((root/'private.html').read_text(),'<meta name="robots" content="noindex">private')
