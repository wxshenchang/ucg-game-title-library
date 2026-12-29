#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5_rc1 final validation: baseline immutability, overlays, counts, reports, regression, CLI tests."""
import argparse, csv, hashlib, json, os, sqlite3, subprocess, sys
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE); REPO=os.path.dirname(V5_DIR)
DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite')
V4=r'E:\ai\前田寻之\UCG-游戏译名库-最终交付-v4\ucg_v4_candidates.sqlite'
V4_SHA='e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789'

def sha(p):
    h=hashlib.sha256(); h.update(open(p,'rb').read()); return h.hexdigest()
def main():
    ck=[]
    def add(name,ok,detail=''): ck.append({'name':name,'ok':bool(ok),'detail':str(detail)})
    add('v4_baseline_sha256_unchanged', sha(V4)==V4_SHA, sha(V4))
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    try:
        add('v5_db_integrity_ok', db.execute('PRAGMA integrity_check').fetchone()[0]=='ok', db.execute('PRAGMA integrity_check').fetchone()[0])
        add('v5_fk_zero', len(db.execute('PRAGMA foreign_key_check').fetchall())==0, len(db.execute('PRAGMA foreign_key_check').fetchall()))
        def cnt(q): return db.execute(q).fetchone()[0]
        add('v5_counts_9760_9744_16_missing1', (cnt('SELECT COUNT(*) FROM v5_all_records_search'),cnt('SELECT COUNT(*) FROM v5_primary_search'),cnt('SELECT COUNT(*) FROM v5_excluded_records'),cnt("SELECT COUNT(*) FROM v5_primary_search WHERE effective_original_title=''"))==(9760,9744,16,1), (cnt('SELECT COUNT(*) FROM v5_primary_search'),cnt('SELECT COUNT(*) FROM v5_excluded_records')))
        add('v5_audit_235_227_5_3', (cnt('SELECT COUNT(*) FROM v5_audit_rows'),cnt("SELECT COUNT(*) FROM v5_audit_rows WHERE conclusion='确认错误'"),cnt("SELECT COUNT(*) FROM v5_audit_rows WHERE conclusion='疑似错误（待核原刊）'"),cnt("SELECT COUNT(*) FROM v5_audit_rows WHERE conclusion='疑似错误（建议规范）'"))==(235,227,5,3), cnt('SELECT COUNT(*) FROM v5_audit_rows'))
        # P0 diff report
        p0=list(csv.DictReader(open(os.path.join(V5_DIR,'P0_diff_report.csv'),encoding='utf-8-sig',newline='')))
        add('P0_diff_report_227_all_closed', len(p0)==227 and all(r['status'].startswith('closed') for r in p0), Counter(r['status'] for r in p0))
        pf=list(csv.DictReader(open(os.path.join(V5_DIR,'P0_field_diff.csv'),encoding='utf-8-sig',newline='')))
        add('P0_field_diff_present_285', len(pf)==285, len(pf))
        # evidence verified 227
        ev=Counter(r[0] for r in db.execute('SELECT validation_status FROM v5_evidence_verification'))
        add('evidence_verification_227_all_verified', sum(ev.values())==227 and not any(k.startswith('fetch_failed') or k=='no_evidence_url' for k in ev), dict(ev))
        # manual scan human confirmations resolved
        man=list(csv.DictReader(open(os.path.join(V5_DIR,'manual_scan_review.csv'),encoding='utf-8-sig',newline='')))
        man_exp={
            'CAL-6a8c06cbfce6':('龙珠Z 传奇','Dragon Ball Z Legend','human_confirmed_no_change'),
            'CAL-64697058ec74':('魔洞战记III勇士之旅','ディープダンジョンⅢ勇士ヘの旅','human_confirmed_title_zh_corrected'),
            'CAL-fcc28c69595c':('梦幻之星III时之继承者','時の継承者ファンタシースターⅢ','human_confirmed_title_zh_corrected'),
            'CAL-c58e7bf60150':('口袋妖怪红宝石·红宝石','ポケットモンスター ルビー・サファイア','human_confirmed_title_zh_corrected'),
            'CAL-622582f1a1cd':('三年级B班金八老师 屹立在传说的讲台前！','3年B組金八先生 伝説の教壇に立て！','human_confirmed_title_zh_corrected'),
            'CAL-0812e84d8102':('米老鼠III','ミッキーマウスIII 夢ふうせん','human_confirmed_title_zh_corrected'),
        }
        man_bad=[]
        for rid,exp in man_exp.items():
            cur=db.execute("SELECT title_zh,effective_original_title FROM v5_all_records_search WHERE record_id=?",(rid,)).fetchone()
            m=next((x for x in man if x['record_id']==rid),None)
            if not cur or not m or cur['title_zh']!=exp[0] or cur['effective_original_title']!=exp[1] or m['resolution_status']!=exp[2]: man_bad.append((rid, dict(cur) if cur else None))
        add('manual_scan_review_6_rows_all_human_confirmed', len(man)==6 and not man_bad, man_bad[:2])
        # dfa hold
        dfa=db.execute("SELECT effective_original_title,v5_record_status,v5_record_status,v5_note FROM v5_all_records_search WHERE record_id='CAL-dfa4cab0c8bc'").fetchone()
        tags=db.execute("SELECT tags FROM v5_record_notes WHERE record_id='CAL-dfa4cab0c8bc'").fetchone()
        add('CAL_dfa4cab0c8bc_empty_ambiguous_hold_multi_sku', dfa and dfa['effective_original_title']=='' and 'multi_sku_combined_entry' in ((tags['tags'] if tags else '') or ''), dict(dfa) if dfa else None)
        # title_zh: exactly 5 human-confirmed OCR corrections, 9755 unchanged
        expected_tz={'CAL-64697058ec74':'魔洞战记III勇士之旅','CAL-fcc28c69595c':'梦幻之星III时之继承者','CAL-c58e7bf60150':'口袋妖怪红宝石·红宝石','CAL-622582f1a1cd':'三年级B班金八老师 屹立在传说的讲台前！','CAL-0812e84d8102':'米老鼠III'}
        diffs=[dict(r) for r in db.execute("SELECT v.record_id,v.title_zh new_tz,b.title_zh old_tz FROM v5_all_records_search v JOIN v4_primary_search b ON b.record_id=v.record_id WHERE v.title_zh!=b.title_zh")]
        tzbad=[] if len(diffs)==5 else [('count',len(diffs))]
        for d in diffs:
            if d['record_id'] not in expected_tz or d['new_tz']!=expected_tz[d['record_id']]: tzbad.append(d)
        add('title_zh_5_human_confirmed_OCR_corrections_9755_unchanged', not tzbad, {'changed':len(diffs),'bad':tzbad[:3],'human_confirmations':cnt('SELECT COUNT(*) FROM v5_human_confirmations'),'title_zh_overrides':cnt('SELECT COUNT(*) FROM v5_title_zh_overrides')})
        # P1 dispositions
        disp=list(csv.DictReader(open(os.path.join(V5_DIR,'candidates_197_disposition.csv'),encoding='utf-8-sig',newline='')))
        dc=Counter(r['disposition'] for r in disp)
        add('candidates_197_all_fixed47_holds0', len(disp)==197 and dc['fixed_official_japanese_from_wikidata']==32 and dc['fixed_official_japanese_from_research']==13 and dc['fixed_user_confirmed_japanese']==2 and dc['human_confirmed_keep']==1 and sum(v for k,v in dc.items() if 'hold' in k)==0, dict(dc))
        # unmatched, year, work key, regression
        un=list(csv.DictReader(open(os.path.join(V5_DIR,'unmatched_499_review.csv'),encoding='utf-8-sig',newline='')))
        add('unmatched_review_actual_2831_12_fixed_87_reviewed_keep_0_hold', len(un)==2831 and sum(1 for x in un if x['conclusion']=='fixed_resolved_by_review_round1')==12 and sum(1 for x in un if x['conclusion']=='hold_unverified')==0 and sum(1 for x in un if x['conclusion']=='reviewed_keep_translation_or_abbreviation')==87 and sum(1 for x in un if x['conclusion']=='no_issue_found_semantic_translation')==2506 and sum(1 for x in un if x['conclusion']=='no_issue_found_translation_or_abbreviation')==226, Counter(x['conclusion'] for x in un))
        add('longtail_round1_12_overrides_evidence', cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P2_longtail_round1'")==12 and cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P2_longtail_round1' AND (evidence_url='' OR new_original='')")==0, cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P2_longtail_round1'"))
        yg=list(csv.DictReader(open(os.path.join(V5_DIR,'v5_year_gap_review.csv'),encoding='utf-8-sig',newline='')))
        add('year_gap_1066_82_984', len(yg)==1066 and sum(1 for x in yg if x['status']=='filled_from_date_as_printed')==82, Counter(x['status'] for x in yg))
        wkm=list(csv.DictReader(open(os.path.join(V5_DIR,'v5_work_key_migrations.csv'),encoding='utf-8-sig',newline='')))
        add('work_key_splits_127_rows_41_groups_65_changed', len(wkm)==127 and len({r['group_id'] for r in wkm})==41 and sum(1 for r in wkm if r['old_work_key']!=r['new_work_key'])==65, (len(wkm),len({r['group_id'] for r in wkm}),sum(1 for r in wkm if r['old_work_key']!=r['new_work_key'])))
        wka=list(csv.DictReader(open(os.path.join(V5_DIR,'v5_work_key_aggregation_audit.csv'),encoding='utf-8-sig',newline='')))
        add('work_key_aggregation_audit_439_remaining_triggers', len(wka)==439, len(wka))
        wkr=list(csv.DictReader(open(os.path.join(V5_DIR,'v5_work_key_review.csv'),encoding='utf-8-sig',newline='')))
        moved_rids=[x for r in wkr if r['disposition']=='split_false_merge' for x in r['moved_records'].split(',') if x]
        newkeys={kv.split('=')[-1] for r in wkr if r['disposition']=='split_false_merge' for kv in r['new_work_keys'].split('; ') if kv}
        add('work_key_review_469_24_splits_34_moved_25_newkeys', len(wkr)==469 and sum(1 for r in wkr if r['disposition']=='split_false_merge')==24 and len(moved_rids)==34 and len(newkeys)==25 and len(set(moved_rids))==34, (len(wkr),sum(1 for r in wkr if r['disposition']=='split_false_merge'),len(moved_rids),len(newkeys)))
        keep_covered={r['work_key'] for r in wkr if r['disposition']!='split_false_merge'}
        kept_after_split={x for r in wkr if r['disposition']=='split_false_merge' for x in r['kept_records'].split(',') if x}
        keep_covered|={r['work_key'] for r in wkr}
        keep_covered|=newkeys
        for x in kept_after_split:
            kw=db.execute('SELECT work_key FROM v5_all_records_search WHERE record_id=?',(x,)).fetchone()
            if kw: keep_covered.add(kw[0])
        uncovered=[r['work_key'] for r in wka if r['work_key'] not in keep_covered]
        add('work_key_remaining_439_all_reviewed', not uncovered, uncovered[:5])
        split_mig_bad=[r['record_id'] for r in wkr if r['disposition']=='split_false_merge' for x in r['moved_records'].split(',') if x and not any(m['record_id']==x and m['status']=='applied_work_key_split_p2_review' and m['old_work_key']!=m['new_work_key'] for m in wkm)]
        add('work_key_split_migrations_applied', not split_mig_bad, split_mig_bad[:5])
        reg=json.load(open(os.path.join(V5_DIR,'v5_regression_report.json'),encoding='utf-8'))
        add('regression_all_pass', reg['all_passed'] and reg['passed']==reg['total'], (reg['passed'],reg['total']))
        # P1 override URLs direct
        p1bad=[r[0] for r in db.execute("SELECT record_id FROM v5_original_overrides WHERE batch_id='V5_P1_candidate_fix' AND (evidence_url NOT LIKE 'https://www.wikidata.org/wiki/Q%' OR new_original='')")]
        add('P1_32_overrides_have_wikidata_url', cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P1_candidate_fix'")==32 and not p1bad, p1bad[:5])
        add('P1_research_round2_13_overrides_have_url', cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P1_research_round2'")==13 and cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P1_research_round2' AND (evidence_url='' OR new_original='')")==0, cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P1_research_round2'"))
        add('P1_user_confirm_round3_2_overrides_and_C53_keep', cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P1_user_confirm_round3'")==2 and db.execute("SELECT disposition FROM v5_candidate_disposition WHERE record_id='CAL-c53cba869f0d'").fetchone()[0]=='human_confirmed_keep', cnt("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P1_user_confirm_round3'"))
        # P0 source propagation check
        src=db.execute("SELECT COUNT(*) FROM v5_original_overrides WHERE batch_id='V5_P0_inheritance_sync'").fetchone()[0]
        add('P0_inherited_source_sync_6', src==6, src)
        # layered auxiliary preserved
        add('layers_preserved_primary_aux_unknown', cnt('SELECT COUNT(*) FROM v_auxiliary_search')==31696 and cnt('SELECT COUNT(*) FROM v_unknown_search')==458, (cnt('SELECT COUNT(*) FROM v_auxiliary_search'),cnt('SELECT COUNT(*) FROM v_unknown_search')))
        # check no active wrong platforms specific
        spec={'CAL-88be2371243b':'PS4/PSV','CAL-72eaaf9f9bbc':'NDS/PSP/X360','CAL-6ef0ce81da3a':'X360','CAL-9eb66120d449':'MD','CAL-44ee0be401e9':'N64','CAL-06f0a6560b62':'NGC','CAL-e156293ed0a3':'NGC','CAL-2e65d4885712':'PS','CAL-37b6922636f2':'SFC','CAL-d3c3a56917b3':'PCE'}
        badp=[(rid,db.execute('SELECT platform_printed FROM v5_primary_search WHERE record_id=?',(rid,)).fetchone()) for rid,exp in spec.items() if (db.execute('SELECT platform_printed FROM v5_primary_search WHERE record_id=?',(rid,)).fetchone() or [''])[0]!=exp]
        add('platform_exclusive_fixes_10_applied', not badp, badp)
        add('mighty_no9_3ds_excluded', db.execute("SELECT v5_record_status FROM v5_all_records_search WHERE record_id='CAL-a3b51063386b'").fetchone()[0]!='active', '')
    finally:
        db.close()
    # CLI tests
    tests=[]
    def cli(*a):
        p=subprocess.run([sys.executable,'-B',os.path.join(V5_DIR,'query_v5.py'),*a],cwd=V5_DIR,capture_output=True,text=True,encoding='utf-8',errors='replace')
        if p.returncode!=0: raise RuntimeError(f'{a} rc={p.returncode}: {p.stderr[:200]}')
        return json.loads(p.stdout)
    def addt(name,ok,detail=''): tests.append({'test':name,'ok':bool(ok),'detail':str(detail)})
    try:
        r=cli('primary','铁拳6','--platform','街机','--limit','0','--json')
        hit=[x for x in r['results'] if x['record_id']=='CAL-eb462f920cdf']
        addt('primary_铁拳6_街机_TEKKEN_6', r['total_records']==1 and hit and hit[0]['effective_original_title']=='TEKKEN 6' and hit[0]['v4_original_status']=='verified_fill_official', f"total={r['total_records']}")
        r=cli('primary','--original-filter','v5_filled','--limit','0','--json')
        addt('primary_filter_v5_filled_232', r['total_records']==232 and all(x['effective_original_source']=='v5_remediation' for x in r['results']), f"total={r['total_records']}")
        r=cli('primary','--original-filter','missing','--limit','0','--json')
        addt('primary_filter_missing_1_dfa4', r['total_records']==1 and r['results'][0]['record_id']=='CAL-dfa4cab0c8bc', f"total={r['total_records']}")
        r=cli('gaps','--json')
        addt('gaps_1_dfa4', r['total']==1 and r['results'][0]['record_id']=='CAL-dfa4cab0c8bc', f"total={r['total']}")
        r=cli('primary','捉猴啦！2','--platform','PS2','--limit','0','--json')
        hits={x['record_id']:x for x in r['results']}
        addt('P0_inherited_sync_捉猴啦_all_sarugetchu2', all(x in hits and hits[x]['effective_original_title']=='サルゲッチュ2' for x in ['CAL-1d5a77ed3f29','CAL-22feaa4f34fe','CAL-ac4cce47c562','CAL-4cd63bd3507c']), f"total={r['total_records']}")
        r=cli('primary','SD高达G世纪 创世纪','--platform','PSV','--limit','0','--json')
        hit=[x for x in r['results'] if x['record_id']=='CAL-88be2371243b']
        addt('P0_SD高达_platform_PS4_PSV', hit and hit[0]['platform_printed']=='PS4/PSV' and 'PS3' not in hit[0]['platform_printed'], f"hits={len(hit)}")
        r=cli('primary','神威9号','--platform','3DS','--limit','0','--json')
        addt('cancelled_MightyNo9_3DS_not_in_primary', r['total_records']==0, f"total={r['total_records']}")
        r=cli('primary','妖怪俱乐部','--platform','FC','--limit','0','--json')
        hit=[x for x in r['results'] if x['record_id']=='CAL-6cdb6290d14c']
        addt('P1_妖怪俱乐部_妖怪倶楽部', hit and hit[0]['effective_original_title']=='妖怪倶楽部' and hit[0]['v5_original_source_type']=='v5_candidate_fix_wikidata', f"hits={len(hit)}")
        r=cli('primary','魔方终止符','--platform','PSV','--limit','0','--json')
        hit=[x for x in r['results'] if x['record_id']=='CAL-1e6d6ceb7679']
        addt('v4_魔方终止符_PeriodCube_preserved', hit and hit[0]['effective_original_title']=='ピリオドキューブ ～鳥籠のアマデウス～', f"hits={len(hit)}")
        r=cli('primary','巫师3 狂猎','--platform','PS3','--limit','0','--json')
        addt('layers_witch3_PS3_zero_primary_aux_hint', r['total_records']==0 and r['auxiliary_hints']['by_type'].get('index_or_toc_entry',0)>=1, f"total={r['total_records']}")
        r=cli('stats','--json')
        pc=r['platform_original_coverage']
        addt('stats_platform_active_sums_9744_rem1', sum(x['primary_records'] for x in pc)==9744 and sum(x['remaining_missing'] for x in pc)==1, f"sum={sum(x['primary_records'] for x in pc)}")
        r=cli('primary','--original-filter','v2_original','--limit','0','--json')
        addt('primary_filter_v2_original_9493', r['total_records']==9493, f"total={r['total_records']}")
        r=cli('primary','--original-filter','v3_filled','--limit','0','--json')
        addt('primary_filter_v3_filled_139', r['total_records']==139, f"total={r['total_records']}")
    except Exception as e:
        addt('cli_runtime',False,str(e))
    add('v5_cli_tests_all_pass', all(t['ok'] for t in tests) and len(tests)>=12, f"passed={sum(t['ok'] for t in tests)}/{len(tests)} failed={[t['test'] for t in tests if not t['ok']]}")
    failed=[x for x in ck if not x['ok']]
    summary={'total_checks':len(ck),'passed':len(ck)-len(failed),'failed':len(failed),'cli_tests_passed':sum(t['ok'] for t in tests),'cli_tests_total':len(tests),'all_passed':not failed}
    report={'v5':'UCG-v5_rc1','summary':summary,'v4_sha256':V4_SHA,'v5_db_sha256':sha(DB),'checks':ck,'query_tests':tests}
    open(os.path.join(V5_DIR,'v5_validation_report.json'),'w',encoding='utf-8').write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    md=['# UCG v5_rc1 验证报告','',f"- 检查: {summary['passed']}/{summary['total_checks']} 通过，失败 {summary['failed']}",f"- CLI 测试: {summary['cli_tests_passed']}/{summary['cli_tests_total']} 通过",f"- v4 基线 SHA-256: `{V4_SHA}`",f"- v5 库 SHA-256: `{sha(DB)}`",'','| 检查 | 结果 | 详情 |','|---|---|---|']
    for x in ck:
        d=x['detail'].replace('|','\\|').replace('\n',' ')
        if len(d)>320: d=d[:317]+'...'
        md.append(f"| `{x['name']}` | {'PASS' if x['ok'] else 'FAIL'} | {d} |")
    md.append('\n| CLI 测试 | 结果 | 详情 |\n|---|---|---|')
    for t in tests:
        d=t['detail'].replace('|','\\|').replace('\n',' ')
        if len(d)>260: d=d[:257]+'...'
        md.append(f"| `{t['test']}` | {'PASS' if t['ok'] else 'FAIL'} | {d} |")
    open(os.path.join(V5_DIR,'v5_validation_report.md'),'w',encoding='utf-8').write('\n'.join(md)+'\n')
    print(f"V5 QA: {summary['passed']}/{summary['total_checks']} PASS | CLI {summary['cli_tests_passed']}/{summary['cli_tests_total']}")
    if failed:
        for x in failed: print('FAIL',x['name'],x['detail'])
    else: print('ALL CHECKS PASSED')
    return 0 if not failed else 1
if __name__=='__main__': raise SystemExit(main())
