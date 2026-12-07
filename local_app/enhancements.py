"""Reviewed local additions to the generated artifact, retained across remote syncs."""
import json
from pathlib import Path

LOCAL=Path(__file__).resolve().parent
MEDIA=LOCAL.parent/'site/media'

def financial_update():
    return json.loads((LOCAL/'financial_update.json').read_text(encoding='utf-8'))

def catalog(directory=None):
    return json.loads(((Path(directory) if directory else MEDIA)/'catalog.json').read_text(encoding='utf-8'))

def patch(path,old,new):
    text=path.read_text(encoding='utf-8')
    if text.count(old)!=1:raise ValueError('Upstream presentation changed; review local enhancement anchor: '+path.name)
    path.write_text(text.replace(old,new),encoding='utf-8')

def enhance(public):
    # New snapshots carry the same reviewed additions in the publishable source.
    # Retain legacy support for older immutable snapshots without patching twice.
    if 'name="ueno-shared-enhancements"' in (public/'index.html').read_text(encoding='utf-8'):
        return
    missing=public/'data/missing_money.json'
    data=json.loads(missing.read_text(encoding='utf-8'));update=financial_update()
    # Keep every historical input and model intact. Never relabel it as a regulator estimate.
    if data['headline'].get('as_of','')<update['as_of']:
        data['current_report']=update
        missing.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    patch(public/'index.html','<script src="js/prov.js"></script>','<script src="js/prov.js"></script>\n<link rel="stylesheet" href="/entity-media.css">\n<script src="/media/catalog.js"></script>\n<script src="/entity-media.js"></script>\n<script src="/current-finance.js"></script>')
    patch(public/'js/network.js','n.r = radius(n.deg);','n.r = UC.media.get(n.id) ? Math.max(22, radius(n.deg)) : radius(n.deg);')
    patch(public/'js/network.js','ctx.fill(); ctx.stroke(); ctx.setLineDash([]);','ctx.fill(); UC.media.draw(ctx,n.id,n.x,n.y,n.r,draw); ctx.stroke(); ctx.setLineDash([]);')
    patch(public/'js/people.js','head.appendChild(h("h2", null, UC.label(id)));','head.appendChild(h("h2", null, UC.label(id)));\n    var photo = UC.media.card(id); if (photo) head.appendChild(photo);')
    patch(public/'js/people.js','listEl.appendChild(b);','b.prepend(UC.media.avatar(p["@id"],UC.label(p["@id"]))); listEl.appendChild(b);')
    patch(public/'js/network.js','if (p.business) panel.appendChild','var photo = UC.media.card(id); if (photo) panel.appendChild(photo);\n        if (p.business) panel.appendChild')
    patch(public/'js/app.js','v.render(root, r.sub, UC.state[r.view]);','v.render(root, r.sub, UC.state[r.view]); UC.media.decorate(root,r.view);')
    patch(public/'js/overview.js','if (mm) {','if (mm && mm.current_report) { root.appendChild(UC.currentFinance.card(mm.current_report,true)); }\n      else if (mm) {')
    patch(public/'js/missing.js','function size(root, d, s) {','function size(root, d, s) {\n    if (d.current_report) root.appendChild(UC.currentFinance.historical(d.current_report));')
    patch(public/'js/missing.js','var tabs = [{ id: "size",','if (d.current_report) root.appendChild(UC.currentFinance.card(d.current_report,false));\n      var tabs = [{ id: "size",')
    patch(public/'js/missing.js','L("About this view. ", "Sobre esta vista. ")','d.current_report ? L("About the historical analysis below. ", "Sobre el análisis histórico que sigue. ") : L("About this view. ", "Sobre esta vista. ")')
    missing_js=public/'js/missing.js'
    source=missing_js.read_text(encoding='utf-8')
    line=next(line for line in source.splitlines() if 'This estimate predates' in line)
    patch(missing_js,line,'      if (!d || !d.current_report) '+line.strip())
