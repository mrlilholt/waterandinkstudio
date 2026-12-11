#!/usr/bin/env python3
"""Create a location-free review copy without re-encoding JPEG artwork.
Never overwrites the original or an unrelated destination. No upload/network.
"""
import argparse,hashlib,io,json
from pathlib import Path
from PIL import Image

def strip_metadata(data):
    if data[:2]!=b'\xff\xd8':raise ValueError('JPEG source required')
    result=bytearray(data[:2]);i=2
    while i<len(data):
        start=i
        if data[i]!=255:raise ValueError('Malformed JPEG marker')
        i+=1
        while i<len(data) and data[i]==255:i+=1
        if i>=len(data):raise ValueError('Truncated JPEG marker')
        marker=data[i];i+=1
        if marker==218:
            scan=data[start:];result.extend(scan)
            return bytes(result),hashlib.sha256(scan).hexdigest()
        if marker in (1,217) or 208<=marker<=215:result.extend(data[start:i]);continue
        length=int.from_bytes(data[i:i+2],'big');end=i+length
        if length<2 or end>len(data):raise ValueError('Truncated JPEG segment')
        if marker not in (225,237,254):result.extend(data[start:end])
        i=end
    raise ValueError('JPEG scan missing')

def prepare(source,target):
    source=Path(source);target=Path(target)
    if source.resolve()==target.resolve():raise ValueError('Original cannot be the destination')
    original=source.read_bytes();clean,scan=strip_metadata(original)
    with Image.open(io.BytesIO(original)) as old,Image.open(io.BytesIO(clean)) as new:
        if old.getexif().get(274,1)!=1:raise ValueError('Nonstandard orientation needs separate review; no output written')
        if old.size!=new.size or old.mode!=new.mode or old.tobytes()!=new.tobytes():raise ValueError('Pixel verification failed')
        if new.getexif():raise ValueError('EXIF remains')
        size=old.size;pixels=hashlib.sha256(old.tobytes()).hexdigest()
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        if target.read_bytes()!=clean:raise ValueError('Destination exists with different bytes')
    else:
        with target.open('xb') as output:output.write(clean)
    if source.read_bytes()!=original:raise RuntimeError('Source changed during preparation; reconcile before use')
    return {'source_sha256':hashlib.sha256(original).hexdigest(),'copy_sha256':hashlib.sha256(clean).hexdigest(),'compressed_scan_sha256':scan,'decoded_pixels_sha256':pixels,'width':size[0],'height':size[1],'pixels_equal':True,'exif_removed':True,'status':'PRIVATE_REVIEW_COPY_NOT_UPLOADED'}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('source');parser.add_argument('target');args=parser.parse_args();print(json.dumps(prepare(args.source,args.target),indent=2))
