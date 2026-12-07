"""Inspect public image sources and add reviewed exact entity matches to the catalog."""
import argparse
import hashlib
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from download_media import download, MEDIA

CACHE=MEDIA.parents[1]/'.local-assistant/media-review'

class Node:
    def __init__(self,tag='',attrs=(),parent=None):self.tag=tag;self.attrs=dict(attrs);self.parent=parent;self.children=[]
    def text(self):return ' '.join((x.text() if isinstance(x,Node) else x) for x in self.children)
class Parse(HTMLParser):
    def __init__(self):super().__init__();self.root=Node();self.current=self.root;self.nodes=[]
    def handle_starttag(self,tag,attrs):
        n=Node(tag,attrs,self.current);self.current.children.append(n);self.nodes.append(n)
        if tag not in ('meta','link','img','input','br','hr','source','area','base','embed','wbr'):self.current=n
    def handle_endtag(self,tag):
        n=self.current
        while n.parent:
            if n.tag==tag:self.current=n.parent;break
            n=n.parent
    def handle_data(self,data):
        if self.current.tag not in ('script','style'):self.current.children.append(data)

def inspect(url,refresh=False):
    CACHE.mkdir(parents=True,exist_ok=True);path=CACHE/(hashlib.sha256(url.encode()).hexdigest()+'.json')
    if path.exists() and not refresh:return json.loads(path.read_text(encoding='utf8'))
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=25) as response:
            final=response.url;body=response.read(4_000_000).decode('utf8','replace')
        p=Parse();p.feed(body)
        meta={n.attrs.get('property',n.attrs.get('name')):n.attrs.get('content') for n in p.nodes if n.tag=='meta'}
        candidates=[];seen=set()
        for n in p.nodes:
            if n.tag not in ('img','amp-img'):continue
            src=n.attrs.get('data-delayed-url') or n.attrs.get('data-src') or n.attrs.get('src')
            if not src or src.startswith('data:'):continue
            src=urljoin(final,src)
            if src in seen:continue
            seen.add(src);ancestor=n.parent
            for _ in range(3):
                if len(' '.join(ancestor.text().split()))>=35 or not ancestor.parent:break
                ancestor=ancestor.parent
            context=' '.join(ancestor.text().split())[:600]
            candidates.append({'url':src,'alt':n.attrs.get('alt',''),'width':n.attrs.get('width'),'context':context})
        result={'url':url,'final_url':final,'title':meta.get('og:title'),'og_image':meta.get('og:image'),'images':candidates}
    except Exception as e:result={'url':url,'error':str(e)[:200]}
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['inspect','add','preview']);parser.add_argument('file');parser.add_argument('--output');parser.add_argument('--refresh',action='store_true');args=parser.parse_args()
    data=json.loads(Path(args.file).read_text(encoding='utf8'))
    if args.mode=='inspect':
        if isinstance(data,dict):data=list(dict.fromkeys(data.values()))
        with ThreadPoolExecutor(6) as pool:
            results=list(pool.map(lambda url:inspect(url,args.refresh),data))
        if args.output:
            Path(args.output).write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
            print(json.dumps({'inspected':len(results),'errors':sum('error' in r for r in results),'output':args.output}))
        else:
            for r in results:print(json.dumps(r,ensure_ascii=False))
    else:
        catalog=json.loads((MEDIA/'catalog.json').read_text(encoding='utf8'));results=[]
        with ThreadPoolExecutor(6) as pool:
            pending={pool.submit(download,item):item for item in data.items()}
            for future in as_completed(pending):
                key,record=pending[future]
                try:
                    _,size,sha=future.result();record['sha256']=sha;record['bytes']=size;catalog[key]=record;results.append({'id':key,'ok':True})
                except Exception as exc:results.append({'id':key,'ok':False,'error':str(exc)[:200]})
        if args.mode=='add':
            target=MEDIA/'catalog.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf8');tmp.replace(target)
        elif args.output:
            Path(args.output).write_text(json.dumps({r['id']:catalog[r['id']] for r in results if r['ok']},ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps({'total':len(catalog),'results':results},ensure_ascii=False))

if __name__=='__main__':main()
