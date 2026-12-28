import os, json, time, re, hashlib, unicodedata
from urllib.parse import urlparse, unquote, quote
import requests
repo=r'E:\ai\前田寻之\UCG-游戏译名库-v5_rc1'
p=os.path.join(repo,'v5_rc1','audit','evidence_verification.json')
data=json.load(open(p,encoding='utf-8'))
def norm(s):
 s=unicodedata.normalize('NFKC',s or '').casefold(); return re.sub(r'[^0-9a-z\u3400-\u9fff\u3040-\u30ff]','',s)
S=requests.Session(); S.headers.update({'User-Agent':'UCG-v5-audit/1.0 (local research; contact none)'})
def try_wiki(u):
 p=urlparse(u); lang=p.netloc.split('.')[0]; title=unquote(p.path.split('/wiki/')[-1]).replace('_',' ')
 r=S.get(f'https://{lang}.wikipedia.org/w/api.php',params={'action':'query','prop':'extracts','explaintext':1,'redirects':1,'titles':title,'format':'json'},timeout=25)
 if r.status_code!=200: raise RuntimeError(f'wiki {r.status_code}')
 d=r.json(); pages=d.get('query',{}).get('pages',{}); txt=''
 for pid,pg in pages.items(): txt+=(pg.get('title','')+'\n'+(pg.get('extract') or '')+'\n')
 if not txt.strip(): raise RuntimeError('wiki no extract')
 return r.url, txt
def try_wayback(u):
 for ts in ['2024','2023','2021','2019']:
  au=f'https://web.archive.org/web/{ts}id_/{u}'
  r=S.get(au,timeout=40,allow_redirects=True)
  if r.status_code<400 and len(r.text)>100:
   return r.url, r.text
  time.sleep(2)
 raise RuntimeError(f'wayback {r.status_code}')
todo=[(u,r) for u,r in data.items() if not r.get('ok') and not r.get('recovered_text_norm')]
print('todo',len(todo),flush=True)
rec=0
for i,(u,r) in enumerate(todo,1):
 out={'url':u,'alt_ok':False,'alt_method':'','alt_url':'','alt_error':'','alt_text_norm':''}
 try:
  au,txt=try_wiki(u); out.update(alt_ok=True,alt_method='wikipedia_api',alt_url=au,alt_text_norm=norm(txt)[:600000])
 except Exception as e:
  out['alt_error']+=' wiki:'+str(e)[:100]
  try:
   au,txt=try_wayback(u); out.update(alt_ok=True,alt_method='wayback',alt_url=au,alt_text_norm=norm(txt)[:600000])
  except Exception as e2: out['alt_error']+=' wayback:'+str(e2)[:100]
 if out['alt_ok']:
  r['recovered_text_norm']=out['alt_text_norm']; r['recovered_url']=out['alt_url']; r['recovered_method']=out['alt_method']; r['recovered_from_retry']=True; rec+=1
  print(i,'OK',out['alt_method'],u[:90],flush=True)
 else:
  print(i,'FAIL',u[:100],out['alt_error'][:120],flush=True)
 time.sleep(1.2)
 if i%5==0: json.dump(data,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(data,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('recovered',rec,'/',len(todo))
