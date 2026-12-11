import json,re,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from artist_identity import DISPLAY
from generate_identity import structured
class IdentityTests(unittest.TestCase):
 def test_every_public_html_footer_has_exact_attribution(self):
  root=Path(__file__).resolve().parents[1]
  for p in root.rglob('*.html'):
   if '.git'in p.parts or p.name.startswith('google'):continue
   text=p.read_text();footer=re.search(r'<footer\b[^>]*>(.*?)</footer>',text,re.S);self.assertIsNotNone(footer,str(p));self.assertIn(DISPLAY,footer[1],str(p))
 def test_structured_name_keeps_legal_and_alternate_names_separate(self):
  p=structured({'@type':'Person','name':'Addison Lilholt','alternateName':'Kinoko Mori'});self.assertEqual(p['name'],'Addison Lilholt');self.assertEqual(p['alternateName'],['Kinoko Mori','森キノコ']);self.assertEqual(DISPLAY,'Addison Lilholt | Kinoko Mori | 森キノコ')
