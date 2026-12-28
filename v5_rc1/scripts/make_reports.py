#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate P0 diff reports, manual scan review, work_key migration export, and summary JSONs."""
import csv, json, os, sqlite3
from collections import Counter, defaultdict

HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE)
DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite')

def main():
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    # field-level P0 changes
    fields=[]
    for r in db.execute("SELECT * FROM v5_original_overrides ORDER BY record_id"):
        fields.append({'record_id':r['record_id'],'field':'effective_original_title','old_value':r['old_original'] or '','new_value':r['new_original'] or '',
                       'evidence_url':r['evidence_url'] or '','evidence_note':r['note'] or '','audit_record_id':r['audit_record_id'] or r['record_id'],
                       'batch_id':r['batch_id'],'status':r['status']})
    for r in db.execute("SELECT * FROM v5_platform_overrides ORDER BY record_id"):
        if (r['old_platform_printed'] or '') != (r['new_platform_printed'] or ''):
            fields.append({'record_id':r['record_id'],'field':'platform_printed','old_value':r['old_platform_printed'] or '','new_value':r['new_platform_printed'] or '',
                           'evidence_url':r['evidence_url'] or '','evidence_note':r['note'] or '','audit_record_id':r['audit_record_id'] or r['record_id'],
                           'batch_id':'V5_P0_confirmed','status':r['status']})
        if (r['old_platform_norm'] or '') != (r['new_platform_norm'] or ''):
            fields.append({'record_id':r['record_id'],'field':'platform_norm','old_value':r['old_platform_norm'] or '','new_value':r['new_platform_norm'] or '',
                           'evidence_url':r['evidence_url'] or '','evidence_note':r['note'] or '','audit_record_id':r['audit_record_id'] or r['record_id'],
                           'batch_id':'V5_P0_confirmed','status':r['status']})
        if (r['platform_status'] or '') == 'cancelled':
            fields.append({'record_id':r['record_id'],'field':'platform_status','old_value':'clear','new_value':'cancelled',
                           'evidence_url':r['evidence_url'] or '','evidence_note':r['note'] or '','audit_record_id':r['audit_record_id'] or r['record_id'],
                           'batch_id':'V5_P0_confirmed','status':r['status']})
    for r in db.execute("SELECT * FROM v5_work_key_migrations ORDER BY record_id"):
        if r['old_work_key'] != r['new_work_key']:
            fields.append({'record_id':r['record_id'],'field':'work_key','old_value':r['old_work_key'],'new_value':r['new_work_key'],
                           'evidence_url':r['evidence_url'] or '','evidence_note':f"{r['reason']} | group={r['group_id']} | subgroup={r['subgroup_label']} | canonical={r['canonical_record_id']}",
                           'audit_record_id':r['audit_record_id'] or r['record_id'],'batch_id':'V5_P0_work_key_split','status':r['status']})
    for r in db.execute("SELECT * FROM v5_exclusions ORDER BY record_id"):
        fields.append({'record_id':r['record_id'],'field':'exclusion_type','old_value':'','new_value':r['exclusion_type'],
                       'evidence_url':r['evidence_url'] or '','evidence_note':r['reason'] or '','audit_record_id':r['record_id'],
                       'batch_id':'V5_P0_confirmed','status':r['status']})
    for r in db.execute("SELECT * FROM v5_year_facts ORDER BY record_id"):
        fields.append({'record_id':r['record_id'],'field':'v5_release_year','old_value':'','new_value':r['release_year'] or '',
                       'evidence_url':r['source_url'] or '','evidence_note':r['note'] or '','audit_record_id':r['audit_record_id'] or r['record_id'],
                       'batch_id':'V5_P0_confirmed' if r['status']=='applied_confirmed_year_fact' else 'V5_P0_suggested','status':r['status']})
        fields.append({'record_id':r['record_id'],'field':'v5_release_date','old_value':'','new_value':r['release_date'] or '',
                       'evidence_url':r['source_url'] or '','evidence_note':r['note'] or '','audit_record_id':r['audit_record_id'] or r['record_id'],
                       'batch_id':'V5_P0_confirmed' if r['status']=='applied_confirmed_year_fact' else 'V5_P0_suggested','status':r['status']})
    # P1 fields appended too? keep P0_field_diff all remediation fields with batch; include P1 as separate file already
    cols=['record_id','field','old_value','new_value','evidence_url','evidence_note','audit_record_id','batch_id','status']
    with open(os.path.join(V5_DIR,'P0_field_diff.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(fields)
    # map by audit_record_id (only P0 fields; P1 excluded already)
    byrec=defaultdict(list); byaudit=defaultdict(list)
    for x in fields:
        byrec[x['record_id']].append(x); byaudit[x['audit_record_id']].append(x)
    # audit rows confirmed
    audit=list(db.execute("SELECT * FROM v5_audit_rows ORDER BY audit_row_no"))
    ev={r['record_id']:r for r in db.execute("SELECT * FROM v5_evidence_verification")}
    p0rows=[]; p1_suggest=[]
    for a in audit:
        if a['conclusion']=='确认错误':
            rid=a['record_id']; ch=byrec.get(rid,[]); syn=[x for x in byaudit.get(rid,[]) if x['record_id']!=rid]
            # if row has no own changes but inherited sync only? check byaudit
            allch=ch if ch else byaudit.get(rid,[])
            fc=';'.join(dict.fromkeys(x['field'] for x in allch))
            old='; '.join(f"{x['field']}={x['old_value']}" for x in allch)
            new='; '.join(f"{x['field']}={x['new_value']}" for x in allch)
            status='closed' if allch else 'no_change'
            if not allch:
                wkm=db.execute("SELECT * FROM v5_work_key_migrations WHERE record_id=?",(rid,)).fetchone()
                if wkm and wkm['is_canonical']==1:
                    fc='work_key_group_split_verified (canonical retained)'
                    old='work_key='+wkm['old_work_key']
                    new='work_key='+wkm['new_work_key']+' (canonical retained; sibling records split)'
                    status='closed_canonical_retained'
            e=ev.get(rid)
            p0rows.append({'record_id':rid,'title_zh':a['title_zh_csv'],'platform_printed':a['platform_csv'],'version':a['version'],'error_type':a['error_type'],
                           'audit_evidence_link':a['evidence_link'],'evidence_status':e['validation_status'] if e else a['evidence_status'],
                           'fields_changed':fc,'old_values':old,'new_values':new,'inherited_sync_records':';'.join(x['record_id'] for x in syn),
                           'status':status})
        else:
            p1_suggest.append({'record_id':a['record_id'],'title_zh_csv':a['title_zh_csv'],'conclusion':a['conclusion'],'error_type':a['error_type'],'clean_original':a['clean_original'],'note_text':a['note_text'],'decision':a['decision'],'evidence_status':a['evidence_status'],'evidence_url':a['evidence_url_used']})
    p0cols=['record_id','title_zh','platform_printed','version','error_type','audit_evidence_link','evidence_status','fields_changed','old_values','new_values','inherited_sync_records','status']
    with open(os.path.join(V5_DIR,'P0_diff_report.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=p0cols); w.writeheader(); w.writerows(p0rows)
    scols=['record_id','title_zh_csv','conclusion','error_type','clean_original','note_text','decision','evidence_status','evidence_url']
    with open(os.path.join(V5_DIR,'P0_suggested_and_pending_decisions.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=scols); w.writeheader(); w.writerows(p1_suggest)
    # work_key migrations export
    wks=[dict(r) for r in db.execute("SELECT * FROM v5_work_key_migrations ORDER BY group_id,is_canonical DESC,record_id")]
    with open(os.path.join(V5_DIR,'v5_work_key_migrations.csv'),'w',encoding='utf-8-sig',newline='') as f:
        cols2=list(wks[0].keys()); w=csv.DictWriter(f,fieldnames=cols2); w.writeheader(); w.writerows(wks)
    # manual scan review: pending + new OCR suspect
    manual=[]
    for rid in ['CAL-6a8c06cbfce6','CAL-64697058ec74','CAL-fcc28c69595c','CAL-c58e7bf60150','CAL-622582f1a1cd','CAL-0812e84d8102']:
        r=db.execute("SELECT * FROM v5_all_records_search WHERE record_id=?",(rid,)).fetchone()
        a=next((x for x in audit if x['record_id']==rid),None)
        if not r: continue
        if rid=='CAL-0812e84d8102':
            reason='确认错误行备注新发现：中文名“米老鼠ııı”含异常字符 ııı，疑似 III OCR 错字；本行原名修正为 ミッキーマウスIII 夢ふうせん，title_zh 未改，需人工对照原刊 REF01 p217。'
            obs='观察原刊 REF01 p217 标题栏确认中文名是否应为“米老鼠III”等；在确认前保持 title_zh 原样。'
        else:
            reason=(a['error_type'] if a else '')+'；'+(a['note_text'] if a else '')
            obs='人工对照原刊扫描页确认中文名/原标题后再决定；本轮整条冻结，未修改任何生效字段。'
        manual.append({'record_id':rid,'title_zh':r['title_zh'],'effective_original_title':r['effective_original_title'],
                       'ref_id':r['ref_id'],'page_no':r['page_no'],'bbox_norm':r['bbox_norm'],
                       'conclusion':a['conclusion'] if a else '', 'review_reason':reason,'suggested_observation':obs,'status':'pending_manual_scan_review'})
    with open(os.path.join(V5_DIR,'manual_scan_review.csv'),'w',encoding='utf-8-sig',newline='') as f:
        cols3=['record_id','title_zh','effective_original_title','ref_id','page_no','bbox_norm','conclusion','review_reason','suggested_observation','status']
        w=csv.DictWriter(f,fieldnames=cols3); w.writeheader(); w.writerows(manual)
    # summary counts
    sm={'p0_confirmed_rows':len(p0rows),'p0_closed':sum(1 for x in p0rows if x['status'].startswith('closed')),'p0_no_change':sum(1 for x in p0rows if x['status']!='closed'),
        'p0_field_rows':len(fields),'manual_scan_rows':len(manual),'work_key_migration_rows':len(wks),
        'work_key_changed_rows':sum(1 for x in wks if x['old_work_key']!=x['new_work_key'])}
    open(os.path.join(V5_DIR,'v5_reports_summary.json'),'w',encoding='utf-8').write(json.dumps(sm,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(sm,ensure_ascii=False,indent=2))
    db.close()
if __name__=='__main__': main()
