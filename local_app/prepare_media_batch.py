"""Build download records from explicitly reviewed cached source selections."""
import hashlib,json,sys
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent.parent
plan=json.loads((ROOT/'.local-assistant/media-plan.json').read_text(encoding='utf8'))
plan.update(json.loads((ROOT/'.local-assistant/media-pages-fourth.json').read_text(encoding='utf8')))
labels={x['@id'].replace('ucr:',''):x['label'] for x in json.loads((ROOT/'.local-assistant/media-entities.json').read_text(encoding='utf8'))}
selections=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
out={}
for key,choice in selections.items():
    page=choice.get('page') or plan[choice.get('from',key)]
    doc=json.loads((ROOT/'.local-assistant/media-review'/(hashlib.sha256(page.encode()).hexdigest()+'.json')).read_text(encoding='utf8'))
    selected=doc['images'][choice['index']] if 'index' in choice else {'url':doc['og_image'],'context':choice['basis']}
    url=selected['url'];ext=Path(urlparse(url).path).suffix.lower()
    if ext not in ('.jpg','.jpeg','.png','.webp','.svg'):ext='.jpg'
    assert key in labels,key
    out[key]={'name':labels[key],'kind':'portrait' if key.startswith('person/') else 'logo','file':key.replace('/','-')+ext,
        'image_url':url,'source_url':page,'credit':choice.get('credit','Wikipedia / Wikimedia Commons' if 'wikipedia.org' in page else urlparse(page).hostname),
        'verified':'2026-12-06','identity_basis':choice.get('basis') or (selected.get('alt','')+' '+selected.get('context','')).strip() or 'Organization logo shown in its named article or official website header.',
        'position':choice.get('position','50% 25%'),'background':choice.get('background','#ffffff')}
target=ROOT/'.local-assistant/media-add-next.json';target.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'prepared':len(out),'output':str(target)}))
