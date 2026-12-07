"""Local, sourced retrieval over the corrected RDF graph and repository documents."""
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import unicodedata
import uuid
from collections import defaultdict, deque
from pathlib import Path
import pyoxigraph as ox
from publication import prepare_site
from enhancements import financial_update

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.local-assistant'
UC = 'https://w3id.org/ueno-case/ont#'
ID = 'https://w3id.org/ueno-case/id/'
RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
RDFS = 'http://www.w3.org/2000/01/rdf-schema#'
PROV = 'http://www.w3.org/ns/prov#'
BASE = 'https://github.com/VictorJServin/ueno-case-graph'
SCOPE = 'scope/S-7eabb692948f'


def short(value):
    if value.startswith(ID):
        return value[len(ID):]
    return re.split(r'[/#]', value)[-1]


def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.lower()) if not unicodedata.combining(c))


def prepare(root=ROOT, cache=CACHE):
    cache.mkdir(parents=True,exist_ok=True)
    paths = sorted((root / 'data/raw').glob('*.jsonl')) + sorted((root/'data').glob('*.ttl')) + sorted((root/'data').glob('*.json')) + [root/'data/build_graph.py']
    digest = hashlib.sha256()
    for p in paths:
        digest.update(p.name.encode()); digest.update(p.read_bytes())
    stamp = digest.hexdigest()
    manifest = cache/'build.json'
    if manifest.exists() and json.loads(manifest.read_text())['fingerprint'] == stamp and Path(json.loads(manifest.read_text())['store']).exists():
        return json.loads(manifest.read_text())
    generated = cache/'generated'
    generated.mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(root/'data/build_graph.py'), '--site', str(generated), '--report', str(cache/'merge_report.md'), '--quiet'], cwd=root, check=True, capture_output=True, timeout=180)
    # Versioned store directories avoid deleting or moving a user's existing graph.
    target = cache/('store-'+stamp[:12]+'-'+uuid.uuid4().hex[:8])
    if not target.exists():
        store = ox.Store(str(target))
        store.bulk_load(path=str(generated/'graph.trig'), format=ox.RdfFormat.TRIG)
        store.bulk_load(path=str(root/'data/ontology.ttl'), format=ox.RdfFormat.TURTLE, to_graph=ox.NamedNode(ID+'graph/ontology'))
        store.flush()
        del store
    build={'fingerprint':stamp,'store':str(target)}
    pending=manifest.with_suffix('.tmp')
    pending.write_text(json.dumps(build),encoding='utf-8');pending.replace(manifest)
    return build


class Knowledge:
    def __init__(self,root=ROOT,cache=CACHE,commit=None):
        self.root=Path(root)
        self.build = prepare(self.root,Path(cache))
        self.store_path = self.build['store']
        self.store = ox.Store.read_only(self.store_path)
        try:
            self.commit = commit or subprocess.check_output(['git','-C',str(self.root),'rev-parse','HEAD'],stderr=subprocess.DEVNULL,text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            self.commit = 'main'
            # Background Windows processes can have a different Git PATH/trust
            # context. Resolve this checkout's own HEAD without changing Git config.
            git_dir=self.root/'.git'
            if git_dir.is_dir():
                head=(git_dir/'HEAD').read_text(encoding='utf-8').strip()
                if re.fullmatch(r'[0-9a-f]{40}',head):self.commit=head
                elif head.startswith('ref: '):
                    ref=(git_dir/head[5:]).resolve()
                    if ref.is_relative_to(git_dir.resolve()) and ref.exists():
                        value=ref.read_text(encoding='utf-8').strip()
                        if re.fullmatch(r'[0-9a-f]{40}',value):self.commit=value
        self.out = defaultdict(list)
        self.inc = defaultdict(list)
        self.labels = {}
        self.types = defaultdict(set)
        self.docs = {}
        for q in self.store:
            s,p,o = q.subject.value,q.predicate.value,q.object
            g = q.graph_name.value if isinstance(q.graph_name,ox.NamedNode) else 'default'
            self.out[s].append((p,o,g))
            if isinstance(o,ox.NamedNode): self.inc[o.value].append((s,p,g))
            if p == RDFS+'label' and (s not in self.labels or getattr(o,'language',None)=='en'):
                self.labels[s] = o.value
            if p == RDF+'type': self.types[s].add(o.value)
        self.entities = sorted([s for s,t in self.types.items() if t & {UC+'Person',UC+'Company',UC+'Organisation',UC+'Organization',UC+'Institution',UC+'Regulator',UC+'PublicBody',UC+'Authority'}],key=lambda s:self.label(s))
        self.terms = sorted([s for s in self.out if s.startswith(UC) and self.types[s]],key=lambda s:self.label(s))
        self.index = sqlite3.connect(':memory:',check_same_thread=False)
        self.index.execute('CREATE VIRTUAL TABLE evidence USING fts5(key UNINDEXED,title,body,kind UNINDEXED, tokenize="unicode61 remove_diacritics 2")')
        for s in self.out:
            if s.startswith(ID) and self.types[s] and not self.hidden(s):
                self.add(self.node_evidence(s))
        files = [self.root/'README.md',self.root/'SPEC.md']
        for folder in ['analysis','reports','research_notes','docs']:
            files += sorted((self.root/folder).glob('*.md'))
        files += sorted((self.root/'analysis').glob('*.json'))
        files += [self.root/'site/data'/name for name in ['missing_money.json','payouts.json','versions.json'] if (self.root/'site/data'/name).exists()]
        for p in files:
            body=p.read_text(encoding='utf-8'); path=p.relative_to(self.root).as_posix()
            for i,chunk in enumerate(self.chunks(body)):
                self.add({'id':f'doc:{path}:{i+1}','title':f'{path} · section {i+1}','kind':'document','body':chunk,
                          'path':path,'url':self.file_url(path),'sources':[],'voice':'document','confidence':'not assigned'})
        latest = sorted((self.root/'inbox/dossiers').glob('*.json'))[-1]
        dossier=json.loads(latest.read_text(encoding='utf-8'))
        self.latest = {'file':latest.name,'generated_at':dossier.get('generated_at'),'version':dossier.get('version')}
        self.current_financial=financial_update()
        self.add({'id':self.current_financial['id'],'title':'Current missing money: BCP exclusion balance reported 3 December 2026; historical November 20 model',
                  'kind':'document','body':json.dumps(self.current_financial,ensure_ascii=False,indent=2),
                  'url':self.current_financial['sources'][1]['url'],'sources':self.current_financial['sources'],
                  'voice':'BCP statement as reported by EFE / ABC and La Nación','confidence':'source attribution verified; not an audit'})
        self.updates=json.loads((self.root/'data/updates.json').read_text(encoding='utf-8'))
        self.data_cutoff=max((r.get('data_to','') for r in self.updates),default='') or None
        self.analysis_cutoffs={p.name:json.loads(p.read_text(encoding='utf-8'))['cutoff']
                               for p in sorted((self.root/'analysis').glob('*.json'))
                               if 'cutoff' in json.loads(p.read_text(encoding='utf-8'))}
        for update in self.updates:
            update_id=update.get('run') or update['executed_at']
            self.add({'id':'update:'+update_id,'title':'Repository update '+update_id,'kind':'document',
                      'body':json.dumps(update,ensure_ascii=False,indent=2),'path':'data/updates.json',
                      'url':self.file_url('data/updates.json'),'sources':[],'voice':'repository update log','confidence':'not assigned'})
        self.add({'id':'snapshot:current','title':'Current repository snapshot and source dates','kind':'document',
                  'body':json.dumps({'commit':self.commit,'dossier':self.latest,'data_cutoff':self.data_cutoff,
                                    'analysis_cutoffs':self.analysis_cutoffs,'latest_applied_update':self.updates[0] if self.updates else None},ensure_ascii=False,indent=2),
                  'url':self.file_url('data/updates.json'),'sources':[],'voice':'repository metadata','confidence':'not assigned'})
        for claim in dossier.get('claims',[]):
            key='dossier:'+str(claim['id'])
            self.add({'id':key,'title':str(claim['id'])+' · '+claim.get('statement','')[:100], 'kind':'dossier',
                      'body':json.dumps(claim,ensure_ascii=False,indent=2),'path':latest.relative_to(self.root).as_posix(),
                      'url':self.file_url(latest.relative_to(self.root).as_posix()),'sources':claim.get('sources',[]),
                      'voice':'dossier compilation','confidence':str(claim.get('confidence','not assigned'))})
        self.index.commit()
        self.site_path=prepare_site(self.root,Path(cache),self.build['fingerprint'])

    @staticmethod
    def chunks(text, size=3000):
        while text:
            end=text.rfind('\n',0,size) if len(text)>size else len(text)
            if end < size//2 and len(text)>size: end=size
            yield text[:end]
            text=text[end:].lstrip('\n')

    def file_url(self,path): return f'{BASE}/blob/{self.commit}/{path}'
    def label(self,s): return self.labels.get(s,short(s))
    def resolve(self,s):
        if s in self.out: return s
        if ID+s in self.out: return ID+s
        if ID+s.replace(':','/') in self.out: return ID+s.replace(':','/')
        if UC+s in self.out: return UC+s
        raise ValueError('No such graph node. Search entities or ontology first.')
    def values(self,s,p): return [o.value for predicate,o,g in self.out.get(s,[]) if predicate==p]
    def hidden(self,s): return any(v.lower() in ('true','1') for v in self.values(s,UC+'hidden'))
    def voice(self,s):
        return ', '.join(self.label(v) for v in self.values(s,UC+'assertedBy')) or 'not assigned'

    def node_evidence(self,s):
        fields=[];sources=[];graphs=set()
        for p,o,g in sorted(self.out.get(s,[]),key=lambda x:x[0]):
            val=self.label(o.value)+' <'+o.value+'>' if isinstance(o,ox.NamedNode) else o.value
            fields.append(self.label(p)+': '+val);graphs.add(g)
            if p==PROV+'wasDerivedFrom':
                urls=[]
                for sp,so,sg in self.out.get(o.value,[]):
                    if short(sp).lower() in ('url','sourceurl','sameas') and so.value.startswith(('https://','http://')): urls.append(so.value)
                sources.append({'id':o.value,'title':self.label(o.value),'url':urls[0] if urls else '',
                                'details':'\n'.join(short(sp)+': '+so.value for sp,so,sg in self.out.get(o.value,[]))[:2500]})
        kind='ontology' if s.startswith(UC) else ('entity' if s in self.entities else 'assertion')
        description=next((o.value for p,o,g in self.out.get(s,[]) if short(p)=='description' and getattr(o,'language',None)=='en'),'')
        title=self.label(s)
        if title==short(s) and description:title+=' · '+description[:110]
        return {'id':s,'title':title,'kind':kind,'body':'\n'.join(fields),'sources':sources,'graphs':sorted(graphs),
                'voice':self.voice(s),'confidence':', '.join(self.values(s,UC+'confidence')) or 'not assigned',
                'types':[self.label(t) for t in sorted(self.types[s])], 'hidden':self.hidden(s), 'url':''}

    def add(self,doc):
        self.docs[doc['id']]=doc
        self.index.execute('INSERT INTO evidence VALUES(?,?,?,?)',(doc['id'],doc['title'],doc['body'],doc['kind']))

    def evidence(self,key):
        if key in self.docs: return self.docs[key]
        return self.node_evidence(self.resolve(key))

    def search(self,query,limit=8,kind='all'):
        terms=re.findall(r'[^\W_]+',normalized(query),re.UNICODE)
        stop={'the','and','what','how','does','are','was','with','from','that','this','about','which','have','show','tell','me','can','you','que','como','los','las','del','para','una','por','con','el','la','de','en','is','to','of','a','an'}
        terms=[t for t in terms if t not in stop and len(t)>1][:24]
        if not terms: return []
        match=' OR '.join('"'+t+'"*' for t in terms)
        rows=self.index.execute('SELECT key, snippet(evidence,2,"",""," … ",36),bm25(evidence,0,4,1,0) rank FROM evidence WHERE evidence MATCH ? ORDER BY rank LIMIT 80',(match,)).fetchall()
        numbers=[t for t in terms if t.isdigit()]
        rows.sort(key=lambda row:row[2]-sum(30 for n in numbers if re.search(r'\b'+re.escape(n),self.docs[row[0]]['body'])),reverse=False)
        result=[]
        for key,snippet,rank in rows:
            d=self.docs[key]
            if kind!='all' and d['kind']!=kind: continue
            result.append({k:d[k] for k in ('id','title','kind','voice','confidence') } | {'excerpt':snippet,'score':round(-rank,3)})
            if len(result)>=min(int(limit),25): break
        return result

    def find_entities(self,query='',limit=20):
        words=normalized(query).split()
        matches=[]
        for s in self.entities:
            content=normalized(self.label(s)+' '+short(s)+' '+' '.join(o.value for p,o,g in self.out[s] if short(p) in ('altLabel','alias','aliases')))
            if not words or all(w in content for w in words):
                matches.append({'id':s,'label':self.label(s),'types':[self.label(t) for t in sorted(self.types[s])],'connections':len(self.inc[s])+len(self.out[s])})
        return matches[:min(int(limit),50)]

    def node(self,s):
        return {'id':s,'label':self.label(s),'kind':'entity' if s in self.entities else ('ontology' if s.startswith(UC) else 'assertion'),
                'types':[self.label(t) for t in sorted(self.types[s])], 'voice':self.voice(s)}

    def traverse(self,node_id,depth=1,voice='all',max_nodes=65):
        root=self.resolve(node_id);depth=max(1,min(2,int(depth)))
        nodes={root:self.node(root)};edges=[];seen=set();queue=deque([(root,0)]);truncated=False
        skip={RDF+'type',RDFS+'label',PROV+'wasDerivedFrom',UC+'assertedBy',UC+'confidence',UC+'sourceTier'}
        while queue:
            current,level=queue.popleft()
            if level>=depth*2:continue
            adjacent=[(current,p,o.value,g) for p,o,g in self.out[current] if isinstance(o,ox.NamedNode)]
            adjacent += [(s,p,current,g) for s,p,g in self.inc[current]]
            for s,p,o,g in sorted(adjacent):
                if p in skip or not s.startswith(ID) or not o.startswith(ID) or self.hidden(s) or self.hidden(o):continue
                if any(self.types[x] & {UC+'Correction',UC+'PartyDescription'} for x in [s,o]):continue
                if any(UC+'Source' in self.types[x] for x in [s,o]):continue
                if voice!='all' and g!='default' and not g.endswith('/'+voice):continue
                other=o if current==s else s
                if other not in nodes:
                    if len(nodes)>=max_nodes:truncated=True;continue
                    nodes[other]=self.node(other);queue.append((other,level+1))
                key=(s,p,o,g)
                if key not in seen:
                    seen.add(key);edges.append({'from':s,'to':o,'predicate':p,'label':self.label(p),'graph':g})
                if len(edges)>=140:truncated=True;break
            if len(edges)>=140:break
        return {'root':root,'nodes':list(nodes.values()),'edges':edges,'truncated':truncated,'depth':depth,
                'note':'Edges are sourced assertions, not findings. Direct record, press and analysis graphs remain distinguishable.'}

    def ontology(self,query=''):
        needle=normalized(query)
        result=[]
        for s in self.terms:
            if needle and needle not in normalized(self.label(s)+' '+short(s)): continue
            result.append({'id':s,'label':self.label(s),'types':[short(t) for t in sorted(self.types[s])],
                'parents':[{'id':p,'label':self.label(p)} for p in self.values(s,RDFS+'subClassOf')+self.values(s,RDFS+'subPropertyOf')],
                'description':next((o.value for p,o,g in self.out[s] if p==RDFS+'comment' and getattr(o,'language',None)=='en'),''),
                'instances':len([x for x,p,g in self.inc[s] if p==RDF+'type'])})
        return result

    def sparql(self,query):
        try:
            p=subprocess.run([sys.executable,str(Path(__file__).with_name('query_worker.py')),self.store_path],
                             input=json.dumps({'query':query}),text=True,capture_output=True,timeout=12,encoding='utf-8')
        except subprocess.TimeoutExpired:
            raise ValueError('Query exceeded the 12-second limit. Add a narrower pattern or LIMIT.')
        result=json.loads(p.stdout)
        if result.get('error'): raise ValueError(result['error'])
        return result

    def stats(self):
        return {'quads':len(self.store),'entities':len(self.entities),'evidence':len(self.docs),'ontology_terms':len(self.terms),
                'graphs':[g.value for g in self.store.named_graphs()], 'commit':self.commit,'scope':SCOPE,'latest':self.latest,
                'fingerprint':self.build['fingerprint'],'analysis_cutoffs':self.analysis_cutoffs,'data_cutoff':self.data_cutoff,
                'current_financial_report':{k:self.current_financial[k] for k in ['id','as_of','central','currency','verified_at']}}
