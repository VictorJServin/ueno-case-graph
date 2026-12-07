"""Download the explicitly reviewed public image catalog; never run during refresh."""
import hashlib
import json
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MEDIA=Path(__file__).with_name('media')

def download(item):
    key,record=item
    target=MEDIA/record['file']
    request=urllib.request.Request(record['image_url'],headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(request,timeout=30) as response:
        body=response.read(8_000_001)
        if len(body)>8_000_000:raise ValueError('Image too large: '+key)
        if not response.headers.get('Content-Type','').startswith('image/'):raise ValueError('Not an image: '+key)
    if target.suffix=='.svg':
        root=ET.fromstring(body)
        for node in root.iter():
            if node.tag.split('}')[-1].lower() in ('script','foreignobject','image'):raise ValueError('Active SVG: '+key)
            if any(k.lower().startswith('on') or ('href' in k and not v.startswith('#')) for k,v in node.attrib.items()):raise ValueError('External SVG content: '+key)
    elif not (body.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')) or (body[:4]==b'RIFF' and body[8:12]==b'WEBP')):raise ValueError('Unrecognized image: '+key)
    target.write_bytes(body)
    return key,len(body),hashlib.sha256(body).hexdigest()

if __name__=='__main__':
    catalog=json.loads((MEDIA/'catalog.json').read_text(encoding='utf-8'))
    for result in ThreadPoolExecutor(6).map(download,catalog.items()):print(*result)
