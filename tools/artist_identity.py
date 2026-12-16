"""One artist identity for generated website and future studio templates."""
import json
from pathlib import Path
IDENTITY=json.loads((Path(__file__).resolve().parents[1]/'discovery/artist.json').read_text())
DISPLAY=IDENTITY['displayName']
PERSON={'@type':'Person','@id':'https://waterandinkstudio.netlify.app/artist/#person',
        'url':'https://waterandinkstudio.netlify.app/artist/',
        'name':IDENTITY['legalName'],'alternateName':IDENTITY['alternateNames'],
        'sameAs':['https://www.instagram.com/waterandinkstudio/',
                  'https://www.pinterest.com/waterinkstudio/',
                  'https://www.youtube.com/channel/UCJHUvM8YQDk7Pxge2YCY-rw']}
