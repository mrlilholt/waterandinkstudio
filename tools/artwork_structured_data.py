"""Descriptive discovery metadata. Never invent offers, dates or image rights."""
import math
from urllib.parse import urlparse
from artist_identity import PERSON

BASE = 'https://waterandinkstudio.netlify.app'
ARTIST_ID = PERSON['@id']

def _local_url(path):
    if not isinstance(path, str) or not path.startswith('/') or path.startswith('//'):
        raise ValueError('Expected a canonical local public path')
    parsed = urlparse(path)
    if parsed.query or parsed.fragment or '..' in path.split('/'):
        raise ValueError('Canonical public path cannot contain query, fragment or traversal')
    return BASE + path

def person():
    return {**PERSON, 'sameAs': list(PERSON['sameAs'])}

def artwork_data(work, canonical_path, pixel_width, pixel_height):
    url = _local_url(canonical_path)
    image_url = _local_url(work['image'])
    if any(type(x) is not int or x <= 0 for x in (pixel_width, pixel_height)):
        raise ValueError('Decoded image dimensions required')
    data = {'@context': 'https://schema.org', '@type': 'VisualArtwork',
            '@id': url + '#artwork', 'url': url, 'mainEntityOfPage': url,
            'identifier': work['id'],
            'name': work['title'] + (' / ' + work['japanese'] if work.get('japanese') else ''),
            'creator': person(),
            'image': {'@type': 'ImageObject', '@id': url + '#image',
                      'contentUrl': image_url, 'url': image_url,
                      'width': pixel_width, 'height': pixel_height,
                      'caption': work.get('alt') or work['title'],
                      'representativeOfPage': True}}
    if work.get('medium'):
        data['artMedium'] = work['medium']
    d = work.get('dimensions')
    if d and d.get('unit') == 'in':
        for key in ('width', 'height'):
            value = d.get(key)
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError('Verified positive physical dimensions required')
            data[key] = {'@type': 'QuantitativeValue', 'value': value, 'unitCode': 'INH'}
    # Unknown availability is not InStock. Purchase price is not licensing permission.
    # Artwork creation year cannot be inferred from an upload or generation timestamp.
    return data
