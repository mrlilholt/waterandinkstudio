"""One artist identity for generated website and future studio templates."""
import json
from pathlib import Path
IDENTITY=json.loads((Path(__file__).resolve().parents[1]/'discovery/artist.json').read_text())
DISPLAY=IDENTITY['displayName']
PERSON={'@type':'Person','name':IDENTITY['legalName'],'alternateName':IDENTITY['alternateNames']}
