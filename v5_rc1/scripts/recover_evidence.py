#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recover failed evidence URLs via Wikipedia API (for wikipedia hosts) or Wayback Machine."""
import json, os, re, time, unicodedata, hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, unquote, quote
import requests

HERE=os.path.dirname(os.path.abspath(__file__)); V5=os.path.dirname(HERE); REPO=os.path.dirname(V5)
VJSON=os.path.join(V5,'audit','evidence_verification.json')
CACHE_DIR=os.path.join(V5,'audit','evidence_cache_alt'); os.makedirs(CACHE_DIR,exist_ok=True)
def norm(s):
    s=unicodedata.normalize('NFKC',s or '').casefold()
    return re.sub(r'[^0-9a-z\u3400-\u9fff\u3040-\u30ff]','',s)

def get(url,timeout=35):
    s=requests.Session(); s.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36 UCG-v5-audit/1.0'})
    return s.get(url,timeout=timeout,allow_redirects=True)

def wiki_api(u):
    p=urlparse(u); lang=p.netloc.split('.')[0]
    title=unquote(p.path.split('/wiki/')[-1]).replace('_',' ')
    api=f'https://{lang}.wikipedia.org/w/api.php'
    r=get(api,25) if False else requests.get(api,params={'action':'query','prop':'extracts','explaintext':1,'redirects':1,'titles':title,'format':'json'},headers={'User-Agent':'UCG-v5-audit/1.0 (local research)'},timeout=25)
    if r.status_code!=200: raise RuntimeError(f'wiki api {r.status_code}')
    d=r.json(); pages=d.get('query',{}).get('pages',{})
    txt=''
    for pid,pg in pages.items():
        txt+=(pg.get('title','')+'\n'+(pg.get('extract') or '')+'\n')
    if not txt.strip(): raise RuntimeError('wiki no extract')
    return api+'?titles='+quote(title), txt

def archive_fetch(u):
    au='https://web.archive.org/web/2024id_/'+u
    r=get(au,40)
    if r.status_code>=400: raise RuntimeError(f'archive {r.status_code}')
    txt=r.text or ''
    return au, txt

def fetch_alt(u):
    key=hashlib.sha1(u.encode()).hexdigest()+'.json'; cp=os.path.join(CACHE_DIR,key)
    if os.path.isfile(cp):
        try: return json.loads(open(cp,encoding='utf-8').read())
        except: pass
    out={'url':u,'alt_ok':False,'alt_method':'','alt_url':'','alt_status':None,'alt_error':'','alt_text_norm':''}
    p=urlparse(u)
    methods=[]
    if 'wikipedia.org' in p.netloc: methods.append(('wikipedia_api',lambda: wiki_api(u)))
    methods.append(('wayback',lambda: archive_fetch(u)))
    for name,fn in methods:
        try:
            au,txt=fn()
            out.update(alt_ok=True,alt_method=name,alt_url=au,alt_status=200,alt_text_norm=norm(txt)[:600000])
            break
        except Exception as e:
            out['alt_error']=(out['alt_error']+f' {name}:{type(e).__name__}:{str(e)[:120]}').strip()
    open(cp,'w',encoding='utf-8').write(json.dumps(out,ensure_ascii=False))
    return out

def main():
    data=json.loads(open(VJSON,encoding='utf-8').read())
    failed=[u for u,r in data.items() if not r.get('ok')]
    print('failed',len(failed),flush=True)
    alt={}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs={ex.submit(fetch_alt,u):u for u in failed}
        for i,f in enumerate(as_completed(futs),1):
            u=futs[f]
            try: alt[u]=f.result()
            except Exception as e: alt[u]={'url':u,'alt_ok':False,'alt_error':str(e)}
            if i%10==0: print('alt',i,'/',len(failed),flush=True)
    for u,a in alt.items():
        if a.get('alt_ok'):
            data[u]['archive_alt']=a
            # promote to searchable text, keep original status
            data[u]['recovered_text_norm']=a.get('alt_text_norm','')
            data[u]['recovered_url']=a.get('alt_url','')
            data[u]['recovered_method']=a.get('alt_method','')
    json.dump(data,open(VJSON,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('recovered',sum(1 for a in alt.values() if a.get('alt_ok')),'/',len(failed))
    for u,a in alt.items():
        if not a.get('alt_ok'): print('STILLFAIL',u,a.get('alt_error','')[:200])

if __name__=='__main__': main()
