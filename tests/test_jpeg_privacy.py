import sys,tempfile,unittest,hashlib
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from jpeg_privacy import prepare
class PrivacyTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.src=self.root/'original.jpg';exif=Image.Exif();exif[270]='private test metadata';exif[274]=1;Image.new('RGB',(17,23),(20,40,60)).save(self.src,exif=exif);self.before=self.src.read_bytes()
 def test_lossless_metadata_removal_preserves_original_and_pixels(self):
  target=self.root/'review.jpg';receipt=prepare(self.src,target);self.assertEqual(self.src.read_bytes(),self.before);self.assertTrue(receipt['pixels_equal']);self.assertNotEqual(receipt['source_sha256'],receipt['copy_sha256'])
  with Image.open(target) as im:self.assertFalse(im.getexif())
  self.assertEqual(prepare(self.src,target),receipt)
 def test_original_destination_rejected(self):
  with self.assertRaises(ValueError):prepare(self.src,self.src)
  self.assertEqual(self.src.read_bytes(),self.before)
 def test_existing_unrelated_destination_preserved(self):
  target=self.root/'review.jpg';target.write_bytes(b'keep this')
  with self.assertRaises(ValueError):prepare(self.src,target)
  self.assertEqual(target.read_bytes(),b'keep this')
 def test_orientation_not_silently_changed(self):
  exif=Image.Exif();exif[274]=6;Image.new('RGB',(17,23)).save(self.src,exif=exif);target=self.root/'review.jpg'
  with self.assertRaises(ValueError):prepare(self.src,target)
  self.assertFalse(target.exists())
