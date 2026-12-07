"""Personal loopback-only Ueno research workspace."""
import argparse
import json
import mimetypes
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse, unquote
from agent import Job, run, models, DEFAULT_MODEL
from knowledge import Knowledge, ROOT
from refresh import Refresh, load_active
from enhancements import LOCAL, MEDIA, catalog

STATIC=Path(__file__).with_name('static')


class AppServer(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def server_bind(self):
        # Windows SO_REUSEADDR can let two servers bind the same localhost port.
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()
    def __init__(self,port,kb):
        super().__init__(('127.0.0.1',port),Handler)
        self.kb=kb;self.jobs={};self.token=secrets.token_urlsafe(32)
        self.refresh=Refresh(self)
        actual_port=self.server_address[1]
        self.allowed_hosts={f'127.0.0.1:{actual_port}',f'localhost:{actual_port}'}


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,status,value,content_type='application/json; charset=utf-8'):
        body=json.dumps(value,ensure_ascii=False).encode() if isinstance(value,(dict,list)) else value
        self.send_response(status)
        self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        ancestors="'self'" if urlparse(self.path).path.startswith('/assistant/') else "'none'"
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; frame-src 'self'; frame-ancestors "+ancestors+"; base-uri 'none'; form-action 'self'")
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def guard(self,write=False):
        if self.headers.get('Host') not in self.server.allowed_hosts:
            self.send(403,{'error':'This workspace is available only through localhost.'});return False
        origin=self.headers.get('Origin')
        if origin and origin not in {'http://'+h for h in self.server.allowed_hosts}:
            self.send(403,{'error':'Cross-origin requests are not allowed.'});return False
        if write and not secrets.compare_digest(self.headers.get('X-Ueno-Token',''),self.server.token):
            self.send(403,{'error':'Reload this local page before trying again.'});return False
        return True
    def do_GET(self):
        if not self.guard():return
        url=urlparse(self.path);q=parse_qs(url.query)
        arg=lambda name,default='':q.get(name,[default])[0]
        kb=self.server.kb
        media_path=kb.site_path/'media'
        if not (media_path/'catalog.json').exists():media_path=MEDIA
        try:
            if url.path=='/api/bootstrap':
                try:available=models();model_error=''
                except Exception:available=[];model_error='Ollama is not reachable.'
                saved=[{'id':p.stem,'title':p.read_text(encoding='utf-8').splitlines()[0].lstrip('# '),'query':p.read_text(encoding='utf-8')} for p in sorted((kb.root/'store/queries').glob('*.rq'))]
                self.send(200,{'token':self.server.token,'stats':kb.stats(),'freshness':self.server.refresh.status(),'models':available,'default_model':DEFAULT_MODEL if DEFAULT_MODEL in available else next(iter(available),''),'model_error':model_error,'queries':saved})
            elif url.path=='/api/freshness':self.send(200,{'stats':kb.stats(),'freshness':self.server.refresh.status()})
            elif url.path=='/api/search':self.send(200,{'results':kb.search(arg('q'),20,arg('kind','all'))})
            elif url.path=='/api/entities':self.send(200,{'results':kb.find_entities(arg('q'),30)})
            elif url.path=='/api/graph':self.send(200,kb.traverse(arg('id','org:ueno-bank'),int(arg('depth','1')),arg('voice','all')))
            elif url.path=='/api/ontology':self.send(200,{'results':kb.ontology(arg('q'))})
            elif url.path=='/api/evidence':self.send(200,kb.evidence(arg('id')))
            elif url.path.startswith('/api/jobs/'):
                job=self.server.jobs.get(url.path.rsplit('/',1)[-1])
                self.send(200,job.snapshot()) if job else self.send(404,{'error':'Question no longer available. Ask it again.'})
            elif url.path=='/api/health':self.send(200,{'ok':True,'scope':kb.stats()['scope'],'api_version':3,'commit':kb.commit})
            elif url.path in ('/','/index.html'):
                html=(kb.site_path/'index.html').read_text(encoding='utf-8')
                extras='<meta name="ueno-snapshot" content="'+kb.commit+'"><link rel="stylesheet" href="/case-assistant.css"><script src="/case-assistant.js" defer></script>'
                self.send(200,html.replace('</head>',extras+'</head>').encode('utf-8'),'text/html; charset=utf-8')
            elif url.path=='/media/catalog.js':
                self.send(200,('window.UenoMediaCatalog='+json.dumps(catalog(media_path),ensure_ascii=False)+';').encode('utf-8'),'text/javascript; charset=utf-8')
            elif url.path.startswith('/media/'):
                name=url.path.removeprefix('/media/')
                if name not in {m['file'] for m in catalog(media_path).values()}:
                    self.send(404,{'error':'Not found.'});return
                body=(media_path/name).read_bytes()
                content_type='image/webp' if body[:4]==b'RIFF' else mimetypes.guess_type(name)[0]
                self.send(200,body,content_type)
            elif url.path in ('/assistant/','/assistant/index.html','/assistant/app.js','/assistant/styles.css','/app.js','/styles.css','/case-assistant.js','/case-assistant.css','/entity-media.js','/entity-media.css','/current-finance.js'):
                path=STATIC/('index.html' if url.path.endswith('/') else url.path.rsplit('/',1)[-1])
                content_type={'.html':'text/html','.js':'text/javascript','.css':'text/css'}[path.suffix]
                self.send(200,path.read_bytes(),content_type+'; charset=utf-8')
            elif url.path.startswith(('/js/','/css/','/data/')):
                relative=unquote(url.path).lstrip('/')
                path=(kb.site_path/relative).resolve()
                if not path.is_relative_to(kb.site_path.resolve()) or '..' in Path(relative).parts or not path.is_file() or path.suffix not in ('.js','.css','.json','.txt','.md','.svg'):
                    self.send(404,{'error':'Not found.'});return
                content_type={'.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml'}.get(path.suffix,'text/plain')
                self.send(200,path.read_bytes(),content_type+'; charset=utf-8')
            else:self.send(404,{'error':'Not found.'})
        except (ValueError,KeyError) as exc:self.send(400,{'error':str(exc)[:600]})
        except Exception:self.send(500,{'error':'The local request failed. Restart the workspace if it persists.'})
    def do_POST(self):
        if not self.guard(write=True):return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<=0 or size>40000:raise ValueError('Request is too large or empty.')
            body=json.loads(self.rfile.read(size))
            if not isinstance(body,dict):raise ValueError('Expected a JSON object.')
            path=urlparse(self.path).path
            if path=='/api/ask':
                question=body.get('question','')
                if not isinstance(question,str) or not question.strip() or len(question)>5000:raise ValueError('Enter a question under 5,000 characters.')
                if body.get('model') not in models():raise ValueError('Choose an installed local model.')
                history=body.get('history',[])
                if not isinstance(history,list) or any(not isinstance(h,dict) for h in history):raise ValueError('Invalid conversation history.')
                jobs=self.server.jobs
                for key,job in list(jobs.items()):
                    if job.finished and time.time()-job.finished>3600:del jobs[key]
                if sum(j.status in ('running','queued') for j in jobs.values())>=3:raise ValueError('Please wait for the current question or stop it first.')
                key=secrets.token_urlsafe(18);job=Job(question.strip(),body['model'],history)
                jobs[key]=job;threading.Thread(target=run,args=(job,self.server.kb),daemon=True).start()
                self.send(202,{'id':key})
            elif path=='/api/cancel':
                job=self.server.jobs.get(body.get('id'))
                if job:job.cancel.set()
                self.send(200,{'ok':True})
            elif path=='/api/refresh':self.send(202,{'started':self.server.refresh.trigger()})
            elif path=='/api/shutdown':
                self.send(200,{'ok':True})
                self.server.refresh.stop()
                threading.Thread(target=self.server.shutdown,daemon=True).start()
            elif path=='/api/query':self.send(200,self.server.kb.sparql(body.get('query','')))
            else:self.send(404,{'error':'Not found.'})
        except (ValueError,KeyError) as exc:self.send(400,{'error':str(exc)[:700]})
        except Exception:self.send(500,{'error':'Unable to complete the request. Check the local model and try again.'})


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8912);args=parser.parse_args()
    print('Loading the corrected case graph and evidence index...',flush=True)
    kb=load_active();server=AppServer(args.port,kb)
    server.refresh.start()
    print(f'Ueno research workspace: http://127.0.0.1:{args.port}/',flush=True)
    print(json.dumps(kb.stats(),ensure_ascii=True),flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.refresh.stop();server.server_close()
