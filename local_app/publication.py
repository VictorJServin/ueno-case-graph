"""Build the repository's actual published case file in a private local cache."""
import hashlib
import json
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from enhancements import LOCAL, MEDIA, enhance


def prepare_site(root, cache, graph_fingerprint):
    root=Path(root);cache=Path(cache).resolve()
    digest=hashlib.sha256(('publication-v1:'+graph_fingerprint).encode())
    inputs=[root/'make_pub.py']+sorted(p for p in (root/'site').rglob('*') if p.is_file())
    if (root/'tools/build_raw_graph.py').exists():inputs.append(root/'tools/build_raw_graph.py')
    for path in inputs:
        digest.update(path.relative_to(root).as_posix().encode());digest.update(path.read_bytes())
    for path in [LOCAL/'enhancements.py',LOCAL/'financial_update.json',MEDIA/'catalog.json']:
        digest.update(path.name.encode());digest.update(path.read_bytes())
    fingerprint=digest.hexdigest();manifest=cache/'publication.json'
    if manifest.exists():
        record=json.loads(manifest.read_text(encoding='utf-8'))
        public=Path(record['public'])
        if record['fingerprint']==fingerprint and (public/'index.html').exists():return public
    stage=cache/('publication-'+uuid.uuid4().hex[:12])
    stage.mkdir(parents=True)
    # The upstream publisher removes its ./pub before creating it. It runs only
    # in this new, verified cache directory; never in the source checkout.
    public=(stage/'pub').resolve()
    if not stage.resolve().is_relative_to(cache) or not public.is_relative_to(cache) or public.exists():
        raise ValueError('Publication directory is not a new local cache directory.')
    shutil.copytree(root/'site',stage/'site')
    for path in (cache/'generated').iterdir():
        if path.is_file():shutil.copy2(path,stage/'site/data'/path.name)
    result=subprocess.run([sys.executable,'-X','utf8',str(root/'make_pub.py')],cwd=stage,capture_output=True,text=True,
                          encoding='utf-8',timeout=180,check=True)
    if 'still mentioning: []' not in result.stdout:
        raise ValueError('The repository publication privacy check did not pass.')
    required=['graph.json','stats.json','payouts.json','missing_money.json','versions.json','updates.json']
    for name in required:json.loads((public/'data'/name).read_text(encoding='utf-8'))
    enhance(public)
    record={'fingerprint':fingerprint,'public':str(public),'publisher_check':result.stdout.strip()}
    pending=manifest.with_suffix('.tmp');pending.write_text(json.dumps(record),encoding='utf-8');pending.replace(manifest)
    return public
