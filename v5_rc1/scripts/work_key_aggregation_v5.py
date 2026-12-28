#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5 work_key aggregation / trigger audit:
Rule 1: same work_key with release/print year span >= 6 and not explicit port/remaster -> manual review.
Rule 2: normalized original-title consistency priority over Chinese-title clustering.
"""
import csv, os, re, sqlite3, unicodedata, json
from collections import defaultdict
HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE); REPO=os.path.dirname(V5_DIR)
DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite')
OUT=os.path.join(V5_DIR,'v5_work_key_aggregation_audit.csv')
def norm(s):
 s=unicodedata.normalize('NFKC',s or '').casefold(); return re.sub(r'[^0-9a-z\u3400-\u9fff\u3040-\u30ff]','',s)
PORT_RE=re.compile(r'移植|复刻|リマスター|Remaster|HD|Portable|ポータブル|DX|Best|完全版|決定版|决定版|合集|Collection|Anniversary|アーカイブス|Archives|Virtual Console|VC|复刻版|重制|リメイク|Remake|Deluxe|Definitive|Turbografx|Wii版|PSP版|PSV版|Switch版', re.I)
def main():
 db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
 rows=list(db.execute("SELECT * FROM v5_primary_search"))
 by=defaultdict(list)
 for r in rows: by[r['work_key']].append(r)
 out=[]
 for wk, rs in by.items():
  years=[]; origs=set(); titles=set(); port_ev=[]
  for r in rs:
   y=r['year_as_printed'] or r['v5_release_year'] or ''
   m=re.search(r'(19|20)\d{2}', str(y))
   if m: years.append(int(m.group(0)))
   o=(r['effective_original_title'] or '').strip(); t=(r['title_zh'] or '').strip()
   if o: origs.add(norm(o))
   if t: titles.add(norm(t))
   if PORT_RE.search(' '.join([t or '', o or '', (r['v5_note'] or '') if 'v5_note' in r.keys() else '', (r['note'] or '') if 'note' in r.keys() else ''])): port_ev.append(r['record_id'])
  trig=[]
  if years and max(years)-min(years)>=6:
   if not port_ev:
    trig.append('year_span_ge_6_non_port_manual_review')
   else:
    # still record explicit port/remaster exception for transparency but not trigger
    pass
  if len(origs)>1:
   trig.append('normalized_original_title_inconsistency')
  if len(titles)>1:
   # Chinese title clustering variants only; trigger if original consistent too, because rule 2 prioritizes original
   if len(origs)<=1:
    trig.append('chinese_title_variant_original_consistent_info')
  if trig:
   out.append({'work_key':wk,'title_zh_samples':' | '.join(sorted({r['title_zh'] for r in rs})[:6]),
               'effective_original_samples':' | '.join(sorted({(r['effective_original_title'] or '') for r in rs})[:6]),
               'platform_set':rs[0]['platform_set'],'record_count':len(rs),
               'year_min':min(years) if years else '','year_max':max(years) if years else '',
               'year_span':(max(years)-min(years)) if years else '',
               'port_remaster_keywords':'yes' if port_ev else 'no','sample_records':','.join([r['record_id'] for r in rs[:12]]),
               'trigger_types':'|'.join(trig),'action':'manual_review_no_auto_rekey'})
 # write table + CSV
 db.execute('DROP TABLE IF EXISTS v5_work_key_aggregation_audit')
 db.execute('CREATE TABLE v5_work_key_aggregation_audit (work_key TEXT, title_zh_samples TEXT, effective_original_samples TEXT, platform_set TEXT, record_count INTEGER, year_min TEXT, year_max TEXT, year_span TEXT, port_remaster_keywords TEXT, sample_records TEXT, trigger_types TEXT, action TEXT)')
 for x in out:
  db.execute('INSERT INTO v5_work_key_aggregation_audit VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',[x[k] for k in ['work_key','title_zh_samples','effective_original_samples','platform_set','record_count','year_min','year_max','year_span','port_remaster_keywords','sample_records','trigger_types','action']])
 # versioned rule script copy already exists; commit
 db.commit()
 with open(OUT,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(out[0].keys()) if out else ['work_key']); w.writeheader(); w.writerows(out)
 stats={'works_scanned':len(by),'trigger_rows':len(out),'triggers':{}}
 for x in out:
  for t in x['trigger_types'].split('|'):
   stats['triggers'][t]=stats['triggers'].get(t,0)+1
 open(os.path.join(V5_DIR,'v5_work_key_aggregation_counts.json'),'w',encoding='utf-8').write(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(stats,ensure_ascii=False,indent=2))
 db.close()
if __name__=='__main__': main()
