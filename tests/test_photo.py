import hashlib,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from prepare_photo import prepare
class PhotoTests(unittest.TestCase):
 def test_derivative_preserves_source_aspect_and_excludes_private_metadata(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);src=root/'original.jpg';exif=Image.Exif();exif[270]='private';Image.new('RGB',(1200,2400)).save(src,exif=exif);raw=src.read_bytes();record={'id':'permanent','source_revision':hashlib.sha256(raw).hexdigest(),'type':'original'};r=prepare(src,record,root);self.assertEqual(src.read_bytes(),raw);self.assertEqual((r['width'],r['height']),(450,900));self.assertTrue(r['exif_removed']);self.assertEqual(prepare(src,record,root),r)
 def test_wrong_hash_and_publication_holds_cannot_generate_images(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);src=root/'original.jpg';Image.new('RGB',(10,20)).save(src);r={'id':'permanent','source_revision':hashlib.sha256(src.read_bytes()).hexdigest(),'type':'original'}
   for change in [{'source_revision':'wrong'},{'publicationHold':True},{'recordRole':'alias'}]:
    with self.assertRaises(ValueError):prepare(src,{**r,**change},root)
   self.assertFalse((root/'discovery').exists())

 def test_cmyk_requires_hash_bound_review_and_verified_profile(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);src=root/'book.jpg';Image.new('CMYK',(10,20)).save(src);digest=hashlib.sha256(src.read_bytes()).hexdigest();record={'id':'book-art','source_revision':digest,'type':'original'};profile=root/'source.icc';profile.write_bytes(b'untrusted profile')
   with self.assertRaises(ValueError):prepare(src,record,root)
   for review in [{'source_sha256':'wrong','target':'sRGB'},{'source_sha256':digest,'target':'CMYK'},{'source_sha256':digest,'target':'sRGB','profile_path':str(profile),'profile_sha256':'wrong'}]:
    with self.assertRaises(ValueError):prepare(src,record,root,color_review=review)
   self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),digest)
   self.assertFalse((root/'discovery').exists())
