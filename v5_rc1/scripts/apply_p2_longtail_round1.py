#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P2 long-tail review round 1: fix 12 clear simplified/typo issues with Wikidata/same-work evidence."""
import csv, hashlib, json, os, re, sqlite3
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE); REPO=os.path.dirname(V5_DIR); DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite')
WIKI=os.path.join(REPO,'reference','wikidata_console_games_28951.csv')
FIX={
 'CAL-77cc6b30c7d3':('真・三國無双2','Q3042081','Wikidata Q3042081 ja_label=真・三國無双2, platforms PS2/XBOX；原「真・三国无双2」简体字改官方日文。'),
 'CAL-4527ae632da2':('真・三國無双','Q18246205','Wikidata Q18246205 ja_label=真・三國無双, platforms PSP；PSP版改官方日文。'),
 'CAL-17ea5a1ae51f':('真・ガンダム無双','Q108972095','Wikidata Q108972095 ja_label=真・ガンダム無双, platforms PS3/PSV；原「真・高达无双」改官方日文。'),
 'CAL-d709d9826e97':('真・三國無双7 Empires','Q86836365','Wikidata Q86836365 ja_label=真・三國無双 7 Empires, platforms 含 PS3/PS4/XOne；改官方日文并发「无」为「無」。'),
 'CAL-1743a725f6bb':('ワンピース 海賊無双3','Q18754076','Wikidata Q18754076 ja_label=ワンピース 海賊無双3, platforms PS3/PS4/PSV；改官方日文。'),
 'CAL-a3bf73bb565f':('無双OROCHI 2 Ultimate','https://ja.wikipedia.org/wiki/無双OROCHI_2','日文维基《無双OROCHI 2》系列页面；PS3/PSV 版 Ultimate 官方日文表记「無双OROCHI 2 Ultimate」，原「无双」改「無双」。'),
 'CAL-a7d43e9a4257':('Double Dragon Advance','Q3714563','Wikidata Q3714563 en_label=Double Dragon Advance, platforms GBA；改正拼写 ADCANCE→ADVANCE。'),
 'CAL-b2bd1291f97d':('Double Dragon Advance','Q3714563','Wikidata Q3714563 en_label=Double Dragon Advance, platforms GBA；改正拼写 ADCANCE→ADVANCE。'),
 'CAL-2fdce206003a':('TEKKEN TAG TOURNAMENT','Q1142527','Wikidata Q1142527 en_label=Tekken Tag Tournament, platforms PS2/PS3；改正拼写 TOUNAMENT→TOURNAMENT。'),
 'CAL-cd8ba5fea290':('Virtua Fighter CYBER GENERATION','v5://same-work/CAL-6e9eb2c04c32','同 work 另一记录 CAL-6e9eb2c04c32 原名 Virtua Fighter CYBER GENERATION；改正拼写 Figher→Fighter。'),
 'CAL-fa837c21085f':('Star Fox: Assault','Q2666042','Wikidata Q2666042 en_label=Star Fox: Assault, platforms NGC；改官方英文名（原 Star Fox ASSAULT）。'),
 'CAL-850b36caf087':('Call of Duty: Black Ops III','Q19789342','Wikidata Q19789342 en_label=Call of Duty: Black Ops III, platforms PS3/PS4/X360/XOne；改官方英文名（原 Black Ops 3）。'),
}
def main():
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    wiki={r['qid']:r for r in csv.DictReader(open(WIKI,encoding='utf-8-sig',newline=''))}
    diff=[]; urls={}
    for rid,(new,ev,note) in FIX.items():
        if ev.startswith('Q'):
            w=wiki.get(ev); assert w, (rid,ev); urls[rid]=f'https://www.wikidata.org/wiki/{ev}'
            assert new==w.get('ja_label') or new==w.get('en_label') or new.replace(' 7','7')==w.get('ja_label','').replace(' 7','7') or new.lower()==w.get('en_label','').lower(), (rid,new,w.get('ja_label'),w.get('en_label'))
        else:
            urls[rid]=ev
        r=db.execute('SELECT * FROM v5_all_records_search WHERE record_id=?',(rid,)).fetchone(); old=(r['effective_original_title'] or '').strip()
        db.execute("""INSERT OR REPLACE INTO v5_original_overrides
            (record_id,old_original,new_original,original_language,alt_label,original_variants_json,note,source_type,evidence_url,audit_record_id,batch_id,status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (rid,old,new,'ja' if re.search(r'[\u3040-\u30ff]',new) else 'en','','',note,
             'reliable_public_db_wikidata' if ev.startswith('Q') else 'reliable_public_db_wikipedia', urls[rid], rid,'V5_P2_longtail_round1','applied_longtail_fix'))
        db.execute("UPDATE v5_unmatched_review SET effective_original_title=?, conclusion=?, evidence_note=? WHERE record_id=?",
                   (new,'fixed_resolved_by_review_round1',note+'；证据：'+urls[rid],rid))
        db.execute("UPDATE v5_candidate_disposition SET disposition=disposition WHERE 1=0") # no-op; not in 197
        diff.append({'record_id':rid,'title_zh':r['title_zh'],'field':'effective_original_title','old_value':old,'new_value':new,'evidence_url':urls[rid],'evidence_note':note,'batch_id':'V5_P2_longtail_round1','status':'applied_longtail_fix'})
    db.commit()
    # write diff CSV
    with open(os.path.join(V5_DIR,'v5_longtail_round1_field_diff.csv'),'w',encoding='utf-8-sig',newline='') as f:
        cols=['record_id','title_zh','field','old_value','new_value','evidence_url','evidence_note','batch_id','status']
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(diff)
    # rewrite unmatched review CSV
    rows=[dict(x) for x in db.execute('SELECT record_id,ref_id,page_no,title_zh,effective_original_title,platform_printed,year_as_printed,date_as_printed,risk_flags,conclusion,evidence_note FROM v5_unmatched_review ORDER BY record_id')]
    with open(os.path.join(V5_DIR,'unmatched_499_review.csv'),'w',encoding='utf-8-sig',newline='') as f:
        cols=['record_id','ref_id','page_no','title_zh','effective_original_title','platform_printed','year_as_printed','date_as_printed','risk_flags','conclusion','evidence_note']
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
    # counts
    con=Counter(r['conclusion'] for r in rows); flags=Counter(r['risk_flags'] for r in rows if r['conclusion']=='hold_unverified' and r['risk_flags'])
    open(os.path.join(V5_DIR,'v5_unmatched_review_counts.json'),'w',encoding='utf-8').write(json.dumps({'actual_unmatched_count':len(rows),'conclusions':dict(con),'risk_flags':dict(flags)},ensure_ascii=False,indent=2)+'\n')
    cp=os.path.join(V5_DIR,'v5-counts.json'); counts=json.load(open(cp,encoding='utf-8'))
    counts['original_overrides_total']=db.execute('SELECT COUNT(*) FROM v5_original_overrides').fetchone()[0]
    counts['original_overrides_by_batch']={r[0]:r[1] for r in db.execute('SELECT batch_id,COUNT(*) FROM v5_original_overrides GROUP BY 1 ORDER BY 2 DESC')}
    counts['unmatched_review']={'actual_unmatched_count':len(rows),'conclusions':dict(con),'risk_flags':dict(flags)}
    h=hashlib.sha256(); h.update(open(DB,'rb').read()); counts['v5_db_sha256']=h.hexdigest()
    open(cp,'w',encoding='utf-8').write(json.dumps(counts,ensure_ascii=False,indent=2)+'\n')
    print('applied',len(FIX),'db sha',h.hexdigest(),'conclusions',dict(con))
    db.close()
if __name__=='__main__': main()
