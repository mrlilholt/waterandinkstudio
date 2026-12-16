import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from artwork_structured_data import artwork_data, ARTIST_ID

class ArtworkDiscoveryMetadataTests(unittest.TestCase):
    def setUp(self):
        self.work = {'id':'permanent-id', 'title':'Ink & space', 'japanese':'余白',
                     'image':'/discovery/photos/unchanged.jpg', 'alt':'A black circle.',
                     'medium':None, 'dimensions':None, 'availability':'needs_review',
                     'priceCents':25700}
    def make(self):
        return artwork_data(self.work, '/paintings/artwork-stable.html', 300, 400)
    def test_unknown_physical_and_commerce_facts_are_not_invented(self):
        data=self.make()
        for key in ('offers','artMedium','dateCreated','width','height','license'):
            self.assertNotIn(key,data)
        self.assertNotIn('license',data['image'])
    def test_same_identity_survives_title_change(self):
        before=self.make(); self.work['title']='Reviewed title'; after=self.make()
        self.assertEqual(before['@id'],after['@id'])
        self.assertEqual(after['creator']['@id'],ARTIST_ID)
        self.assertIn('森キノコ',after['creator']['alternateName'])
    def test_pixel_dimensions_do_not_become_paper_dimensions(self):
        data=self.make();self.assertEqual(data['image']['width'],300)
        self.assertNotIn('width',data)
        self.work['dimensions']={'width':18,'height':24,'unit':'in'}
        self.assertEqual(self.make()['width'],{'@type':'QuantitativeValue','value':18,'unitCode':'INH'})
    def test_private_remote_and_query_paths_are_rejected(self):
        for path in ('//external.example/a','https://external.example/a','/../private','/art?buyer=x'):
            with self.assertRaises(ValueError):artwork_data(self.work,path,300,400)
    def test_invalid_measurements_fail_closed(self):
        for bad in (True,0,-1,float('nan')):
            self.work['dimensions']={'width':bad,'height':24,'unit':'in'}
            with self.assertRaises(ValueError):self.make()

if __name__=='__main__':unittest.main()
