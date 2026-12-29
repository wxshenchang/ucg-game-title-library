#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1 final 3 holds resolved by user confirmation."""
import csv, hashlib, json, os, re, sqlite3
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE); DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite')
FIX={
 'CAL-4e552d4287cc':('斬 夜叉円舞曲','human-confirmed://user/2026-12-29','user_scan_confirmation','用户人工确认原名应为「斬 夜叉円舞曲」（斬后有空格）；MD 日版 1991。'),
 'CAL-2291f4b7741c':('零 zero','https://ja.wikipedia.org/wiki/%E9%9B%B6_(%E3%82%B2%E3%83%BC%E3%83%A0)','reliable_public_db_wikipedia','用户指定日文维基条目《零 (ゲーム)》；条目标题与正文作『零 zero』（PS2 2001 初代）。'),
}
def main():
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    diff=[]
    for rid,(new,url,st,note) in FIX.items():
        r=db.execute('SELECT * FROM v5_all_records_search WHERE record_id=?',(rid,)).fetchone()
        old=(r['effective_original_title'] or '').strip()
        db.execute("""INSERT OR REPLACE INTO v5_original_overrides
          (record_id,old_original,new_original,original_language,alt_label,original_variants_json,note,source_type,evidence_url,audit_record_id,batch_id,status)
          VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",(rid,old,new,'ja','','',note,st,url,rid,'V5_P1_user_confirm_round3','applied_candidate_fix_user'))
        db.execute("UPDATE v5_candidate_disposition SET disposition=?, new_original=?, evidence_url=?, evidence_note=?, action=? WHERE record_id=?",
                   ('fixed_user_confirmed_japanese',new,url,note,'update_original',rid))
        diff.append({'record_id':rid,'title_zh':r['title_zh'],'field':'effective_original_title','old_value':old,'new_value':new,
                     'evidence_url':url,'evidence_note':note,'batch_id':'V5_P1_user_confirm_round3','status':'applied_candidate_fix_user'})
    # 三国志 confirmed keep
    db.execute("UPDATE v5_candidate_disposition SET disposition=?, new_original=?, evidence_url=?, evidence_note=?, action=? WHERE record_id=?",
               ('human_confirmed_keep','三国志','human-confirmed://user/2026-12-29','用户人工确认 GBA《三国志》原名“三国志”没问题，保持原样。','keep','CAL-c53cba869f0d'))
    db.commit()
    # append diff
    p=os.path.join(V5_DIR,'v5_p1_field_diff.csv'); oldrows=list(csv.DictReader(open(p,encoding='utf-8-sig',newline='')))
    cols=['record_id','title_zh','field','old_value','new_value','evidence_url','evidence_note','batch_id','status']
    with open(p,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(oldrows); w.writerows(diff)
    # rewrite disposition CSV
    disp=[dict(x) for x in db.execute('SELECT record_id,risk_tags,title_zh,old_original,platform_printed,region,source_ref_page,disposition,new_original,evidence_url,evidence_note,action FROM v5_candidate_disposition ORDER BY record_id')]
    with open(os.path.join(V5_DIR,'candidates_197_disposition.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['record_id','risk_tags','title_zh','old_original','platform_printed','region','source_ref_page','disposition','new_original','evidence_url','evidence_note','action']); w.writeheader(); w.writerows(disp)
    # counts
    cp=os.path.join(V5_DIR,'v5-counts.json'); counts=json.load(open(cp,encoding='utf-8'))
    counts['original_overrides_total']=db.execute('SELECT COUNT(*) FROM v5_original_overrides').fetchone()[0]
    counts['original_overrides_by_batch']={r[0]:r[1] for r in db.execute('SELECT batch_id,COUNT(*) FROM v5_original_overrides GROUP BY 1 ORDER BY 2 DESC')}
    counts['candidate_dispositions']=dict(Counter(r['disposition'] for r in disp))
    h=hashlib.sha256(); h.update(open(DB,'rb').read()); counts['v5_db_sha256']=h.hexdigest()
    open(cp,'w',encoding='utf-8').write(json.dumps(counts,ensure_ascii=False,indent=2)+'\n')
    print('db sha',h.hexdigest()); print(counts['candidate_dispositions'])
    db.close()
if __name__=='__main__': main()
