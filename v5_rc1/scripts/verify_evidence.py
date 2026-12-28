#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch and cache evidence URLs from ucg_v4_audit_errors CSV; report HTTP status and title token match."""
import csv, json, re, sys, time, unicodedata, os
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

HERE = os.path.dirname(os.path.abspath(__file__))
V5 = os.path.dirname(HERE)
REPO = os.path.dirname(V5)
AUDIT = os.path.join(REPO, 'v5_rc1', 'inputs', 'ucg_v4_audit_errors (1).csv')
OUT_JSON = os.path.join(REPO, 'v5_rc1', 'audit', 'evidence_verification.json')
OUT_CSV = os.path.join(REPO, 'v5_rc1', 'audit', 'evidence_verification.csv')
CACHE_DIR = os.path.join(REPO, 'v5_rc1', 'audit', 'evidence_cache')
os.makedirs(CACHE_DIR, exist_ok=True)

def norm(s):
    s = unicodedata.normalize('NFKC', s or '').casefold()
    return re.sub(r'[^0-9a-z\u3400-\u9fff\u3040-\u30ff]', '', s)

def split_sug(rid, s):
    s = (s or '').strip()
    if rid == 'CAL-3651447ebfec':
        return 'NieR Replicant / NieR Gestalt', '日版 PS3: NieR Replicant; 日版 X360: NieR Gestalt; 欧美版两平台均名为 NIER'
    m = re.search(r'[（(]', s)
    if m and m.start() > 0:
        return s[:m.start()].strip(), s[m.start():].strip()
    return s, ''

def session():
    s = requests.Session()
    retry = Retry(total=2, backoff_factor=0.8, status_forcelist=[429,500,502,503,504], allowed_methods=['GET'])
    s.mount('https://', HTTPAdapter(max_retries=retry))
    s.mount('http://', HTTPAdapter(max_retries=retry))
    s.headers.update({'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36 UCG-v5-audit/1.0'})
    return s

def fetch_one(url):
    key = re.sub(r'[^0-9A-Za-z]+', '_', url)[:120]
    import hashlib
    key = hashlib.sha1(url.encode()).hexdigest() + '_' + key
    cp = os.path.join(CACHE_DIR, key + '.json')
    if os.path.isfile(cp):
        try:
            return json.loads(open(cp, encoding='utf-8').read())
        except Exception:
            pass
    s = session(); t0=time.time(); out={'url':url,'ok':False,'status':None,'final_url':'','error':'','elapsed':None,'text_len':0,'title':'','text_sample':'','text_norm':''}
    try:
        r = s.get(url, timeout=25, allow_redirects=True)
        out['status']=r.status_code; out['final_url']=r.url; out['ok']=200 <= r.status_code < 400
        ct = r.headers.get('content-type','')
        out['content_type']=ct
        if 'pdf' in ct.lower() or url.lower().endswith('.pdf'):
            out['text_len']=len(r.content)
            out['text_sample']='[PDF binary]'
        else:
            # decode
            if not r.encoding or r.encoding.lower() in ('iso-8859-1','ascii'):
                r.encoding = r.apparent_encoding or 'utf-8'
            txt = r.text or ''
            out['text_len']=len(txt)
            m = re.search(r'<title[^>]*>(.*?)</title>', txt, re.I|re.S)
            out['title']=re.sub(r'\s+',' ',m.group(1)).strip()[:300] if m else ''
            out['text_sample']=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',txt))[:1000]
            out['text_norm']=norm(txt)[:400000]
    except Exception as e:
        out['error']=type(e).__name__+': '+str(e)[:250]
    out['elapsed']=round(time.time()-t0,2)
    try:
        open(cp,'w',encoding='utf-8').write(json.dumps(out,ensure_ascii=False))
    except Exception:
        pass
    return out

def main():
    rows = list(csv.DictReader(open(AUDIT, encoding='utf-8-sig', newline='')))
    urls = []
    for r in rows:
        for u in re.split(r'[\s;；]+', (r['证据链接'] or '')):
            u=u.strip()
            if u.startswith('http') and u not in urls: urls.append(u)
    print('unique urls', len(urls), flush=True)
    results = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fetch_one,u):u for u in urls}
        for i,f in enumerate(as_completed(futs),1):
            u=futs[f]
            try: res=f.result()
            except Exception as e: res={'url':u,'ok':False,'status':None,'error':str(e)}
            results[u]=res
            if i%20==0: print('fetched',i,'/',len(urls),flush=True)
    flat=[]
    for u,res in results.items():
        flat.append({k:res.get(k,'') for k in ['url','ok','status','final_url','error','elapsed','text_len','title','content_type']})
    with open(OUT_JSON,'w',encoding='utf-8') as f: json.dump(results,f,ensure_ascii=False,indent=1)
    with open(OUT_CSV,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['url','ok','status','final_url','error','elapsed','text_len','title','content_type'])
        w.writeheader(); w.writerows(flat)
    print('ok',sum(1 for r in results.values() if r.get('ok')),'fail',sum(1 for r in results.values() if not r.get('ok')))
    for u,r in results.items():
        if not r.get('ok'): print('FAIL',r.get('status'),r.get('error'),u)

if __name__=='__main__':
    main()
