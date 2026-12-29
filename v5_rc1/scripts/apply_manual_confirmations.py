#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply human scan confirmations (2026-12-29) to v5_rc1 DB and reports."""
import csv, json, os, re, sqlite3, unicodedata

HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE)
DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite')

def skey(s):
    s=unicodedata.normalize('NFKC',s or '').casefold(); o=[]
    for ch in s:
        if ch.isascii():
            if ch.isalnum(): o.append(ch)
            continue
        if not ch.isalnum(): continue
        b=''.join(c for c in unicodedata.normalize('NFKD',ch) if not unicodedata.combining(c))
        o.append(b.casefold() if b and b.isascii() and b.isalnum() else ch)
    return ''.join(o)

# record_id, old title_zh, confirmed title_zh (or None = no change), resolution, plain-language note
CONF = [
    ('CAL-6a8c06cbfce6', None, None, 'human_confirmed_no_change', '用户人工对照原刊 REF36 p244：原名 Dragon Ball Z Legend 无误，中文名“龙珠Z 传奇”保持原样。'),
    ('CAL-64697058ec74', '魔洞战记川勇士之旅', '魔洞战记III勇士之旅', 'human_confirmed_title_zh_corrected', '用户人工对照原刊 REF01 p132：中文名里的“川”是罗马数字 III，中文名修正为“魔洞战记III勇士之旅”。'),
    ('CAL-fcc28c69595c', '梦幻之星川时之继承者', '梦幻之星III时之继承者', 'human_confirmed_title_zh_corrected', '用户人工对照原刊 REF01 p165：中文名里的“川”是罗马数字 III，中文名修正为“梦幻之星III时之继承者”。'),
    ('CAL-c58e7bf60150', '口袋妖怪蓝红宝石·红宝石', '口袋妖怪红宝石·红宝石', 'human_confirmed_title_zh_corrected', '用户人工对照原刊 REF04 p34：原刊中文名确认为“口袋妖怪红宝石·红宝石”，不是“蓝红宝石·红宝石”。'),
    ('CAL-622582f1a1cd', '三年级2班金八老师 屹立在传说的讲台前！', '三年级B班金八老师 屹立在传说的讲台前！', 'human_confirmed_title_zh_corrected', '用户人工对照原刊 REF36 p213：“2班”实际是“B班”，中文名修正为“三年级B班金八老师 屹立在传说的讲台前！”。'),
    ('CAL-0812e84d8102', '米老鼠ııı', '米老鼠III', 'human_confirmed_title_zh_corrected', '用户人工对照原刊 REF01 p217：中文名异常字符“ııı”实际是罗马数字 III，中文名修正为“米老鼠III”；原名此前已按确认错误修正为 ミッキーマウスIII 夢ふうせん。'),
]

def main():
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    # read existing view SQLs before drop
    view_sql={r['name']:r['sql'] for r in db.execute("SELECT name,sql FROM sqlite_master WHERE type='view' AND name IN ('v5_records_resolved','v5_primary_search','v5_all_records_search','v5_excluded_records')")}
    # create tables
    db.executescript("""
    DROP TABLE IF EXISTS v5_title_zh_overrides;
    CREATE TABLE v5_title_zh_overrides (
      record_id TEXT PRIMARY KEY, old_title_zh TEXT, new_title_zh TEXT, new_title_search_key TEXT,
      resolution_status TEXT, resolution_note TEXT, source TEXT
    );
    DROP TABLE IF EXISTS v5_human_confirmations;
    CREATE TABLE v5_human_confirmations (
      record_id TEXT PRIMARY KEY, field TEXT, old_value TEXT, confirmed_value TEXT,
      decision TEXT, note TEXT, source TEXT
    );
    """)
    for rid, old_t, new_t, status, note in CONF:
        r=db.execute("SELECT title_zh,effective_original_title FROM v5_all_records_search WHERE record_id=?",(rid,)).fetchone()
        if not r: raise RuntimeError('missing '+rid)
        old_real=r['title_zh']
        if new_t is None:
            db.execute("INSERT INTO v5_human_confirmations VALUES (?,?,?,?,?,?,?)",
                       (rid,'effective_original_title / title_zh', f"{old_real} / {r['effective_original_title']}", f"{old_real} / {r['effective_original_title']}", 'confirmed_no_change', note, 'user-human-scan-confirmation-2026-12-29'))
            db.execute("UPDATE v5_audit_rows SET decision=?, evidence_status=? WHERE record_id=?",
                       ('manual_confirmed_no_change','human_confirmed_no_change',rid))
        else:
            assert old_real==old_t, (rid, old_real, old_t)
            db.execute("INSERT INTO v5_title_zh_overrides VALUES (?,?,?,?,?,?,?)",
                       (rid, old_real, new_t, skey(new_t), status, note, 'user-human-scan-confirmation-2026-12-29'))
            db.execute("INSERT INTO v5_human_confirmations VALUES (?,?,?,?,?,?,?)",
                       (rid,'title_zh',old_real,new_t,status,note,'user-human-scan-confirmation-2026-12-29'))
            db.execute("UPDATE v5_audit_rows SET decision=?, evidence_status=? WHERE record_id=?",
                       ('manual_confirmed_title_zh_corrected','human_confirmed_title_zh_corrected',rid))
    # update record_notes for changed rows maybe
    for rid, old_t, new_t, status, note in CONF:
        if new_t is not None:
            # append note
            row=db.execute("SELECT note,tags,status FROM v5_record_notes WHERE record_id=?",(rid,)).fetchone()
            if row:
                db.execute("UPDATE v5_record_notes SET note=?, status=? WHERE record_id=?", ((row['note'] or '')+'；'+note, 'human_scan_confirmed', rid))
            else:
                db.execute("INSERT INTO v5_record_notes (record_id,note,tags,status,evidence_url) VALUES (?,?,?,?,?)",(rid,note,'human_scan_confirmed','human_scan_confirmed',''))
        else:
            row=db.execute("SELECT note FROM v5_record_notes WHERE record_id=?",(rid,)).fetchone()
            if row:
                db.execute("UPDATE v5_record_notes SET note=?, status=? WHERE record_id=?", ((row['note'] or '')+'；'+note, 'human_scan_confirmed_no_change', rid))
            else:
                db.execute("INSERT INTO v5_record_notes (record_id,note,tags,status,evidence_url) VALUES (?,?,?,?,?)",(rid,note,'human_scan_confirmed_no_change','human_scan_confirmed_no_change',''))
    # rebuild views with title_zh override
    base=view_sql['v5_records_resolved']
    base=base.replace('r.bbox_norm, r.title_zh,', 'r.bbox_norm, COALESCE(t.new_title_zh, r.title_zh) AS title_zh,')
    base=base.replace('r.evidence_type, r.evidence_tier, r.tier_reason, r.title_search_key, r.original_title_search_key,',
                      'r.evidence_type, r.evidence_tier, r.tier_reason, COALESCE(t.new_title_search_key, r.title_search_key) AS title_search_key, r.original_title_search_key,')
    base=base.rstrip().rstrip(';')
    if 'LEFT JOIN v5_title_zh_overrides t' not in base:
        base += '\n    LEFT JOIN v5_title_zh_overrides t ON t.record_id=r.record_id;'
    # drop dependent views, recreate
    db.execute('DROP VIEW IF EXISTS v5_primary_search')
    db.execute('DROP VIEW IF EXISTS v5_all_records_search')
    db.execute('DROP VIEW IF EXISTS v5_excluded_records')
    db.execute('DROP VIEW IF EXISTS v5_records_resolved')
    db.execute(base)
    for name in ['v5_primary_search','v5_all_records_search','v5_excluded_records']:
        s=view_sql[name]
        # recreate (SQL may contain CREATE VIEW ...; keep)
        db.execute(s)
    db.commit()
    # update manual_scan_review.csv with human resolutions
    man_path=os.path.join(V5_DIR,'manual_scan_review.csv')
    old_rows=list(csv.DictReader(open(man_path,encoding='utf-8-sig',newline='')))
    new_rows=[]
    for r in old_rows:
        rid=r['record_id']
        cur=db.execute("SELECT title_zh,effective_original_title,ref_id,page_no,bbox_norm FROM v5_all_records_search WHERE record_id=?",(rid,)).fetchone()
        conf=next((c for c in CONF if c[0]==rid), None)
        before=r.get('title_zh','')
        after=cur['title_zh']
        res=conf[3] if conf else 'pending_manual_scan_review'
        note=conf[4] if conf else r.get('review_reason','')
        new_rows.append({
            'record_id':rid,'title_zh_before':before,'title_zh':after,'effective_original_title':cur['effective_original_title'],
            'ref_id':cur['ref_id'],'page_no':cur['page_no'],'bbox_norm':cur['bbox_norm'],
            'conclusion':r.get('conclusion',''),'review_reason':r.get('review_reason',''),
            'resolution_status':res,'resolution_note':note,'human_confirmed':'yes'
        })
    cols=['record_id','title_zh_before','title_zh','effective_original_title','ref_id','page_no','bbox_norm','conclusion','review_reason','resolution_status','resolution_note','human_confirmed']
    with open(man_path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(new_rows)
    # also write confirmations csv
    with open(os.path.join(V5_DIR,'v5_human_confirmations.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['record_id','field','old_value','confirmed_value','decision','note','source'])
        w.writeheader()
        for r in db.execute('SELECT * FROM v5_human_confirmations ORDER BY record_id'): w.writerow(dict(r))
    # update counts json
    counts=json.load(open(os.path.join(V5_DIR,'v5-counts.json'),encoding='utf-8'))
    import hashlib
    h=hashlib.sha256(); h.update(open(DB,'rb').read())
    counts['v5_db_sha256']=h.hexdigest()
    counts['title_zh_overrides_human_confirmed']=5
    counts['human_confirmations']={'total':6,'no_change':1,'title_zh_corrected':5,'source':'user manual scan review 2026-12-29'}
    counts['manual_scan_review_rows']=6
    counts['manual_scan_resolved']=6
    counts['manual_scan_pending']=0
    counts['note_title_zh']='5 条经用户人工对照原刊确认的 title_zh OCR 修正已写入 v5；其余 9,755 条 title_zh 与 v4 一致；原 v4 库未修改。'
    open(os.path.join(V5_DIR,'v5-counts.json'),'w',encoding='utf-8').write(json.dumps(counts,ensure_ascii=False,indent=2)+'\n')
    print('human confirmations applied; title_zh overrides',db.execute('SELECT COUNT(*) FROM v5_title_zh_overrides').fetchone()[0],'db sha',h.hexdigest())
    for r in db.execute("SELECT record_id,title_zh,effective_original_title FROM v5_all_records_search WHERE record_id IN ('CAL-64697058ec74','CAL-fcc28c69595c','CAL-c58e7bf60150','CAL-622582f1a1cd','CAL-0812e84d8102','CAL-6a8c06cbfce6') ORDER BY record_id"):
        print(dict(r))
    db.close()

if __name__=='__main__': main()
