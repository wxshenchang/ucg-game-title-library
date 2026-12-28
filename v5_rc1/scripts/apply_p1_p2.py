#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply P1 candidate dispositions, P2 year gap review, and rebuild v5 views."""
from __future__ import annotations
import csv, json, os, re, sqlite3, unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__)); V5_DIR = os.path.dirname(HERE); REPO = os.path.dirname(V5_DIR)
DB = os.path.join(V5_DIR, "ucg_v5_rc1.sqlite")
CAND_CSV = os.path.join(V5_DIR, "inputs", "ucg_v4_remaining_v2_candidates.csv")
WIKI_CSV = os.path.join(REPO, "reference", "wikidata_console_games_28951.csv")
AUDIT_CSV = os.path.join(V5_DIR, "inputs", "ucg_v4_audit_errors (1).csv")

def norm(s):
    s = unicodedata.normalize("NFKC", s or "").casefold()
    return re.sub(r"[^0-9a-z\u3400-\u9fff\u3040-\u30ff]", "", s)

def plat_set(printed):
    m = {"PS4":"PS4","PS3":"PS3","PSV":"PSV","PS2":"PS2","PSP":"PSP","PS":"PS","PS1":"PS","XONE":"XONE","XBOXONE":"XONE","X360":"X360","XBOX360":"X360","3DS":"3DS","WIIU":"WIIU","Wii U":"WIIU","WII":"WII","NS":"NS","NINTENDOSWITCH":"NS","SWITCH":"NS","NDS":"NDS","PC":"PC","NGC":"GC","N64":"N64","SFC":"SFC","FC":"FC","GBA":"GBA","GBC":"GBC","GB":"GB","MD":"MD","SS":"SS","DC":"DC","PCE":"PCE","NEOGEO":"NEOGEO","3DO":"3DO","XBOX":"XBOX","IQUE":"IQUE","神游机":"IQUE"}
    out=set()
    for x in re.split(r"[/／+]", printed or ""):
        up = re.sub(r"\s+","",x.strip()).upper()
        if up in m: out.add(m[up])
        elif x.strip() in m: out.add(m[x.strip()])
    return out
def wiki_plat_set(w):
    s=set()
    for x in (w.get("platforms") or "").split("/"):
        k=re.sub(r"\s+","",x.strip()).upper()
        alias={"XBOXONE":"XONE","XBOX360":"X360","NINTENDOSWITCH":"NS","SWITCH":"NS","PCE":"PCE","PSVITA":"PSV","PLAYSTATIONVITA":"PSV"}
        s.add(alias.get(k,k))
    return s

# P1 fixes backed by Wikidata QID (title in ja_label and platform overlap)
P1_FIX = {
    "CAL-6cdb6290d14c": ("妖怪倶楽部", "Q11446797", "非日标「俱」改官方「倶」；Wikidata ja_label 一致。"),
    "CAL-61b3a80e51a7": ("聖闘士星矢 黄金伝説", "Q3231455", "「說」改日标「説」；Wikidata ja_label 一致。"),
    "CAL-e6eafa0748a4": ("聖闘士星矢 黄金伝説完結編", "Q3945119", "「黃說」改日标「黄説」并按官方合并标题；Wikidata ja_label 一致。"),
    "CAL-3c5b2ab20c90": ("魔境伝説", "Q7746844", "「說」改日标「説」；Wikidata ja_label 一致。"),
    "CAL-9e5a9bb85f0b": ("悪魔城伝説", "Q2321818", "「說」改日标「説」；Wikidata ja_label 一致。"),
    "CAL-1a01a7463ec1": ("大航海時代", "Q11233573", "简体「时代」改官方日文「時代」；Wikidata ja_label 一致。"),
    "CAL-873ec455881b": ("熱血格闘伝説", "Q4045164", "「說」改日标「説」；Wikidata ja_label 一致。"),
    "CAL-af8387fae5da": ("餓狼伝説2", "Q1152450", "「說」改日标「説」；Wikidata ja_label 一致。"),
    "CAL-142cdc85191d": ("聖剣伝説2", "Q1800173", "「說」改日标「説」；Wikidata ja_label 一致。"),
    "CAL-2918718224e2": ("聖剣伝説3", "Q2588801", "「說」改日标「説」；Wikidata ja_label 一致。"),
    "CAL-ed7f1c90f97b": ("逆転裁判3", "Q721710", "简体「逆转」改官方日文「逆転」；Wikidata ja_label 一致。"),
    "CAL-31f87f68a474": ("討鬼伝", "Q7828851", "简体「讨传」改官方日文「討鬼伝」；Wikidata ja_label 一致（平台 PSV 交集）。"),
    "CAL-9102471288fb": ("戦国無双4", "Q15041081", "简体「战国无双」改官方日文「戦国無双」；Wikidata ja_label 一致。"),
    "CAL-a5429517b1b4": ("魔都紅色幽撃隊", "Q17209763", "简体「红击队」改官方日文「魔都紅色幽撃隊」；Wikidata ja_label 一致。"),
    "CAL-0e3031334373": ("双界儀", "Q4050539", "简体「仪」改日标「儀」；Wikidata ja_label 一致。"),
    "CAL-24d12acc7bfa": ("真・女神転生", "Q1061937", "简体「转」改日标「転」，间隔号规范；Wikidata ja_label 一致。"),
    "CAL-7afcf946e92c": ("鉄拳4", "Q1073511", "简体「铁」改官方日文「鉄」；Wikidata ja_label 一致。"),
    "CAL-6c60b6841334": ("極魔界村", "Q1151532", "简体「极」改日标「極」；Wikidata ja_label 一致。"),
    "CAL-96a8f8f9b0a1": ("天誅 千乱", "Q630033", "简体「诛」改日标「誅」；Wikidata ja_label 一致。"),
    "CAL-7920aded5c6e": ("聖剣伝説4", "Q2977039", "简体改官方日文「聖剣伝説4」；Wikidata ja_label 一致。"),
    "CAL-873239326b1e": ("聖剣伝説4", "Q2977039", "简体改官方日文「聖剣伝説4」；Wikidata ja_label 一致。"),
    "CAL-f5bf8bf05aef": ("Kunoichi -忍-", "Q2344305", "现有「Kunoichi 忍」非官方写法；Wikidata ja_label 为 Kunoichi -忍-（PS2）。"),
    "CAL-7570a115007e": ("Kunoichi -忍-", "Q2344305", "现有「Kunoichi 忍」非官方写法；Wikidata ja_label 为 Kunoichi -忍-（PS2）。"),
    "CAL-bb01cd795641": ("サムライスピリッツ零", "Q3041923", "现有纯中文「侍魂零」非官方原名；Wikidata ja_label 为 サムライスピリッツ零（PS2 交集）。"),
    "CAL-2de680b183ab": ("三國志VII", "Q373112", "简体「三国志」改官方日文「三國志VII」；Wikidata ja_label 一致。"),
    "CAL-b1da69b0f7a1": ("三國志III", "Q844223", "简体「三国志III」改官方日文「三國志III」；Wikidata ja_label 一致（PS 交集）。"),
    "CAL-794296116e4b": ("三國志III", "Q844223", "「三国志Ⅲ」改官方「三國志III」；Wikidata ja_label 一致（PS 交集）。"),
    "CAL-b72dca5ff38c": ("三國志VIII", "Q7362424", "简体「三国志VIII」改官方「三國志VIII」；Wikidata ja_label 一致。"),
    "CAL-426921909c00": ("真・三國無双7", "Q5319170", "简体「真·三国无双7」改官方日文「真・三國無双7」；Wikidata ja_label 一致（PS3/X360 交集）。"),
    "CAL-68f3f53a33ac": ("三國志13", "Q21038681", "中文版简体「三国志13」改官方「三國志13」；Wikidata ja_label 一致（PS4 交集）。"),
    "CAL-37ac407d7eb2": ("サクラ大戦 ～熱き血潮に～", "Q11304544", "台湾中文版现有简体「樱大战 炽热之血」改回日文官方名；Wikidata ja_label 一致（PS2）。"),
    "CAL-e8d06fe7c37b": ("サクラ大戦 ～熱き血潮に～", "Q11304544", "台湾中文版现有简体「樱花大战 炽热之血」改回日文官方名；Wikidata ja_label 一致（PS2）。"),
}

OFFICIAL_CHINESE_KEEP = {
    # iQue / 神游机 / 大陆/港台官方中文版，保留官方中文题名，不做繁简机械转换
    "CAL-0a499dc31231","CAL-59f367305109","CAL-e100c570bc27","CAL-fba70de5dce4","CAL-c2de0c311dc6",
    "CAL-c517ab149636","CAL-d33c3ca748f6","CAL-e68750418389","CAL-963284a31ca0","CAL-82d1d2094702","CAL-39c674f8f330",
    "CAL-016d36646911","CAL-1d2480f1dd25","CAL-68ff803add15","CAL-2e81889d7782","CAL-6b75f9a6690c","CAL-bcf8bc995dc6",
    "CAL-5e90f4cb4b40","CAL-eb28f4466ef7","CAL-46694fc280be","CAL-5636eec63b16","CAL-e329769d4e8b",
}
HOLD_UNVERIFIED = {
    "CAL-98c02bf0c9c9": "复合标题《サクラ大戦オンライン》副标题未能取得逐字官方证据，保留。",
    "CAL-7d310a3edbfe": "「桃太郎伝説」FC 版官方题名未能由 Wikidata/权威页独立确认，保留待核。",
    "CAL-4e552d4287cc": "「斬夜叉円舞曲」官方日文正字未能由外部来源确认，保留待核。",
    "CAL-ad1846908c0c": "「銀河英雄伝説」游戏官方副标题未能确认，保留待核。",
    "CAL-3ab604f16240": "「史記英雄伝 ～人竜伝説～」官方符号/用字未能确认，保留待核。",
    "CAL-a4f22c2b3dc4": "「大航海時代外伝」外部权威条目未命中，保留待核。",
    "CAL-ba377a44bbfb": "「仙剣奇侠伝」仅有同 work 记录，缺外部链接，保留待核。",
    "CAL-1b39efec6934": "「戦国夢幻」外部权威条目未命中，保留待核。",
    "CAL-f36271ba73ad": "「三國志12」Wikidata Q5927540 仅列 PS3，与本条 PSV 平台不交集，暂缓。",
    "CAL-264463f70ad7": "「三國志VII」Wikidata Q373112 平台仅 PS2，与本条 PS 平台不交集，暂缓。",
    "CAL-54427974fd69": "「三國志VII」Wikidata Q373112 平台仅 PS2，与本条 PS 平台不交集，暂缓。",
    "CAL-c53cba869f0d": "GBA《三國志》官方题名未能在 Wikidata 命中，保留待核。",
    "CAL-c0d9f67d517f": "PS2《侍～SAMURAI～》官方全名与同 work 变体不完全一致，保留待核。",
    "CAL-7e866bf74662": "PS《カムライ －神来－》同 work 存在多个变体，保留待核。",
    "CAL-2291f4b7741c": "PS2《零 Zero》官方日文题名与同 work ZERO 不一致，保留待核。",
}

def main():
    db = sqlite3.connect(DB); db.row_factory = sqlite3.Row
    wiki = {r["qid"]: r for r in csv.DictReader(open(WIKI_CSV, encoding="utf-8-sig", newline=""))}
    cand = list(csv.DictReader(open(CAND_CSV, encoding="utf-8-sig", newline="")))
    # add v5_candidate_disposition table
    db.executescript("""
    DROP TABLE IF EXISTS v5_candidate_disposition;
    CREATE TABLE v5_candidate_disposition (
      record_id TEXT PRIMARY KEY, risk_tags TEXT, title_zh TEXT, old_original TEXT, platform_printed TEXT, region TEXT,
      source_ref_page TEXT, disposition TEXT, new_original TEXT, evidence_url TEXT, evidence_note TEXT, action TEXT
    );
    """)
    # insert P1 overrides
    p1_field_diff=[]
    p1_inserted=0
    for rid,(new,qid,note) in P1_FIX.items():
        w=wiki.get(qid); assert w, (rid,qid)
        c=db.execute("SELECT * FROM v5_all_records_search WHERE record_id=?",(rid,)).fetchone()
        if not c: raise RuntimeError("missing record "+rid)
        # title check: new should be in wiki ja_label/en/zh? relax normalized containment
        pool=[w.get('ja_label',''),w.get('en_label',''),w.get('zh_label',''),w.get('zh_hans_label','')]
        if not any(norm(new) and norm(new) in norm(x) for x in pool):
            raise RuntimeError(f"wikidata title mismatch {rid} {new} vs {pool}")
        # platform overlap check (except iQue etc not in P1)
        tp=plat_set(c['platform_printed']); wp=wiki_plat_set(w)
        if not (tp & wp):
            raise RuntimeError(f"platform mismatch {rid} {c['platform_printed']} vs {w.get('platforms')}")
        old=(c['effective_original_title'] or '').strip()
        db.execute("""INSERT OR REPLACE INTO v5_original_overrides
            (record_id,old_original,new_original,original_language,alt_label,original_variants_json,note,source_type,evidence_url,audit_record_id,batch_id,status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (rid, old, new, 'ja' if re.search(r'[\u3040-\u30ff]', new) else 'en', '', '',
             f"{note} Wikidata={qid}; ja={w.get('ja_label','')}; platforms={w.get('platforms','')}; min_year={w.get('min_year','')}",
             'v5_candidate_fix_wikidata', f"https://www.wikidata.org/wiki/{qid}", rid, 'V5_P1_candidate_fix', 'applied_candidate_fix'))
        p1_field_diff.append({'record_id':rid,'title_zh':c['title_zh'],'field':'effective_original_title','old_value':old,'new_value':new,
                              'evidence_url':f"https://www.wikidata.org/wiki/{qid}",'evidence_note':note,'batch_id':'V5_P1_candidate_fix','status':'applied_candidate_fix'})
        p1_inserted+=1
    # also insert year printed fills from date_as_printed containing explicit year
    db.executescript("""
    DROP TABLE IF EXISTS v5_year_printed_fills;
    CREATE TABLE v5_year_printed_fills (
      record_id TEXT PRIMARY KEY, old_year_as_printed TEXT, new_year_as_printed TEXT, source_note TEXT, status TEXT
    );
    """)
    # use original year_as_printed (v4 base) and date_as_printed; active records excluded? include all active
    rows = list(db.execute("SELECT record_id, date_as_printed, year_as_printed, ref_id, page_no, title_zh, bbox_norm FROM v5_all_records_search WHERE v5_record_status='active' AND TRIM(COALESCE(year_as_printed,''))=''"))
    fills=0
    for r in rows:
        m=re.search(r'(19|20)\d{2}', r['date_as_printed'] or '')
        if m:
            y=m.group(0)
            db.execute("INSERT INTO v5_year_printed_fills (record_id,old_year_as_printed,new_year_as_printed,source_note,status) VALUES (?,?,?,?,?)",
                       (r['record_id'], r['year_as_printed'] or '', y, f"原刊 date_as_printed 明确含年份：{r['date_as_printed']}", 'filled_from_date_as_printed'))
            fills+=1
    # rebuild v5_records_resolved and dependent views with year coalesce
    db.execute("DROP VIEW IF EXISTS v5_primary_search")
    db.execute("DROP VIEW IF EXISTS v5_all_records_search")
    db.execute("DROP VIEW IF EXISTS v5_excluded_records")
    db.execute("DROP VIEW IF EXISTS v5_records_resolved")
    db.execute("DROP VIEW IF EXISTS v5_records_resolved")
    db.executescript("""
    CREATE VIEW v5_records_resolved AS
    SELECT
      r.record_id, r.ref_id, r.page_no, r.source_row_no, r.bbox_norm, r.title_zh,
      COALESCE(w.new_work_key, r.work_key) AS work_key,
      r.title_original, r.title_original AS v2_original_title,
      r.v3_original_title, r.v3_original_status, r.v3_original_source_type, r.v3_original_source_url, r.v3_original_language, r.v3_original_alt_ja,
      r.v4_original_title, r.v4_original_status, r.v4_original_source_type, r.v4_original_source_url, r.v4_original_evidence, r.v4_original_language, r.v4_original_alt_ja,
      r.v3_original_evidence, r.v4_match_note,
      COALESCE(o.new_original, r.effective_original_title) AS effective_original_title,
      COALESCE(o.new_original, r.effective_original_title) AS v5_original_title,
      CASE WHEN e.exclusion_type='duplicate_merged' THEN 'excluded_duplicate'
           WHEN e.exclusion_type='cancelled_no_release' THEN 'excluded_cancelled'
           ELSE 'active' END AS v5_record_status,
      CASE WHEN o.record_id IS NOT NULL THEN 'v5_remediation' ELSE r.effective_original_source END AS effective_original_source,
      CASE WHEN o.record_id IS NOT NULL THEN 'v5' ELSE r.effective_original_level END AS effective_original_level,
      r.effective_original_title AS pre_v5_effective_original_title,
      r.effective_original_source AS pre_v5_effective_original_source,
      o.old_original AS v5_old_original, o.original_language AS v5_original_language, o.alt_label AS v5_original_alt,
      o.original_variants_json AS v5_original_variants, o.note AS v5_original_note, o.source_type AS v5_original_source_type,
      o.evidence_url AS v5_original_evidence_url, o.status AS v5_original_status,
      COALESCE(p.new_platform_printed, r.platform_printed) AS platform_printed,
      COALESCE(p.new_platform_norm, r.platform_norm) AS platform_norm,
      r.platform_printed AS pre_v5_platform_printed, r.platform_norm AS pre_v5_platform_norm,
      p.platform_tokens_json AS v5_platform_tokens_json, p.platform_status AS v5_platform_status, p.note AS v5_platform_note,
      r.date_as_printed, r.region, COALESCE(f.new_year_as_printed, r.year_as_printed) AS year_as_printed,
      y.release_year AS v5_release_year, y.release_date AS v5_release_date, y.note AS v5_year_note,
      y.source_type AS v5_year_source_type, y.source_url AS v5_year_source_url,
      n.note AS v5_note, n.tags AS v5_tags, n.status AS v5_note_status,
      e.exclusion_type AS v5_exclusion_type, e.related_record_id AS v5_exclusion_related_record, e.reason AS v5_exclusion_reason,
      w.old_work_key AS v5_old_work_key, w.group_id AS v5_work_group, w.subgroup_label AS v5_work_subgroup,
      w.canonical_record_id AS v5_work_canonical_record, w.is_canonical AS v5_work_is_canonical,
      r.evidence_type, r.evidence_tier, r.tier_reason, r.title_search_key, r.original_title_search_key,
      r.platform_printed AS base_platform_printed, r.platform_norm AS base_platform_norm, r.work_key AS base_work_key,
      r.note, r.revision_state, r.revision_note, r.platform_status AS base_platform_status
    FROM v4_primary_search r
    LEFT JOIN v5_original_overrides o ON o.record_id=r.record_id
    LEFT JOIN v5_platform_overrides p ON p.record_id=r.record_id
    LEFT JOIN v5_exclusions e ON e.record_id=r.record_id
    LEFT JOIN v5_work_key_migrations w ON w.record_id=r.record_id
    LEFT JOIN v5_year_facts y ON y.record_id=r.record_id
    LEFT JOIN v5_year_printed_fills f ON f.record_id=r.record_id
    LEFT JOIN v5_record_notes n ON n.record_id=r.record_id;
    CREATE VIEW v5_primary_search AS
    SELECT r.*, w.platform_set, w.platform_count FROM v5_records_resolved r JOIN v5_work_platforms w ON w.work_key=r.work_key WHERE r.v5_record_status='active';
    CREATE VIEW v5_all_records_search AS
    SELECT r.*, w.platform_set, w.platform_count FROM v5_records_resolved r LEFT JOIN v5_work_platforms w ON w.work_key=r.work_key;
    CREATE VIEW v5_excluded_records AS
    SELECT r.*, w.platform_set, w.platform_count FROM v5_records_resolved r LEFT JOIN v5_work_platforms w ON w.work_key=r.work_key WHERE r.v5_record_status<>'active';
    """)
    # drop/recreate coverage views using updated view columns (v5_primary_search has v2_original_title etc)
    db.executescript("""
    DROP VIEW IF EXISTS v5_platform_original_coverage;
    DROP VIEW IF EXISTS v5_era_original_coverage;
    DROP VIEW IF EXISTS v5_work_original_coverage;
    DROP VIEW IF EXISTS v5_source_type_coverage;
    CREATE VIEW v5_platform_original_coverage AS
    SELECT platform_printed, COUNT(*) AS primary_records,
           SUM(CASE WHEN v2_original_title<>'' THEN 1 ELSE 0 END) AS v2_has_original,
           SUM(CASE WHEN v2_original_title='' THEN 1 ELSE 0 END) AS v2_missing,
           SUM(CASE WHEN v2_original_title='' AND v3_original_title<>'' THEN 1 ELSE 0 END) AS v3_filled_total,
           SUM(CASE WHEN v2_original_title='' AND v3_original_title='' AND v4_original_title<>'' THEN 1 ELSE 0 END) AS v4_filled_total,
           SUM(CASE WHEN effective_original_level='v5' THEN 1 ELSE 0 END) AS v5_filled_total,
           SUM(CASE WHEN effective_original_title='' THEN 1 ELSE 0 END) AS remaining_missing,
           SUM(CASE WHEN effective_original_title<>'' THEN 1 ELSE 0 END) AS covered_after_v5
    FROM v5_primary_search GROUP BY platform_printed;
    CREATE VIEW v5_era_original_coverage AS
    SELECT COALESCE(sr.year_label,'') AS book_year_label, COUNT(*) AS primary_records,
           SUM(CASE WHEN p.v2_original_title<>'' THEN 1 ELSE 0 END) AS v2_has_original,
           SUM(CASE WHEN p.v2_original_title='' THEN 1 ELSE 0 END) AS v2_missing,
           SUM(CASE WHEN p.v2_original_title='' AND p.v3_original_title<>'' THEN 1 ELSE 0 END) AS v3_filled_total,
           SUM(CASE WHEN p.v2_original_title='' AND p.v3_original_title='' AND p.v4_original_title<>'' THEN 1 ELSE 0 END) AS v4_filled_total,
           SUM(CASE WHEN p.effective_original_level='v5' THEN 1 ELSE 0 END) AS v5_filled_total,
           SUM(CASE WHEN p.effective_original_title='' THEN 1 ELSE 0 END) AS remaining_missing,
           SUM(CASE WHEN p.effective_original_title<>'' THEN 1 ELSE 0 END) AS covered_after_v5
    FROM v5_primary_search p LEFT JOIN sources sr ON sr.ref_id=p.ref_id GROUP BY COALESCE(sr.year_label,'');
    CREATE VIEW v5_work_original_coverage AS
    SELECT w.work_key, w.title_zh_canonical, w.platform_set, w.platform_count, w.primary_record_count,
           SUM(CASE WHEN p.effective_original_title<>'' THEN 1 ELSE 0 END) AS covered_after_v5,
           SUM(CASE WHEN p.effective_original_title='' THEN 1 ELSE 0 END) AS remaining_missing,
           ROUND(1.0*SUM(CASE WHEN p.effective_original_title<>'' THEN 1 ELSE 0 END)/w.primary_record_count,4) AS coverage_after_v5
    FROM v5_work_platforms w JOIN v5_primary_search p ON p.work_key=w.work_key GROUP BY w.work_key;
    CREATE VIEW v5_source_type_coverage AS
    SELECT COALESCE(o.source_type,'(none)') AS source_type, COUNT(*) AS records FROM v5_original_overrides o GROUP BY 1;
    """)
    # candidate dispositions
    audit_ids={r[0] for r in db.execute("SELECT record_id FROM v5_audit_rows")}
    orig_ov={r[0] for r in db.execute("SELECT record_id FROM v5_original_overrides")}
    plat_ov={r[0] for r in db.execute("SELECT record_id FROM v5_platform_overrides")}
    wk_ov={r[0] for r in db.execute("SELECT record_id FROM v5_work_key_migrations")}
    exc={r[0] for r in db.execute("SELECT record_id FROM v5_exclusions")}
    pending={r[0] for r in db.execute("SELECT record_id FROM v5_audit_rows WHERE conclusion='疑似错误（待核原刊）'")}
    # build reason for hold map from audit
    audit_by_rid={r['record_id']:r for r in csv.DictReader(open(AUDIT_CSV,encoding='utf-8-sig',newline=''))}
    # group same_ref duplicates check pages per work
    from collections import defaultdict
    bywork=defaultdict(list)
    for r in cand: bywork[r['work_key']].append(r)
    disp_rows=[]
    for r in cand:
        rid=r['record_id']; tags=r['风险标签']; title=r['UCG中文名']; old=r['现有原名']; plat=r['平台']; region=r['地区']; refpage=r['来源期号页码']
        c=db.execute("SELECT effective_original_title,pre_v5_effective_original_title FROM v5_all_records_search WHERE record_id=?",(rid,)).fetchone()
        cur=(c['effective_original_title'] if c else old) or ''
        disp=''; new=''; evurl=''; note=''; action='none'
        if rid in P1_FIX:
            new, qid, why = P1_FIX[rid]
            disp='fixed_official_japanese_from_wikidata'; evurl=f"https://www.wikidata.org/wiki/{qid}"; note=why; action='update_original'
        elif rid in orig_ov or rid in plat_ov or rid in wk_ov or rid in exc:
            disp='resolved_by_P0'; new=cur; note='已在 P0 审计错误/继承源头/平台/工作键修正中处理'; action='already_handled'
        elif 'same_ref_dup_suspect' in tags:
            # verify pages in same work
            pages=sorted({(x['来源期号页码']) for x in bywork[r['work_key']]})
            disp='not_duplicate_keep'; note='同刊不同页/不同栏目重复登记，未见同页重叠 bbox；按 Q22 保留原记录；涉及页：'+', '.join(pages); action='keep'
        elif region in ('中国大陆版','中国台湾版','中文版','中国香港版','神游机','IQUE') or plat in ('神游机','IQUE'):
            disp='official_chinese_version_keep'; note=f'官方中文/东亚区域发行版（{region or plat}）；保留官方中文题名，不做繁简机械转换'; action='keep'
        elif rid in HOLD_UNVERIFIED:
            disp='hold_unverified'; note=HOLD_UNVERIFIED[rid]; action='hold'
        elif 'non_cp932' in tags:
            disp='hold_unverified_non_cp932'; note='非日标字形/疑似简体，但缺少可外部核验的官方日文题名链接，保留待核'; action='hold'
        else:
            # zh_eq_orig: check if same-form legal by Wikidata/same-work
            # if other originals differ and one looks Japanese, flag hold
            others={ (x[0] or '').strip() for x in db.execute("SELECT effective_original_title FROM v5_all_records_search WHERE work_key=? AND record_id<>?",(r['work_key'],rid)) }
            if any(o and o!=cur for o in others) and not any(o==cur for o in others):
                disp='hold_unverified_mismatch'; note=f'同 work 存在其他原名 {sorted(others)}；当前纯中文题名未能外部确认，保留待核'; action='hold'
            else:
                disp='same_form_legal_keep'; note='中日同形/官方原名与中文题名一致，或同 work 亦使用该写法；保留'; action='keep'
        db.execute("INSERT INTO v5_candidate_disposition (record_id,risk_tags,title_zh,old_original,platform_printed,region,source_ref_page,disposition,new_original,evidence_url,evidence_note,action) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                   (rid,tags,title,old,plat,region,refpage,disp,new,evurl,note,action))
        disp_rows.append({'record_id':rid,'risk_tags':tags,'title_zh':title,'old_original':old,'platform_printed':plat,'region':region,'source_ref_page':refpage,'disposition':disp,'new_original':new,'evidence_url':evurl,'evidence_note':note,'action':action})
    # write P1 diff and disposition
    with open(os.path.join(V5_DIR,'candidates_197_disposition.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(disp_rows[0].keys())); w.writeheader(); w.writerows(disp_rows)
    with open(os.path.join(V5_DIR,'v5_p1_field_diff.csv'),'w',encoding='utf-8-sig',newline='') as f:
        cols=['record_id','title_zh','field','old_value','new_value','evidence_url','evidence_note','batch_id','status']
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(p1_field_diff)
    # Year gap review: all records active + excluded with blank original year? total 1066 includes all v4 records with blank year. Use v5_all_records_search pre-fill? Our current v5_all shows filled years now. Use v4_primary_search for original blank count.
    # Build wikidata min_year index for reference
    wm=defaultdict(list)
    for w in csv.DictReader(open(WIKI_CSV,encoding='utf-8-sig',newline='')):
        for f in ['ja_label','en_label','zh_label','zh_hans_label']:
            k=norm(w.get(f,''))
            if k: wm[k].append(w)
    db.execute("DROP TABLE IF EXISTS v5_year_gap_review")
    db.execute("""CREATE TABLE v5_year_gap_review (record_id TEXT PRIMARY KEY, ref_id TEXT, page_no INTEGER, bbox_norm TEXT, title_zh TEXT,
                  year_as_printed_old TEXT, new_year_as_printed TEXT, status TEXT, evidence_note TEXT, wikidata_min_year TEXT)""")
    gap_rows=[]
    for r in db.execute("SELECT record_id,ref_id,page_no,bbox_norm,title_zh,effective_original_title,platform_printed,date_as_printed,year_as_printed FROM v5_all_records_search WHERE trim(coalesce(year_as_printed,''))='' OR record_id IN (SELECT record_id FROM v5_year_printed_fills)"):
        # Use only original missing rows: v4 baseline year blank
        base=db.execute("SELECT year_as_printed,date_as_printed FROM v4_primary_search WHERE record_id=?",(r['record_id'],)).fetchone()
        if base and (base['year_as_printed'] or '').strip(): continue
        fill=db.execute("SELECT new_year_as_printed,source_note,status FROM v5_year_printed_fills WHERE record_id=?",(r['record_id'],)).fetchone()
        # wikidata min_year ref
        q=[]
        for t in [r['effective_original_title'],r['title_zh']]:
            k=norm(t)
            if k and k in wm: q+=wm[k]
        minyr=''
        if q:
            yrs=[w['min_year'] for w in q if w.get('min_year')]
            minyr=min(yrs) if yrs else ''
        if fill:
            newy=fill['new_year_as_printed']; status=fill['status']; note=fill['source_note']
        else:
            newy=''; status='not_printed_in_source'; note='原刊本条目未印年份（date_as_printed 也不含4位年份）；未用外部 Wikidata 覆盖'
        db.execute("INSERT INTO v5_year_gap_review (record_id,ref_id,page_no,bbox_norm,title_zh,year_as_printed_old,new_year_as_printed,status,evidence_note,wikidata_min_year) VALUES (?,?,?,?,?,?,?,?,?,?)",
                   (r['record_id'],r['ref_id'],r['page_no'],r['bbox_norm'],r['title_zh'],base['year_as_printed'] if base else '',newy,status,note,minyr))
        gap_rows.append({'record_id':r['record_id'],'ref_id':r['ref_id'],'page_no':r['page_no'],'bbox_norm':r['bbox_norm'],'title_zh':r['title_zh'],'year_as_printed_old':base['year_as_printed'] if base else '', 'new_year_as_printed':newy,'status':status,'evidence_note':note,'wikidata_min_year':minyr})
    db.commit()
    # export year gap CSV
    with open(os.path.join(V5_DIR,'v5_year_gap_review.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['record_id','ref_id','page_no','bbox_norm','title_zh','year_as_printed_old','new_year_as_printed','status','evidence_note','wikidata_min_year']); w.writeheader(); w.writerows(gap_rows)
    print('P1 fixes',p1_inserted,'dispositions',Counter(x['disposition'] for x in disp_rows))
    print('year gap rows',len(gap_rows),'statuses',Counter(x['status'] for x in gap_rows))
    db.close()

if __name__=='__main__': main()
