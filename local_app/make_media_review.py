"""Create a local visual review page; original media files are not modified."""
import json,html
from pathlib import Path
root=Path(__file__).resolve().parent
catalog=json.loads((root/'media/catalog.json').read_text(encoding='utf8'))
cards=[]
for key,m in catalog.items():
    if m['kind']!='portrait':continue
    cards.append('<figure><b>'+html.escape(key)+'</b><div class="source"><img src="../local_app/media/'+html.escape(m['file'])+'"></div><small>'+html.escape(m['file'])+'</small></figure>')
body='''<!doctype html><meta charset="utf-8"><title>Ueno portrait framing review</title><style>body{margin:0;background:#e6ece9;font:14px Arial}main{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:12px}figure{margin:0;background:white;padding:8px;min-width:0}b{display:block;height:32px;font-size:12px}.source{height:225px;display:flex;align-items:center;justify-content:center;background:#dfe4e6}.source img{max-width:100%;max-height:100%;object-fit:contain}small{display:block;height:22px}</style><main>'''+''.join(cards)+'</main>'
target=root.parent/'.local-assistant/media-framing-review.html';target.write_text(body,encoding='utf8');print(target)
