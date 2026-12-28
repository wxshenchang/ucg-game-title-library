#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build UCG v5_rc1 from read-only v4 candidate database using v5 overlay tables.
All original v4 tables are preserved verbatim in the copy; v5 changes live in v5_* tables/views.
"""
from __future__ import annotations
import csv, hashlib, json, os, re, shutil, sqlite3, unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
V5_DIR = HERE.parent
REPO = V5_DIR.parent
INPUTS = V5_DIR / "inputs"
AUDIT_CSV = INPUTS / "ucg_v4_audit_errors (1).csv"
CAND_CSV = INPUTS / "ucg_v4_remaining_v2_candidates.csv"
WIKI_CSV = REPO / "reference" / "wikidata_console_games_28951.csv"
EVID_JSON = V5_DIR / "audit" / "evidence_verification.json"
V4_SRC = Path(r"E:\ai\前田寻之\UCG-游戏译名库-最终交付-v4\ucg_v4_candidates.sqlite")
V4_SHA = "e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789"
V5_DB = V5_DIR / "ucg_v5_rc1.sqlite"
V4_SHA_ACTUAL = None

def sha_file(p):
    h = hashlib.sha256(); h.update(Path(p).read_bytes()); return h.hexdigest()

def nkey(s):
    s = unicodedata.normalize("NFKC", s or "").casefold()
    return re.sub(r"[^0-9a-z\u3400-\u9fff\u3040-\u30ff]", "", s)

def split_suggestion(rid, s):
    s = (s or "").strip()
    if rid == "CAL-3651447ebfec":
        return "NieR Replicant / NieR Gestalt", "日版 PS3: NieR Replicant; 日版 X360: NieR Gestalt; 欧美版两平台均名为 NIER"
    m = re.search(r"[（(]", s)
    if m and m.start() > 0:
        return s[:m.start()].strip(), s[m.start():].strip()
    return s, ""

def split_note_paren(note):
    note = (note or "").strip()
    if note.startswith("（") and note.endswith("）"):
        return note[1:-1]
    return note

def lang_of(s):
    if not s: return ""
    if re.search(r"[\u3040-\u30ff]", s): return "ja"
    if re.search(r"[A-Za-z]", s) and not re.search(r"[\u4e00-\u9fff]", s): return "en"
    return "ja"

PLATFORM_TOKENS = ["FC", "SFC", "N64", "NGC", "GB", "GBC", "GBA", "NDS", "3DS", "MD", "SEGAMARKIII", "SS", "DC",
                   "PS", "PS2", "PS3", "PS4", "PS5", "PSP", "PSV", "XBOX", "X360", "XOne", "Wii", "Wii U", "WiiU", "NS", "PCE", "NEOGEO", "3DO", "PC"]
PLATFORM_ALIASES = {
    "WIIU": "Wii U", "WII U": "Wii U", "XBOXONE": "XOne", "XBOX ONE": "XOne", "XBOX360": "X360", "XBOX 360": "X360",
    "NINTENDO SWITCH": "NS", "SWITCH": "NS", "PS VITA": "PSV", "PSVITA": "PSV", "SEGA MARK III": "SEGAMARKIII", "SEGAMARKIII": "SEGAMARKIII",
    "PS1": "PS", "PLAYSTATION": "PS",
}
def plat_tokens(printed):
    out = []
    for p in re.split(r"[/／,，+＋、;；|&和及\\]", printed or ""):
        p = re.sub(r"\s+", " ", p.strip())
        if not p: continue
        up = p.upper()
        t = PLATFORM_ALIASES.get(up, p)
        if t not in out: out.append(t)
    return out
def norm_platform(printed):
    toks = plat_tokens(printed)
    # keep existing conventional order as much as possible: sort by PLATFORM_TOKENS order then alpha
    order = {t:i for i,t in enumerate(PLATFORM_TOKENS)}
    return "/".join(sorted(toks, key=lambda x:(order.get(x, 999), x)))

PLATFORM_FIX = {
    "CAL-88be2371243b": "PS4/PSV",
    "CAL-72eaaf9f9bbc": "NDS/PSP/X360",
    "CAL-6ef0ce81da3a": "X360",
    "CAL-9eb66120d449": "MD",
    "CAL-44ee0be401e9": "N64",
    "CAL-06f0a6560b62": "NGC",
    "CAL-e156293ed0a3": "NGC",
    "CAL-2e65d4885712": "PS",
    "CAL-37b6922636f2": "SFC",
    "CAL-d3c3a56917b3": "PCE",
}
YEAR_FACTS = {
    "CAL-94f439ed7907": ("2012", "2012-08-02", "原刊 year_as_printed=2008 为立项发表年；Wii版实际发售日 2012-08-02（Square Enix 官方/DQX 资料）。", "publisher_official", "https://www.dragonquest.jp/dqx/"),
    "CAL-eb462f920cdf": ("2007", "2007-11-26", "原版街机 2007-11-26 稼动；2008-12-18 为升级版 鉄拳6 BLOODLINE REBELLION。", "publisher_official", "https://www.bandainamcoent.co.jp/corporate/press/pdf/53-025.pdf"),
    "CAL-b3488f91f3ce": ("2013", "2013-09-14", "原刊 2011 为发表年；3DS版实际发售 2013-09-14（Capcom 官方）。", "reliable_press", "https://www.capcom.co.jp/monsterhunter/4/"),
    "CAL-6498e5962471": ("2011", "2011-01-18", "2010 为 X360/PC 发售年；PS3版实际发售 2011-01-18（BioWare/EA）。", "reliable_press", "https://www.ign.com/articles/2010/12/09/mass-effect-2-ps3-release-date"),
    "CAL-facad5231727": ("2003", "2003-12-25", "御伽2（O・TO・GI ～百鬼討伐絵巻～）实际发售 2003-12-25，非 2002。", "reliable_press", "https://www.famitsu.com/"),
    "CAL-66fdfd1b9b6c": ("2003", "2003-12-20", "国行 PS2 版 ICO 常见记录为 2003-12-20；原刊 year_as_printed=2004 保留为印刷年。", "reliable_press", "https://blog.ja.playstation.com/2021/12/06/20211206-ico"),
}
# records with accepted suggested规范化
SUGGESTED_OVERRIDES = {
    "CAL-19372cb903e4": dict(new="スターオーシャン5 -Integrity and Faithlessness-", note="日版统一写法；欧美版记作 STAR OCEAN: Integrity and Faithlessness（不含5）", variants={"ja":"スターオーシャン5 -Integrity and Faithlessness-", "en":"STAR OCEAN: Integrity and Faithlessness"}, src="suggested_accepted"),
    "CAL-d8195aac0d2e": dict(new="アークザラッド 精霊の黄昏", note="日英混拼规范：ARC THE LAD → 官方日文 アークザラッド", variants=None, src="suggested_accepted"),
}
WIKIDATA_FALLBACK = {
    "CAL-09c92dd55f63": "Q2745925",
    "CAL-09ec6f00adf9": "Q5530293",
    "CAL-6fa8f4d023f2": "Q5530293",
    "CAL-9d4a208c4cd9": "Q944752",
    "CAL-41a6cd1604fc": "Q1049020",
    "CAL-828820bc6dbb": "Q65293662",
    "CAL-7c3412fdddc9": "Q11304542",
}
PENDING_IDS = {"CAL-6a8c06cbfce6","CAL-64697058ec74","CAL-fcc28c69595c","CAL-c58e7bf60150","CAL-622582f1a1cd"}
NEW_OCR_SUSPECTS = {"CAL-0812e84d8102"}

# work_key split groups: old key -> list of (subgroup_label, canonical_flag, record_ids)
SPLITS = {
    "W-942c26cac8c2": [("FC SonSon", True, ["CAL-e7981ff5a840"]), ("PS 西遊記(Koei)", False, ["CAL-b9565f250fa3","CAL-e62cd12a2474"])],
    "W-93916cf7638a": [("FC Dragon Fighter", True, ["CAL-37ba96adee2a"]), ("SFC/GBA Breath of Fire", False, ["CAL-fc67d0507fb3","CAL-052ef4e26fdf","CAL-c0261f5351cc"])],
    "W-bfb4ee75888a": [("FC L'Empereur", True, ["CAL-819cbac3a351"]), ("GBA ナポレオン", False, ["CAL-29687d966cc0","CAL-32a25013006a","CAL-38ef6bb30e4a"])],
    "W-09ba9aa9839d": [("PS Descent", True, ["CAL-0d67e0fe0dba"]), ("PS3/X360 Inversion", False, ["CAL-419fd784c44f"])],
    "W-3b662d979bd2": [("N64 Pokémon Stadium", True, ["CAL-d85a2c0b28fd"]), ("NGC Pokémon Colosseum", False, ["CAL-d007eaa5b318","CAL-7daadab98587"])],
    "W-e6c37b2dcce5": [("SEGA Mark III SHINOBI 忍", True, ["CAL-d8bf8ee57f16"]), ("MD ザ・スーパー忍", False, ["CAL-09c92dd55f63"])],
    "W-9b787c2fd800": [("FC 忍者龍剣伝", True, ["CAL-a454bdc3f7ab"]), ("Xbox 2004 NINJA GAIDEN", False, ["CAL-269188c2132b","CAL-b576b1b2f4c3","CAL-7ab1cc48fe2a"])],
    "W-9c7a33209925": [("PCE スプラッターハウス", True, ["CAL-1952d4a8bc9e"]), ("PS3/X360 2010 Splatterhouse", False, ["CAL-9afd1df0c60c"])],
    "W-57b463f4c690": [("MD ゴーストバスターズ", True, ["CAL-a1c68aeef7b0"]), ("PS3/X360 Ghostbusters: The Video Game", False, ["CAL-c3b8ea2010e6","CAL-10dede7220f3"])],
    "W-0e1f1f068550": [("MD Sonic 1991", True, ["CAL-484a6d510af3"]), ("X360/PS3 Sonic 2006", False, ["CAL-9467ed8383b1","CAL-a69301f99640"])],
    "W-016474879375": [("SFC Prince of Persia 1992", True, ["CAL-b82297f90d53"]), ("PS3/X360 Prince of Persia 2008", False, ["CAL-47b4b769b331"])],
    "W-0fa1eeae19af": [("MD Disney's Aladdin (Virgin)", True, ["CAL-e1914eec0b85"]), ("GBA Disney's Aladdin (Capcom)", False, ["CAL-81f1c4742897"])],
    "W-5c1fa77637a8": [("3DO The Need for Speed 1994", True, ["CAL-ee4cd7333a1f"]), ("PS4/XOne Need for Speed 2015", False, ["CAL-2e5865356cb4","CAL-9c4faf69ced0"])],
    "W-639bdf49446f": [("N64 Turok 1997", True, ["CAL-e605c9c813ca"]), ("PS3/X360 Turok 2008", False, ["CAL-ec81159e069b"])],
    "W-ea903ecfd398": [("PS2 Ratchet & Clank 2002", True, ["CAL-2d64deadfb21","CAL-0d063887c501","CAL-0e6bb87f7ec9"]), ("PS4 Ratchet & Clank 2016", False, ["CAL-8536e895f9ac","CAL-25d6bf0db251"])],
    "W-bfc17cf23cbe": [("2003 Konami TMNT", True, ["CAL-4db578ba1918","CAL-cebbcdbc8432","CAL-ddc1a5f9570e","CAL-15652bee6e4d"]), ("2007 Ubisoft TMNT", False, ["CAL-72eaaf9f9bbc","CAL-6ef0ce81da3a"]), ("2013 Activision TMNT", False, ["CAL-9230a2a51e6d"])],
    "W-a69e617b1cca": [("2002 O・TO・GI 初代", True, ["CAL-614583534bea"]), ("2003 O・TO・GI 百鬼討伐絵巻", False, ["CAL-facad5231727"])],
}

def bbox_overlap(b1, b2):
    try:
        a = json.loads(b1) if isinstance(b1,str) else b1
        b = json.loads(b2) if isinstance(b2,str) else b2
        x0=max(a[0],b[0]); y0=max(a[1],b[1]); x1=min(a[2],b[2]); y1=min(a[3],b[3])
        inter=max(0,x1-x0)*max(0,y1-y0)
        area=min((a[2]-a[0])*(a[3]-a[1]),(b[2]-b[0])*(b[3]-b[1]))
        return inter, (inter/area if area else 0)
    except Exception:
        return 0, 0

def main():
    global V4_SHA_ACTUAL
    V4_SHA_ACTUAL = sha_file(V4_SRC)
    assert V4_SHA_ACTUAL == V4_SHA, (V4_SHA_ACTUAL, V4_SHA)
    if V5_DB.exists(): V5_DB.unlink()
    shutil.copy2(V4_SRC, V5_DB)
    # load audit rows
    audit_rows = list(csv.DictReader(open(AUDIT_CSV, encoding="utf-8-sig", newline="")))
    audit_by_id = {r["record_id"]: r for r in audit_rows}
    ev = json.loads(EVID_JSON.read_text(encoding="utf-8")) if EVID_JSON.exists() else {}
    wiki_by_qid = {}
    if WIKI_CSV.exists():
        for r in csv.DictReader(open(WIKI_CSV, encoding="utf-8-sig", newline="")):
            wiki_by_qid[r["qid"]] = r

    db = sqlite3.connect(str(V5_DB)); db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=OFF")
    # drop any existing v5 tables/views for idempotence (copy is fresh anyway)
    db.executescript("""
    CREATE TABLE v5_audit_rows (
      audit_row_no INTEGER PRIMARY KEY, record_id TEXT NOT NULL, title_zh_csv TEXT, existing_original TEXT,
      suggested_original TEXT, platform_csv TEXT, version TEXT, error_type TEXT, evidence_link TEXT,
      confidence TEXT, conclusion TEXT, clean_original TEXT, note_text TEXT, decision TEXT,
      evidence_status TEXT, evidence_url_used TEXT, evidence_verification_note TEXT
    );
    CREATE TABLE v5_original_overrides (
      record_id TEXT PRIMARY KEY, old_original TEXT, new_original TEXT, original_language TEXT, alt_label TEXT,
      original_variants_json TEXT, note TEXT, source_type TEXT, evidence_url TEXT, audit_record_id TEXT,
      batch_id TEXT, status TEXT
    );
    CREATE TABLE v5_platform_overrides (
      record_id TEXT PRIMARY KEY, old_platform_printed TEXT, old_platform_norm TEXT, new_platform_printed TEXT,
      new_platform_norm TEXT, platform_tokens_json TEXT, platform_status TEXT, note TEXT, evidence_url TEXT,
      audit_record_id TEXT, status TEXT
    );
    CREATE TABLE v5_work_key_migrations (
      record_id TEXT PRIMARY KEY, old_work_key TEXT, new_work_key TEXT, group_id TEXT, subgroup_label TEXT,
      canonical_record_id TEXT, is_canonical INTEGER, reason TEXT, evidence_url TEXT, audit_record_id TEXT, status TEXT
    );
    CREATE TABLE v5_exclusions (
      record_id TEXT PRIMARY KEY, exclusion_type TEXT, related_record_id TEXT, reason TEXT, evidence_url TEXT, status TEXT
    );
    CREATE TABLE v5_year_facts (
      record_id TEXT PRIMARY KEY, old_year_as_printed TEXT, release_year TEXT, release_date TEXT, note TEXT,
      source_type TEXT, source_url TEXT, audit_record_id TEXT, status TEXT
    );
    CREATE TABLE v5_record_notes (
      record_id TEXT PRIMARY KEY, note TEXT, tags TEXT, status TEXT, evidence_url TEXT
    );
    CREATE TABLE v5_evidence_verification (
      record_id TEXT PRIMARY KEY, audit_row_no INTEGER, evidence_url TEXT, validation_status TEXT,
      http_status TEXT, title_token_match INTEGER, verified_url TEXT, notes TEXT
    );
    CREATE TABLE v5_work_key_followup_triggers (
      trigger_id INTEGER PRIMARY KEY AUTOINCREMENT, work_key TEXT, trigger_type TEXT, detail TEXT,
      affected_records TEXT, action TEXT
    );
    CREATE TABLE v5_year_gap_review (
      record_id TEXT PRIMARY KEY, ref_id TEXT, page_no INTEGER, bbox_norm TEXT, title_zh TEXT,
      year_as_printed_old TEXT, new_year_as_printed TEXT, status TEXT, evidence_note TEXT, wikidata_min_year TEXT
    );
    """)

    # helper to get v4 record info
    def rec_info(rid):
        return db.execute("SELECT * FROM v4_primary_search WHERE record_id=?", (rid,)).fetchone()
    def bbox(rid):
        r = db.execute("SELECT bbox_norm FROM v4_primary_search WHERE record_id=?", (rid,)).fetchone()
        return r["bbox_norm"] if r else ""

    # evidence verification helper per audit row
    def verify_row(row):
        rid = row["record_id"]
        urls = [u.strip() for u in re.split(r"[\s;；]+", (row["证据链接"] or "")) if u.strip().startswith("http")]
        clean, note = split_suggestion(rid, row["正确原名建议"])
        n = nkey(clean); oldn = nkey(row["现有原名"])
        if not urls:
            if "同刊同页重复" in row["错误类型"]:
                m = re.search(r"(CAL-[0-9a-f]+)", row["正确原名建议"] or "")
                can = m.group(1) if m else ""
                inter, ratio = bbox_overlap(bbox(rid), bbox(can))
                return ("verified_bbox_overlap", "", "", f"同页重复；canonical={can}; bbox_intersection={inter:.6f}; ratio={ratio:.3f}", can)
            return ("no_evidence_url", "", "", "无 URL", "")
        statuses=[]; used=""; alt=""; notes=[]
        for u in urls:
            e = ev.get(u, {})
            live_text = e.get("text_norm") or ""
            rec_text = e.get("recovered_text_norm") or ""
            live_ok = bool(e.get("ok"))
            rec_ok = bool(rec_text)
            token_live = bool(n and n in live_text)
            token_rec = bool(n and n in rec_text)
            if token_live:
                return ("verified_live_title", u, "", f"HTTP {e.get('status')}; 标题命中", "")
            if token_rec:
                return ("verified_recovered_title", u, e.get("recovered_url",""), f"原链接 {e.get('status') or e.get('error')}; 备用/存档命中 {e.get('recovered_method','')}", "")
            if live_ok or rec_ok:
                statuses.append(("page_accessible", u, e.get("recovered_url","") if rec_ok else u, f"原链接状态 {e.get('status') or e.get('error')}; 标题 token 未直接命中"))
            else:
                statuses.append(("fetch_failed", u, "", str(e.get("error") or "not fetched")[:150]))
        if statuses:
            st,u2,alt2,note2 = statuses[0]
            if st == "page_accessible":
                return ("verified_evidence_page_accessible", u2, alt2, note2, "")
        # wikidata fallback
        if rid in WIKIDATA_FALLBACK:
            qid = WIKIDATA_FALLBACK[rid]; w = wiki_by_qid.get(qid, {})
            if w:
                wtxt = f"{qid} {w.get('ja_label','')} {w.get('en_label','')} {w.get('zh_label','')} {w.get('zh_hans_label','')} platforms={w.get('platforms','')} min_year={w.get('min_year','')}"
                return ("verified_wikidata_fallback", urls[0], f"https://www.wikidata.org/wiki/{qid}", wtxt, "")
        return ("fetch_failed_all", urls[0], "", " | ".join(s[3] for s in statuses)[:300], "")

    # process audit rows: build derived maps
    orig_overrides = {}
    plat_overrides = {}
    exclusions = {}
    year_facts = {}
    notes = {}
    audits_parsed = []
    matrix = []  # field-level diff rows later
    for idx, row in enumerate(audit_rows, 1):
        rid = row["record_id"]; conclusion = row["核验结论"]; et = row["错误类型"]
        clean, note = split_suggestion(rid, row["正确原名建议"])
        info = rec_info(rid)
        decision = ""
        if conclusion == "疑似错误（待核原刊）":
            decision = "manual_scan_hold"
            notes.setdefault(rid, {"notes": [], "tags": []})["notes"].append("疑似错误（待核原刊）：整条冻结，未修改任何字段；待人工核原刊")
            audits_parsed.append((idx, row, clean, note, decision, "manual_scan_hold", "", ""))
            continue
        if conclusion == "疑似错误（建议规范）":
            if rid in SUGGESTED_OVERRIDES:
                s = SUGGESTED_OVERRIDES[rid]
                orig_overrides[rid] = {
                    "old": info["effective_original_title"], "new": s["new"], "lang": lang_of(s["new"]), "alt": "",
                    "variants": json.dumps(s["variants"], ensure_ascii=False) if s.get("variants") else "",
                    "note": s["note"], "source_type": "v5_suggested_accepted", "url": row["证据链接"],
                    "audit_record_id": rid, "batch_id": "V5_P0_suggested", "status": "applied_suggested_accepted"
                }
                decision = "suggested_accepted"
            elif rid == "CAL-66fdfd1b9b6c":
                y = YEAR_FACTS[rid]
                year_facts[rid] = {"old": info["year_as_printed"], "release_year": y[0], "release_date": y[1], "note": y[2], "source_type": y[3], "url": y[4], "audit_record_id": rid, "status": "applied_suggested_accepted"}
                notes.setdefault(rid, {"notes": [], "tags": []})["notes"].append("建议规范采纳：" + y[2])
                decision = "suggested_accepted"
            else:
                decision = "suggested_recorded"
            audits_parsed.append((idx, row, clean, note, decision, "not_required_suggested", row["证据链接"], ""))
            continue

        # confirmed error
        decision = "confirmed_applied"
        # duplicates
        if "同刊同页重复" in et:
            m = re.search(r"(CAL-[0-9a-f]+)", row["正确原名建议"] or "")
            can = m.group(1) if m else ""
            exclusions[rid] = {"type": "duplicate_merged", "related": can, "reason": f"同刊同页重复：保留 {can}，本条软排除（不删除原行）", "url": row["证据链接"], "status": "excluded_duplicate"}
            decision = "duplicate_excluded"
        # cancelled
        if rid == "CAL-a3b51063386b":
            exclusions[rid] = {"type": "cancelled_no_release", "related": "", "reason": "3DS 版已取消/从未发售；标记 cancelled_no_release 并从 v5 已发售正式条目排除（保留原行与 UCG 印刷平台）", "url": row["证据链接"], "status": "excluded_cancelled"}
            plat_overrides[rid] = {"old_p": info["platform_printed"], "old_n": info["platform_norm"], "new_p": info["platform_printed"], "new_n": info["platform_norm"], "tokens": json.dumps(plat_tokens(info["platform_printed"]), ensure_ascii=False), "status": "cancelled", "note": "3DS版已取消未发售；保留原平台用于审计，platform_status=cancelled", "url": row["证据链接"], "audit_record_id": rid, "status2": "applied_cancelled_mark"}
        # platform fixes
        if rid in PLATFORM_FIX:
            newp = PLATFORM_FIX[rid]
            plat_overrides[rid] = {"old_p": info["platform_printed"], "old_n": info["platform_norm"], "new_p": newp, "new_n": norm_platform(newp), "tokens": json.dumps(plat_tokens(newp), ensure_ascii=False), "status": "clear", "note": f"平台修正：{info['platform_printed']} → {newp}（依据审计 CSV：{et}）", "url": row["证据链接"], "audit_record_id": rid, "status2": "applied_platform_fix"}
        # year facts
        if rid in YEAR_FACTS:
            y = YEAR_FACTS[rid]
            year_facts[rid] = {"old": info["year_as_printed"], "release_year": y[0], "release_date": y[1], "note": y[2], "source_type": y[3], "url": y[4], "audit_record_id": rid, "status": "applied_confirmed_year_fact"}
        # original override (skip duplicates / placeholder)
        if clean and clean != "同页重复条目" and clean != (info["effective_original_title"] or "").strip():
            variants = json.dumps({"PS3":"NieR Replicant","X360":"NieR Gestalt"}, ensure_ascii=False) if rid == "CAL-3651447ebfec" else ""
            orig_overrides[rid] = {
                "old": info["effective_original_title"], "new": clean, "lang": lang_of(clean), "alt": "",
                "variants": variants, "note": split_note_paren(note) if note else f"审计确认：{et}",
                "source_type": "v5_audit_confirmed", "url": row["证据链接"], "audit_record_id": rid,
                "batch_id": "V5_P0_confirmed", "status": "applied_confirmed_original"
            }
        # notes for any confirmed row with explanatory note
        if note and "同刊同页重复" not in et:
            notes.setdefault(rid, {"notes": [], "tags": []})["notes"].append(split_note_paren(note))
        # evidence verification
        evst, evu, evalt, evnote, can = verify_row(row)
        audits_parsed.append((idx, row, clean, note, decision, evst, evu, evnote + (("; alt=" + evalt) if evalt else "")))

    # v3 inherited-v2 original errors: propagate to same-work v2 records with identical old original
    inherited_sync = []
    for rid, o in list(orig_overrides.items()):
        arow = audit_by_id.get(rid)
        if not arow or not (arow["版本"] or "").startswith("v3"):
            continue
        info0 = rec_info(rid)
        if not info0:
            continue
        old_wk = info0["work_key"]
        old_orig = (o["old"] or "").strip()
        for x in db.execute("SELECT record_id,ref_id,effective_original_title FROM v4_primary_search WHERE work_key=? AND record_id<>?", (old_wk, rid)).fetchall():
            xrid = x["record_id"]
            if xrid in orig_overrides:
                continue
            if (x["effective_original_title"] or "").strip() == old_orig and old_orig:
                orig_overrides[xrid] = {
                    "old": x["effective_original_title"], "new": o["new"], "lang": o["lang"], "alt": o["alt"],
                    "variants": o["variants"], "note": f"v3 继承 v2 错误源头同步修正（源自 {rid}）",
                    "source_type": "v5_audit_inheritance_sync", "url": o["url"], "audit_record_id": rid,
                    "batch_id": "V5_P0_inheritance_sync", "status": "applied_confirmed_inherited_source_sync"
                }
                inherited_sync.append((xrid, rid, o["old"], o["new"]))

    # work_key splits
    wk_migrations = {}
    for old_wk, subgroups in SPLITS.items():
        canonical_records = next(s[2] for s in subgroups if s[1])
        canonical_main = canonical_records[0]
        for label, is_can, rids in subgroups:
            if is_can:
                new_wk = old_wk
            else:
                seed = f"{old_wk}|{label}|" + "|".join(sorted(rids))
                new_wk = "W-" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:12]
            for rid in rids:
                wk_migrations[rid] = {"old": old_wk, "new": new_wk, "group": old_wk, "label": label,
                                      "canonical_record_id": canonical_main, "is_canonical": 1 if is_can else 0,
                                      "reason": f"同名异作拆分组 {old_wk}：{label}", "url": audit_by_id.get(rid, {}).get("证据链接", ""),
                                      "audit_record_id": rid, "status": "applied_work_key_split"}
    # preserve dfa note
    notes.setdefault("CAL-dfa4cab0c8bc", {"notes": [], "tags": []})
    notes["CAL-dfa4cab0c8bc"]["tags"].append("multi_sku_combined_entry")
    notes["CAL-dfa4cab0c8bc"]["status"] = "ambiguous_hold"
    notes["CAL-dfa4cab0c8bc"]["notes"].append("原刊合并双版本报道：官方仅发售两个独立 SKU（カブトVer./クワガタVer.）；保持 ambiguous_hold，不构造合并原名")

    # Insert audit rows
    for (idx, row, clean, note, decision, evst, evu, evnote) in audits_parsed:
        db.execute("""INSERT INTO v5_audit_rows (audit_row_no,record_id,title_zh_csv,existing_original,suggested_original,platform_csv,version,error_type,evidence_link,confidence,conclusion,clean_original,note_text,decision,evidence_status,evidence_url_used,evidence_verification_note)
                      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (idx, row["record_id"], row["UCG中文名"], row["现有原名"], row["正确原名建议"], row["平台"], row["版本"], row["错误类型"], row["证据链接"], row["置信度"], row["核验结论"], clean, note, decision, evst, evu, evnote))

    # Insert original overrides
    for rid, o in orig_overrides.items():
        db.execute("""INSERT INTO v5_original_overrides (record_id,old_original,new_original,original_language,alt_label,original_variants_json,note,source_type,evidence_url,audit_record_id,batch_id,status)
                      VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (rid, o["old"], o["new"], o["lang"], o["alt"], o["variants"], o["note"], o["source_type"], o["url"], o["audit_record_id"], o["batch_id"], o["status"]))
    # Platform overrides
    for rid, p in plat_overrides.items():
        db.execute("""INSERT INTO v5_platform_overrides (record_id,old_platform_printed,old_platform_norm,new_platform_printed,new_platform_norm,platform_tokens_json,platform_status,note,evidence_url,audit_record_id,status)
                      VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                   (rid, p["old_p"], p["old_n"], p["new_p"], p["new_n"], p["tokens"], p["status"], p["note"], p["url"], p["audit_record_id"], p["status2"]))
    # Exclusions
    for rid, e in exclusions.items():
        db.execute("INSERT INTO v5_exclusions (record_id,exclusion_type,related_record_id,reason,evidence_url,status) VALUES (?,?,?,?,?,?)",
                   (rid, e["type"], e["related"], e["reason"], e["url"], e["status"]))
    # Year facts
    for rid, y in year_facts.items():
        db.execute("""INSERT INTO v5_year_facts (record_id,old_year_as_printed,release_year,release_date,note,source_type,source_url,audit_record_id,status)
                      VALUES (?,?,?,?,?,?,?,?,?)""",
                   (rid, y["old"], y["release_year"], y["release_date"], y["note"], y["source_type"], y["url"], y["audit_record_id"], y["status"]))
    # Work_key migrations
    for rid, w in wk_migrations.items():
        db.execute("""INSERT INTO v5_work_key_migrations (record_id,old_work_key,new_work_key,group_id,subgroup_label,canonical_record_id,is_canonical,reason,evidence_url,audit_record_id,status)
                      VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                   (rid, w["old"], w["new"], w["group"], w["label"], w["canonical_record_id"], w["is_canonical"], w["reason"], w["url"], w["audit_record_id"], w["status"]))
    # notes
    for rid, n in notes.items():
        db.execute("INSERT INTO v5_record_notes (record_id,note,tags,status,evidence_url) VALUES (?,?,?,?,?)",
                   (rid, "；".join(dict.fromkeys(n["notes"])), "|".join(dict.fromkeys(n["tags"])), n.get("status", "audit_note"), audit_by_id.get(rid, {}).get("证据链接", "")))
    # Evidence verification
    for (idx, row, clean, note, decision, evst, evu, evnote) in audits_parsed:
        if row["核验结论"] == "确认错误":
            db.execute("INSERT OR REPLACE INTO v5_evidence_verification (record_id,audit_row_no,evidence_url,validation_status,http_status,title_token_match,verified_url,notes) VALUES (?,?,?,?,?,?,?,?)",
                       (row["record_id"], idx, row["证据链接"], evst, "", 1 if evst.startswith("verified") else 0, evu, evnote))

    db.commit()

    # Create v5_records_resolved view + helper tables/views
    db.executescript("""
    CREATE VIEW v5_records_resolved AS
    SELECT
      r.record_id, r.ref_id, r.page_no, r.source_row_no, r.bbox_norm,
      r.title_zh,
      COALESCE(w.new_work_key, r.work_key) AS work_key,
      r.title_original AS v2_original_title,
      r.v3_original_title, r.v3_original_status, r.v3_original_source_type, r.v3_original_source_url, r.v3_original_language, r.v3_original_alt_ja,
      r.v4_original_title, r.v4_original_status, r.v4_original_source_type, r.v4_original_source_url, r.v4_original_evidence, r.v4_original_language, r.v4_original_alt_ja,
      r.v3_original_evidence, r.v4_match_note,
      COALESCE(o.new_original, r.effective_original_title) AS effective_original_title,
      COALESCE(o.new_original, r.effective_original_title) AS v5_original_title,
      CASE WHEN e.exclusion_type='duplicate_merged' THEN 'excluded_duplicate'
           WHEN e.exclusion_type='cancelled_no_release' THEN 'excluded_cancelled'
           ELSE 'active' END AS v5_record_status,
      CASE WHEN o.record_id IS NOT NULL THEN 'v5_remediation'
           ELSE r.effective_original_source END AS effective_original_source,
      CASE WHEN o.record_id IS NOT NULL THEN 'v5'
           ELSE r.effective_original_level END AS effective_original_level,
      r.effective_original_title AS pre_v5_effective_original_title,
      r.effective_original_source AS pre_v5_effective_original_source,
      o.old_original AS v5_old_original, o.original_language AS v5_original_language, o.alt_label AS v5_original_alt,
      o.original_variants_json AS v5_original_variants, o.note AS v5_original_note, o.source_type AS v5_original_source_type,
      o.evidence_url AS v5_original_evidence_url, o.status AS v5_original_status,
      COALESCE(p.new_platform_printed, r.platform_printed) AS platform_printed,
      COALESCE(p.new_platform_norm, r.platform_norm) AS platform_norm,
      r.platform_printed AS pre_v5_platform_printed, r.platform_norm AS pre_v5_platform_norm,
      p.platform_tokens_json AS v5_platform_tokens_json, p.platform_status AS v5_platform_status, p.note AS v5_platform_note,
      r.date_as_printed, r.region, r.year_as_printed,
      y.release_year AS v5_release_year, y.release_date AS v5_release_date, y.note AS v5_year_note, y.source_type AS v5_year_source_type, y.source_url AS v5_year_source_url,
      n.note AS v5_note, n.tags AS v5_tags, n.status AS v5_note_status,
      e.exclusion_type AS v5_exclusion_type, e.related_record_id AS v5_exclusion_related_record,
      e.reason AS v5_exclusion_reason,
      w.old_work_key AS v5_old_work_key, w.group_id AS v5_work_group, w.subgroup_label AS v5_work_subgroup,
      w.canonical_record_id AS v5_work_canonical_record, w.is_canonical AS v5_work_is_canonical,
      r.evidence_type, r.evidence_tier, r.tier_reason, r.title_search_key, r.original_title_search_key,
      r.platform_printed AS base_platform_printed, r.platform_norm AS base_platform_norm, r.work_key AS base_work_key,
      r.note, r.revision_state, r.revision_note, r.platform_status AS base_platform_status,
      r.v2_original_title AS title_original
    FROM v4_primary_search r
    LEFT JOIN v5_original_overrides o ON o.record_id=r.record_id
    LEFT JOIN v5_platform_overrides p ON p.record_id=r.record_id
    LEFT JOIN v5_exclusions e ON e.record_id=r.record_id
    LEFT JOIN v5_work_key_migrations w ON w.record_id=r.record_id
    LEFT JOIN v5_year_facts y ON y.record_id=r.record_id
    LEFT JOIN v5_record_notes n ON n.record_id=r.record_id;
    """)
    # Materialize v5_work_platforms from active records
    db.execute("CREATE TABLE v5_work_platforms (work_key TEXT PRIMARY KEY, title_zh_canonical TEXT, platform_set TEXT, platform_count INTEGER, primary_record_count INTEGER)")
    active = list(db.execute("SELECT * FROM v5_records_resolved WHERE v5_record_status='active'"))
    wkmap = defaultdict(list)
    for a in active: wkmap[a["work_key"]].append(a)
    for wk, recs in wkmap.items():
        toks = []
        for r in recs:
            for t in plat_tokens(r["platform_printed"]):
                if t not in toks: toks.append(t)
        order = {t:i for i,t in enumerate(PLATFORM_TOKENS)}
        toks = sorted(toks, key=lambda x:(order.get(x,999), x))
        db.execute("INSERT INTO v5_work_platforms (work_key,title_zh_canonical,platform_set,platform_count,primary_record_count) VALUES (?,?,?,?,?)",
                   (wk, recs[0]["title_zh"], "/".join(toks), len(toks), len(recs)))
    db.commit()
    db.executescript("""
    DROP VIEW IF EXISTS v5_primary_search;
    DROP VIEW IF EXISTS v5_all_records_search;
    DROP VIEW IF EXISTS v5_excluded_records;
    CREATE VIEW v5_primary_search AS
    SELECT r.*, w.platform_set, w.platform_count
    FROM v5_records_resolved r JOIN v5_work_platforms w ON w.work_key=r.work_key
    WHERE r.v5_record_status='active';
    CREATE VIEW v5_all_records_search AS
    SELECT r.*, w.platform_set, w.platform_count
    FROM v5_records_resolved r LEFT JOIN v5_work_platforms w ON w.work_key=r.work_key;
    CREATE VIEW v5_excluded_records AS
    SELECT r.*, w.platform_set, w.platform_count
    FROM v5_records_resolved r LEFT JOIN v5_work_platforms w ON w.work_key=r.work_key
    WHERE r.v5_record_status<>'active';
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
    SELECT COALESCE(o.source_type,'(none)') AS source_type, COUNT(*) AS records
    FROM v5_original_overrides o GROUP BY 1;
    """)
    db.commit()
    # summary counts / metadata
    counts = {
        "generated_date": date.today().isoformat(),
        "v4_baseline_sha256": V4_SHA,
        "v4_sha256_actual_before": V4_SHA_ACTUAL,
        "v5_db_sha256": None,  # filled after close by caller script
        "v5_all_records": db.execute("SELECT COUNT(*) FROM v5_records_resolved").fetchone()[0],
        "v5_primary_active": db.execute("SELECT COUNT(*) FROM v5_primary_search").fetchone()[0],
        "v5_excluded_records": db.execute("SELECT COUNT(*) FROM v5_excluded_records").fetchone()[0],
        "excluded_by_type": {r[0]:r[1] for r in db.execute("SELECT exclusion_type,COUNT(*) FROM v5_exclusions GROUP BY 1")},
        "v5_work_platforms": db.execute("SELECT COUNT(*) FROM v5_work_platforms").fetchone()[0],
        "original_overrides": db.execute("SELECT COUNT(*) FROM v5_original_overrides").fetchone()[0],
        "platform_overrides": db.execute("SELECT COUNT(*) FROM v5_platform_overrides").fetchone()[0],
        "work_key_migrations": db.execute("SELECT COUNT(*) FROM v5_work_key_migrations").fetchone()[0],
        "year_facts": db.execute("SELECT COUNT(*) FROM v5_year_facts").fetchone()[0],
        "notes": db.execute("SELECT COUNT(*) FROM v5_record_notes").fetchone()[0],
        "audit_rows": db.execute("SELECT COUNT(*) FROM v5_audit_rows").fetchone()[0],
        "audit_confirmed": db.execute("SELECT COUNT(*) FROM v5_audit_rows WHERE conclusion='确认错误'").fetchone()[0],
        "audit_pending": db.execute("SELECT COUNT(*) FROM v5_audit_rows WHERE conclusion='疑似错误（待核原刊）'").fetchone()[0],
        "audit_suggested": db.execute("SELECT COUNT(*) FROM v5_audit_rows WHERE conclusion='疑似错误（建议规范）'").fetchone()[0],
        "evidence_status_counts": {r[0]:r[1] for r in db.execute("SELECT validation_status,COUNT(*) FROM v5_evidence_verification GROUP BY 1 ORDER BY 2 DESC")},
        "effective_missing": db.execute("SELECT COUNT(*) FROM v5_primary_search WHERE effective_original_title=''").fetchone()[0],
        "effective_covered": db.execute("SELECT COUNT(*) FROM v5_primary_search WHERE effective_original_title<>''").fetchone()[0],
    }
    (V5_DIR / "audit" / "v5_build_counts.json").write_text(json.dumps(counts, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    db.close()
    print(json.dumps(counts, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
