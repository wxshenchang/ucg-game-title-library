#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 原名复核候选库查询（只读；仅标准库）。与 ucg_v4_candidates.sqlite 同目录即可使用。

  python -B query_v4.py primary 铁拳6 --platform 街机
  python -B query_v4.py primary 东京异境 --platform PSV
  python -B query_v4.py primary --original-filter v4_filled --limit 0
  python -B query_v4.py primary --original-filter missing --limit 0
  python -B query_v4.py gaps
  python -B query_v4.py auxiliary 巫师3 狂猎 --ref REF31
  python -B query_v4.py stats
primary 仅查正式主条目（v4_primary_search）；effective_original_title 仅含 v2 已有、v3 已核验补入或 v4 已核验补入；未核验为空并标状态。
"""
from __future__ import annotations
import argparse, json, re, sqlite3, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DB = HERE / "ucg_v4_candidates.sqlite"

def skey(s):
    s = unicodedata.normalize("NFKC", s or "").casefold(); o = []
    for ch in s:
        if ch.isascii():
            if ch.isalnum(): o.append(ch)
            continue
        if not ch.isalnum(): continue
        b = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
        o.append(b.casefold() if b and b.isascii() and b.isalnum() else ch)
    return "".join(o)

PMAP = {"PS1":"PS1","PS2":"PS2","PS3":"PS3","PS4":"PS4","PS5":"PS5","PSP":"PSP","PSV":"PSV","PSVITA":"PSV","X360":"X360","XBOX360":"X360","XONE":"XOne","XBOXONE":"XOne","WIIU":"WiiU","WII":"Wii","NS":"NS","SWITCH":"NS","NINTENDOSWITCH":"NS","3DS":"3DS","N3DS":"N3DS","NDS":"NDS","GBA":"GBA","NGC":"NGC","PC":"PC"}
GENERIC = {"跨平台", "次世代跨平台", "多机种", "全平台", "多平台"}
EXT_SPLIT = re.compile(r"[\/／,，+＋、;；|&和及\\]")
def ptoks(printed):
    raw = (printed or "").strip()
    if not raw or raw in GENERIC: return []
    out = []
    for part in EXT_SPLIT.split(raw):
        c = re.sub(r"[\s_\-]+", "", part.strip()).upper()
        if not c or part.strip() in GENERIC: continue
        t = PMAP.get(c, c)
        if t not in out: out.append(t)
    return out
def ptok_search(printed): return ("|" + "|".join(ptoks(printed)) + "|") if ptoks(printed) else "|"

def open_db(p):
    p = Path(p)
    if not p.is_file(): raise SystemExit(f"错误: v4 库不存在 {p}")
    c = sqlite3.connect(str(p)); c.row_factory = sqlite3.Row; c.execute("PRAGMA query_only=ON")
    c.create_function("skey", 1, skey); c.create_function("ptok_search", 1, ptok_search)
    return c

def emit(obj, a):
    if a.json: print(json.dumps(obj, ensure_ascii=False, indent=2)); return True
    return False

def platform_args(vals):
    toks = []
    for v in vals or []:
        if (v or "").strip() in GENERIC: raise SystemExit(f"错误: 「{v}」是通用平台词，不是具体平台 token")
        ts = ptoks(v)
        if not ts: raise SystemExit(f"错误: 无法识别平台查询 {v!r}")
        for t in ts:
            if t not in toks: toks.append(t)
    return toks

def filter_sql(f):
    if not f or f == "all": return "1=1"
    if f == "has_original": return "p.effective_original_title <> ''"
    if f == "missing": return "p.effective_original_title = ''"
    if f == "v4_filled": return "p.effective_original_level = 'v4'"
    if f == "v3_filled": return "p.effective_original_level = 'v3'"
    if f == "v2_original": return "p.effective_original_level = 'v2'"
    if f == "hold": return "p.effective_original_title = ''"
    raise SystemExit("错误: --original-filter 仅支持 all/has_original/missing/v4_filled/v3_filled/v2_original/hold")

def platform_where(pt, params):
    w = []
    for t in pt:
        w.append("EXISTS (SELECT 1 FROM staged_title_platforms tp WHERE tp.record_id=p.record_id AND tp.platform_token=?)"); params.append(t)
    return w

def cmd_primary(a, db):
    key = skey(a.query) if a.query else ""
    if a.query and not key: raise SystemExit("错误: 关键词规范化后为空")
    pt = platform_args(a.platform)
    if not (key or pt or a.original_filter != "all"): raise SystemExit("错误: 至少提供关键词 / --platform / --original-filter")
    where, params = ["p.evidence_tier='primary'", filter_sql(a.original_filter)], []
    if key:
        where.append("(instr(p.title_search_key, ?) > 0 OR instr(skey(p.effective_original_title), ?) > 0 OR instr(skey(p.v2_original_title), ?) > 0 OR instr(skey(p.v3_original_title), ?) > 0 OR instr(skey(p.v4_original_title), ?) > 0)")
        params += [key, key, key, key, key]
    where += platform_where(pt, params)
    if a.type: where.append("p.evidence_type = ?"); params.append(a.type)
    if a.original_status: where.append("(p.effective_original_source = ? OR p.v3_original_status = ? OR p.v4_original_status = ?)"); params += [a.original_status, a.original_status, a.original_status]
    w = " AND ".join(where)
    agg = db.execute(f"SELECT COUNT(*) n, COUNT(DISTINCT p.work_key) w FROM v4_primary_search p WHERE {w}", params).fetchone()
    lim = "" if not a.limit else " LIMIT ?"; qp = list(params) + ([a.limit] if a.limit else [])
    rows = [dict(r) for r in db.execute(f"SELECT p.* FROM v4_primary_search p WHERE {w} ORDER BY CAST(SUBSTR(p.ref_id,4) AS INTEGER),p.page_no,p.source_row_no,p.record_id" + lim, qp)]
    aux_n = 0; aux_by = {}
    if key:
        aw = ["(instr(skey(title_printed), ?) > 0 OR instr(skey(title_original), ?) > 0)"]; ap = [key, key]
        for t in pt: aw.append("instr(ptok_search(platform_printed), ?) > 0"); ap.append("|" + t + "|")
        aux_n = db.execute("SELECT COUNT(*) FROM v_auxiliary_search WHERE " + " AND ".join(aw), ap).fetchone()[0]
        aux_by = {r[0]: r[1] for r in db.execute("SELECT evidence_type,COUNT(*) FROM v_auxiliary_search WHERE " + " AND ".join(aw) + " GROUP BY 1 ORDER BY 2 DESC", ap)}
    out = {"tier": "v4_primary", "query": {"q": a.query or "", "key": key, "platform_tokens": pt, "original_filter": a.original_filter, "type": a.type, "original_status": a.original_status},
           "total_records": agg["n"], "total_works": agg["w"], "shown": len(rows), "auxiliary_hints": {"count": aux_n, "by_type": aux_by}, "results": rows}
    if emit(out, a): return
    print(f"主条目记录 {agg['n']} 条，作品 {agg['w']} 个；显示 {len(rows)} 条。effective_original_title 含 v2 已有、v3 已核验补入或 v4 已核验补入。")
    if aux_n: print(f"提示：辅助层另有 {aux_n} 条同查证据（不计主条目）：" + "、".join(f"{k}={v}" for k, v in list(aux_by.items())[:5]))
    for r in rows:
        orig = r["effective_original_title"]
        if r["v4_original_title"]:
            osrc = f"v4补入/{r['v4_original_status']}/{r['v4_original_source_type']}"
        elif r["v3_original_title"]:
            osrc = f"v3补入/{r['v3_original_status']}/{r['v3_original_source_type']}"
        elif r["v2_original_title"]:
            osrc = "v2已有"
        else:
            osrc = f"缺({r['v4_original_status'] or r['v3_original_status'] or 'missing'})"
        print(f"[主条目] {r['title_zh']} | 原名: {orig or '∅'} | 原名来源: {osrc} | 原刊平台: {r['platform_printed']} | 平台集合: {r['platform_set']} | work={r['work_key']}")
        print(f"    出处: {r['ref_id']} p{r['page_no']} row{r['source_row_no']} | bbox={r['bbox_norm']} | {r['evidence_type']}")
        if r["v4_original_title"]:
            print(f"    v4证据: {r['v4_original_source_url']} | {r['v4_original_evidence']}")
        elif r["v3_original_title"]:
            print(f"    v3证据: {r['v3_original_source_url']} | {r['v3_original_evidence']}")
    return 0

def cmd_gaps(a, db):
    key = skey(a.query) if a.query else ""
    pt = platform_args(a.platform)
    where, params = ["p.effective_original_title = ''"], []
    if key: where.append("instr(p.title_search_key, ?) > 0"); params.append(key)
    where += platform_where(pt, params)
    w = " AND ".join(where)
    rows = [dict(r) for r in db.execute(
        "SELECT p.record_id,p.ref_id,p.page_no,p.title_zh,p.platform_printed,p.work_key,p.v3_original_status,p.v4_original_status,p.v4_match_note AS match_note,c.category,c.local_proposed,c.local_source_records,c.review_status "
        "FROM v4_primary_search p LEFT JOIN v4_original_candidates c ON c.record_id=p.record_id WHERE " + w +
        " ORDER BY CAST(SUBSTR(p.ref_id,4) AS INTEGER),p.page_no,p.source_row_no", params)]
    out = {"tier": "gaps", "query": {"q": a.query or "", "key": key, "platform_tokens": pt}, "total": len(rows), "results": rows}
    if emit(out, a): return
    print(f"仍未补入原名的正式主条目 {len(rows)} 条（不含已核验补入/已有原名）。")
    for r in rows:
        print(f"[缺原名] {r['title_zh']} | {r['platform_printed']} | {r['ref_id']} p{r['page_no']} | v3={r['v3_original_status']} v4={r['v4_original_status']} | {r['category']} | 本地候选={r['local_proposed'] or '-'}")
        print(f"    {r['match_note']}")
    return 0

def cmd_auxiliary(a, db):
    key = skey(a.query) if a.query else ""; pt = platform_args(a.platform)
    where, params = ["1=1"], []
    if key: where.append("(instr(skey(title_printed), ?) > 0 OR instr(skey(title_original), ?) > 0)"); params += [key, key]
    for t in pt: where.append("instr(ptok_search(platform_printed), ?) > 0"); params.append("|" + t + "|")
    if a.type: where.append("evidence_type = ?"); params.append(a.type)
    if a.ref: where.append("ref_id = ?"); params.append(a.ref)
    if a.kind: where.append("evidence_kind = ?"); params.append(a.kind)
    w = " AND ".join(where); total = db.execute(f"SELECT COUNT(*) FROM v_auxiliary_search WHERE {w}", params).fetchone()[0]
    lim = "" if not a.limit else " LIMIT ?"; qp = list(params) + ([a.limit] if a.limit else [])
    rows = [dict(r) for r in db.execute(f"SELECT * FROM v_auxiliary_search WHERE {w} ORDER BY CAST(SUBSTR(ref_id,4) AS INTEGER),page_no,evidence_id" + lim, qp)]
    out = {"tier": "auxiliary", "query": {"q": a.query or "", "key": key, "platform_tokens": pt, "type": a.type, "ref": a.ref, "kind": a.kind}, "total": total, "shown": len(rows), "results": rows}
    if emit(out, a): return
    print(f"辅助证据 {total} 条；显示 {len(rows)} 条（不计主条目）。")
    for r in rows:
        print(f"[辅助:{r['evidence_type']}] {r['title_printed'] or r['evidence_kind']} | {r['platform_printed'] or '-'} | {r['ref_id']} p{r['page_no']} | {r['tier_reason']}")

def cmd_stats(a, db):
    counts = {}
    for t in ["v4_original_candidates", "v4_original_evidence", "v3_original_candidates", "v3_direct_titles", "v_primary_search", "v_auxiliary_search", "v_unknown_search", "staged_direct_titles", "evidence_classification"]:
        counts[t] = db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    rows = [dict(r) for r in db.execute("SELECT * FROM v4_platform_original_coverage ORDER BY remaining_missing DESC, primary_records DESC")]
    src_rows = [dict(r) for r in db.execute("SELECT * FROM v4_source_type_coverage ORDER BY filled DESC, source_type")]
    if getattr(a, "json", False):
        print(json.dumps({"table_counts": counts, "platform_original_coverage": rows, "source_type_coverage": src_rows}, ensure_ascii=False, indent=2)); return
    print(f"表计数: {counts}")
    print("平台原名覆盖（v4 后）:")
    for r in rows:
        print(f"  {r['platform_printed']:<22} 主条目 {r['primary_records']:>4} | v2有 {r['v2_has_original']:>4} 缺 {r['v2_missing']:>3} | v3补 {r['v3_filled_total']:>3} | v4补 {r['v4_filled_total']:>3} (official {r['v4_official_fill']} bangumi {r['v4_bangumi_fill']} press {r['v4_press_fill']} public_db {r['v4_public_db_fill']}) | 仍缺 {r['remaining_missing']:>2} | 覆盖 {r['covered_after_v4']}/{r['primary_records']}")
    print("v4 补入来源类型:")
    for r in src_rows:
        print(f"  {r['source_type']:<32} {r['batch_id']:<36} 记录 {r['records']:>3} 补入 {r['filled']:>3} 保留 {r['held']:>2}")
    return 0

def main():
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
    ap = argparse.ArgumentParser(description="UCG v4 原名复核候选库查询")
    ap.add_argument("--db", default=str(DEFAULT_DB))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("primary"); p.add_argument("query", nargs="?", default=""); p.add_argument("--platform", action="append", default=[])
    p.add_argument("--limit", type=int, default=20); p.add_argument("--json", action="store_true")
    p.add_argument("--type", choices=["formal_card_entry", "formal_release_list_entry"])
    p.add_argument("--original-filter", default="all", choices=["all","has_original","missing","v4_filled","v3_filled","v2_original","hold"])
    p.add_argument("--original-status")
    g = sub.add_parser("gaps"); g.add_argument("query", nargs="?", default=""); g.add_argument("--platform", action="append", default=[]); g.add_argument("--json", action="store_true")
    x = sub.add_parser("auxiliary"); x.add_argument("query", nargs="?", default=""); x.add_argument("--platform", action="append", default=[]); x.add_argument("--ref"); x.add_argument("--type"); x.add_argument("--kind")
    x.add_argument("--limit", type=int, default=20); x.add_argument("--json", action="store_true")
    s = sub.add_parser("stats"); s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    db = open_db(a.db)
    try:
        if a.cmd == "primary": return cmd_primary(a, db)
        if a.cmd == "gaps": return cmd_gaps(a, db)
        if a.cmd == "auxiliary": return cmd_auxiliary(a, db)
        if a.cmd == "stats": return cmd_stats(a, db)
    except sqlite3.Error as exc:
        raise SystemExit(f"数据库错误: {exc}")

if __name__ == "__main__":
    main()
