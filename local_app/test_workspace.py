import json
import threading
import unittest
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin
from unittest.mock import patch
from knowledge import Knowledge, ROOT, UC, ID
from query_worker import validate
from server import AppServer
from agent import Job, execute_tool


class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb=Knowledge()
        cls.server=AppServer(0,cls.kb)
        cls.url='http://127.0.0.1:'+str(cls.server.server_port)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close()
    def test_saved_queries_execute(self):
        for path in sorted((ROOT/'store/queries').glob('*.rq')):
            with self.subTest(query=path.name):
                result=self.kb.sparql(path.read_text(encoding='utf-8'))
                self.assertGreater(len(result['rows']),0)
    def test_no_remote_or_mutating_queries(self):
        for query in ['INSERT DATA {<urn:a> <urn:b> <urn:c>}','SELECT * WHERE { SERVICE <http://localhost/> {?s ?p ?o} }',
                      'SELECT * FROM <https://example.com/graph> WHERE {?s ?p ?o}',
                      'SELECT * WHERE { { SELECT * WHERE { SERVICE <http://localhost/> {?s ?p ?o} } } }',
                      'CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o}']:
            with self.subTest(query=query):
                with self.assertRaises(Exception):validate(query)
        validate('SELECT ?s WHERE {?s ?p "SERVICE is literal text"} LIMIT 1')
    def test_traversal_preserves_provenance(self):
        rey=self.kb.find_entities('Julio Rey')[0]
        graph=self.kb.traverse(rey['id'],1)
        self.assertTrue(graph['edges'])
        self.assertLessEqual(len(graph['nodes']),65)
        for edge in graph['edges']:self.assertIn('graph',edge)
        assertions=[n for n in graph['nodes'] if n['kind']=='assertion']
        self.assertTrue(assertions)
        self.assertTrue(any(self.kb.evidence(n['id'])['sources'] for n in assertions))
        filtered=self.kb.traverse(rey['id'],2,'rey')
        self.assertTrue(all(e['graph']=='default' or e['graph'].endswith('/rey') for e in filtered['edges']))
    def test_ontology_and_corrected_evidence(self):
        self.assertTrue(any(t['parents'] for t in self.kb.ontology('loan')))
        self.assertTrue(self.kb.search('956 million shortfall'))
        self.assertFalse(any(self.kb.hidden(key) for key in self.kb.docs if key.startswith(ID)))
        self.assertEqual(self.kb.resolve('org:ueno-bank'),ID+'org/ueno-bank')
    def test_tools_issue_real_citations(self):
        job=Job('What is provenance?','unused',[])
        found=execute_tool('search_evidence',{'query':'provenance named graphs'},self.kb,job)
        self.assertTrue(found)
        for hit in found:
            self.assertIn(hit['citation'],job.citations)
            self.assertEqual(job.citations[hit['citation']]['id'],hit['id'])
        with self.assertRaises(ValueError):execute_tool('delete_files',{},self.kb,job)
    def test_dates_come_from_sources(self):
        updates=json.loads((ROOT/'data/updates.json').read_text(encoding='utf-8'))
        self.assertEqual(self.kb.stats()['data_cutoff'],max(r['data_to'] for r in updates))
        snapshot=self.kb.evidence('snapshot:current')
        self.assertIn(self.kb.stats()['data_cutoff'],snapshot['body'])
        self.assertIn(self.kb.commit,snapshot['url'])
        self.assertTrue(self.kb.evidence('update:'+updates[0]['run']))
        self.assertTrue(self.kb.stats()['analysis_cutoffs'])
    def test_case_file_and_assistant_are_both_served(self):
        with urllib.request.urlopen(self.url+'/') as response:html=response.read().decode()
        self.assertIn('Ueno Bank case file',html)
        self.assertIn('/case-assistant.js',html)
        self.assertIn(self.kb.commit,html)
        class Assets(HTMLParser):
            def __init__(self):super().__init__();self.urls=[]
            def handle_starttag(self,tag,attrs):
                attrs=dict(attrs)
                for key in ['src','href']:
                    value=attrs.get(key,'')
                    if value and not value.startswith(('#','http','data:')):self.urls.append(value)
        assets=Assets();assets.feed(html)
        for asset in assets.urls:
            with self.subTest(asset=asset):
                with urllib.request.urlopen(urljoin(self.url+'/',asset)) as response:self.assertEqual(response.status,200)
        for path in ['graph.json','stats.json','missing_money.json','payouts.json','versions.json','updates.json','fibo_mapping.json']:
            with self.subTest(data=path):
                with urllib.request.urlopen(self.url+'/data/'+path) as response:self.assertTrue(json.load(response))
        with urllib.request.urlopen(self.url+'/js/app.js') as response:
            self.assertEqual(response.read(),(self.kb.site_path/'js/app.js').read_bytes())
        with urllib.request.urlopen(self.url+'/assistant/') as response:
            self.assertIn("frame-ancestors 'self'",response.headers['Content-Security-Policy'])
            self.assertIn('/assistant/app.js',response.read().decode())
        self.assertTrue(any('site/data/missing_money.json' in doc.get('path','') for doc in self.kb.docs.values()))
    def test_http_origin_token_and_path_guards(self):
        with urllib.request.urlopen(self.url+'/api/health') as response:self.assertTrue(json.load(response)['ok'])
        attacks=[urllib.request.Request(self.url+'/api/health',headers={'Host':'evil.test'}),
                 urllib.request.Request(self.url+'/api/health',headers={'Origin':'http://evil.test'}),
                 urllib.request.Request(self.url+'/api/query',data=b'{"query":"ASK {}"}',headers={'Content-Type':'application/json'}),
                 urllib.request.Request(self.url+'/../README.md'),
                 urllib.request.Request(self.url+'/data/%2e%2e/%2e%2e/README.md'),
                 urllib.request.Request(self.url+'/data/build_graph.py'),
                 urllib.request.Request(self.url+'/api/shutdown',data=b'{}',headers={'Content-Type':'application/json'})]
        for req in attacks:
            with self.subTest(url=req.full_url):
                with self.assertRaises(urllib.error.HTTPError) as caught:urllib.request.urlopen(req)
                self.assertIn(caught.exception.code,(403,404))
        req=urllib.request.Request(self.url+'/api/query',data=b'{"query":"ASK {?s ?p ?o}"}',headers={'Content-Type':'application/json','X-Ueno-Token':self.server.token})
        with urllib.request.urlopen(req) as response:self.assertTrue(json.load(response)['boolean'])

    def test_reviewed_media_and_current_financial_report(self):
        from enhancements import catalog
        for key,m in catalog().items():
            with self.subTest(entity=key):
                self.assertIn('https://w3id.org/ueno-case/id/'+key,self.kb.entities)
                self.assertTrue(m['identity_basis']);self.assertTrue(m['source_url'].startswith('https://'))
                with urllib.request.urlopen(self.url+'/media/'+m['file']) as response:
                    self.assertTrue(response.headers['Content-Type'].startswith('image/'))
                    self.assertGreater(len(response.read()),100)
        with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(self.url+'/media/../server.py')
        with urllib.request.urlopen(self.url+'/data/missing_money.json') as response:data=json.load(response)
        self.assertEqual(data['current_report']['central'],1900000000)
        self.assertEqual(data['current_report']['as_of'],'2026-12-03')
        self.assertEqual(data['headline']['central'],955600000)
        self.assertEqual(data['headline']['as_of'],'2026-11-20')
        evidence=self.kb.evidence(data['current_report']['id'])
        self.assertIn('2026-12-03',evidence['body'])
        self.assertEqual(len(evidence['sources']),4)
        with urllib.request.urlopen(self.url+'/assistant/') as response:html=response.read().decode()
        self.assertLess(html.index('/entity-media.js'),html.index('/assistant/app.js'))


if __name__=='__main__':unittest.main()
