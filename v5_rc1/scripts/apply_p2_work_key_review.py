#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P2 work_key aggregation review (469 trigger groups).

Splits 24 confirmed false merges (same Chinese title but different games) into
separate work_keys with deterministic new keys, then re-runs the aggregation
audit and writes v5_work_key_review.csv covering all 469 originally triggered
groups.
"""
import csv, hashlib, json, os, re, sqlite3, subprocess, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
V5_DIR = os.path.dirname(HERE)
DB = os.path.join(V5_DIR, 'ucg_v5_rc1.sqlite')
AUDIT_CSV = os.path.join(V5_DIR, 'v5_work_key_aggregation_audit.csv')
REVIEW_CSV = os.path.join(V5_DIR, 'v5_work_key_review.csv')
MIG_CSV = os.path.join(V5_DIR, 'v5_work_key_migrations.csv')

# old work_key -> {note, subgroups: [(label, is_canonical, [record_ids], evidence_url)]}
SPLITS = {
    'W-e5e39603b286': {
        'note': 'FC 1983 初代 Donkey Kong 与 GB 1994 Donkey Kong（Donkey Kong \'94）为不同作品，Wikidata 分列 Q12384 / Q2564684。',
        'subs': [
            ('FC Donkey Kong (1983)', True, ['CAL-5847d31f26ed'], 'https://www.wikidata.org/wiki/Q12384'),
            ('GB Donkey Kong (1994)', False, ['CAL-f6b2d8a6e068'], 'https://www.wikidata.org/wiki/Q2564684'),
        ]},
    'W-4c213c911d3d': {
        'note': 'FC 1983 Popeye 与 GB 1990 Popeye 为不同作品（Wikidata Q2303119 / Q7229280）。',
        'subs': [
            ('FC Popeye (1983)', True, ['CAL-f80a790e7588'], 'https://www.wikidata.org/wiki/Q2303119'),
            ('GB Popeye (1990)', False, ['CAL-156c5cd44fa7'], 'https://www.wikidata.org/wiki/Q7229280'),
        ]},
    'W-50c7e7ec494b': {
        'note': 'FC 1985《超時空要塞マクロス》与 PS2 2003《超時空要塞マクロス》为不同作品（Wikidata Q2904335 / Q377259）。',
        'subs': [
            ('FC Macross (1985)', True, ['CAL-676dab81fe2e'], 'https://www.wikidata.org/wiki/Q2904335'),
            ('PS2 Macross (2003)', False, ['CAL-666a8322dbd6', 'CAL-68bc6d585c35', 'CAL-d2967e4916be'], 'https://www.wikidata.org/wiki/Q377259'),
        ]},
    'W-6da35a08eea4': {
        'note': 'NDS《エストポリス》(2010) 是《エストポリス伝記II》(Lufia II) 的复刻，不是 SFC《エストポリス伝記》(1993, Lufia I) 本作（Wikidata Q2637335 / Q4043246）。',
        'subs': [
            ('SFC Estpolis Denki (1993)', True, ['CAL-bc3e08eb7eff'], 'https://www.wikidata.org/wiki/Q2637335'),
            ('NDS Estpolis (2010)', False, ['CAL-01bfc1b625b2'], 'https://www.wikidata.org/wiki/Q4043246'),
        ]},
    'W-ef44a439165e': {
        'note': 'PS2《Monster Hunter》(2004) 与 3DS《モンスターハンタークロス》(2015, Monster Hunter Generations) 为不同作品（Wikidata Q1197046 / Q20856979）。',
        'subs': [
            ('PS2 Monster Hunter (2004)', True, ['CAL-5cd1761ce84f', 'CAL-605beff32f69', 'CAL-8fae7c662623'], 'https://www.wikidata.org/wiki/Q1197046'),
            ('3DS Monster Hunter Cross (2015)', False, ['CAL-4680cbc8c37a', 'CAL-f64b9360b050', 'CAL-c4585abb20e1'], 'https://www.wikidata.org/wiki/Q20856979'),
        ]},
    'W-56e955202038': {
        'note': 'PS4《God of War》(2018) 为系列重启新作，与 PS2《God of War》(2005) 为不同作品（Wikidata Q817369 / Q18345138）。',
        'subs': [
            ('PS2 God of War (2005)', True, ['CAL-28933cc7b898', 'CAL-2bebf71c06be', 'CAL-35d14b243cb3', 'CAL-59eb5f0eb20d'], 'https://www.wikidata.org/wiki/Q817369'),
            ('PS4 God of War (2018)', False, ['CAL-f7b2e4acbc7d'], 'https://www.wikidata.org/wiki/Q18345138'),
        ]},
    'W-735f04c5c435': {
        'note': 'X360《Prey》(2006) 与 PC/PS4/XOne《Prey》(2017) 为同名不同作品（Wikidata Q1535818 / Q4047343）。',
        'subs': [
            ('X360 Prey (2006)', True, ['CAL-ab6ddf9dd751'], 'https://www.wikidata.org/wiki/Q1535818'),
            ('PC/PS4/XOne Prey (2017)', False, ['CAL-08185b4afa71'], 'https://www.wikidata.org/wiki/Q4047343'),
        ]},
    'W-869ee31db8e5': {
        'note': 'PS《Medal of Honor》(1999) 与 PS3/X360《Medal of Honor》(2010) 为不同作品（Wikidata Q1069537 / Q850445）。',
        'subs': [
            ('PS Medal of Honor (1999)', True, ['CAL-2692dd3f50e8', 'CAL-3484b62195de'], 'https://www.wikidata.org/wiki/Q1069537'),
            ('PS3/X360 Medal of Honor (2010)', False, ['CAL-b23a5245981e'], 'https://www.wikidata.org/wiki/Q850445'),
        ]},
    'W-896d7ea3eaa1': {
        'note': 'PS《スマッシュコート3》(2000, Smash Court 3) 与 PSP《スマッシュコートテニス3》(2007, Smash Court Tennis 3) 为不同作品（Wikidata Q51485736 / Q2741477）。',
        'subs': [
            ('PS Smash Court 3 (2000)', True, ['CAL-2b1191596804', 'CAL-d171c6b5de4a'], 'https://www.wikidata.org/wiki/Q51485736'),
            ('PSP Smash Court Tennis 3 (2007)', False, ['CAL-58ae3f59e974', 'CAL-e49c35cd5a49', 'CAL-e8a7df338b94'], 'https://www.wikidata.org/wiki/Q2741477'),
        ]},
    'W-63796cb891a8': {
        'note': 'FC《ぷよぷよ》(1991) 与 Wii《ぷよぷよ! Puyopuyo 15th anniversary》(2006/2007) 为不同作品（Wikidata Q11286214 / Q901223）。',
        'subs': [
            ('FC Puyo Puyo (1991)', True, ['CAL-012f43374281'], 'https://www.wikidata.org/wiki/Q11286214'),
            ('Wii Puyo Puyo! 15th (2007)', False, ['CAL-4a3a50b7e514'], 'https://www.wikidata.org/wiki/Q901223'),
        ]},
    'W-ba847494042e': {
        'note': 'SFC《ジョジョの奇妙な冒険》(1993) 与 PS《ジョジョの奇妙な冒険》(1999, Capcom 格斗) 为同名不同作品（Wikidata Q11310582 / Q2757037）。',
        'subs': [
            ('SFC JoJo (1993)', True, ['CAL-436b987e02f9'], 'https://www.wikidata.org/wiki/Q11310582'),
            ('PS JoJo (1999)', False, ['CAL-29a2c8ef853f'], 'https://www.wikidata.org/wiki/Q2757037'),
        ]},
    'W-7f2beccd6111': {
        'note': 'GB《テトリス》(1989)、PSP《テトリス》(2006/2009)、3DS《テトリス》(Tetris: Axis, 2011) 为不同发行作品（Wikidata Q3519191 / Q7706791 / Q7706788）。',
        'subs': [
            ('GB Tetris (1989)', True, ['CAL-9e1ccb3d9436'], 'https://www.wikidata.org/wiki/Q3519191'),
            ('PSP Tetris (2006/2009)', False, ['CAL-95775971a0fa'], 'https://www.wikidata.org/wiki/Q7706791'),
            ('3DS Tetris Axis (2011)', False, ['CAL-1e4ab8385813'], 'https://www.wikidata.org/wiki/Q7706788'),
        ]},
    'W-2fdcc398cc30': {
        'note': 'PS《首都高バトル DRIFT KING》(1999) 与 PSP《首都高バトル》(2005, Street Supremacy) 为不同作品（Wikidata Q60786589 / Q110619251）。',
        'subs': [
            ('PS Shutokou Battle Drift King (1999)', True, ['CAL-4894f3eb1390', 'CAL-7f345dbafa5c'], 'https://www.wikidata.org/wiki/Q60786589'),
            ('PSP Shutokou Battle (2005)', False, ['CAL-73e37f710485', 'CAL-903372d9bc24'], 'https://www.wikidata.org/wiki/Q110619251'),
        ]},
    'W-2da46673e7ba': {
        'note': 'FC《ベスト競馬・ダービースタリオン》(1991) 与 PS《ダービースタリオン》(1997) 是系列不同作品（日文维基“ダービースタリオン”系列列表分列）。',
        'subs': [
            ('FC Derby Stallion (1991)', True, ['CAL-f42beb088174'], 'https://ja.wikipedia.org/wiki/%E3%83%80%E3%83%BC%E3%83%93%E3%83%BC%E3%82%B9%E3%82%BF%E3%83%AA%E3%82%AA%E3%83%B3'),
            ('PS Derby Stallion (1997)', False, ['CAL-39e8ffb453b2'], 'https://ja.wikipedia.org/wiki/%E3%83%80%E3%83%BC%E3%83%93%E3%83%BC%E3%82%B9%E3%82%BF%E3%83%AA%E3%82%AA%E3%83%B3'),
        ]},
    'W-fc5985c27c96': {
        'note': 'FC《三國志》(1988, 初代) 与 GBA《三國志》(2001) 不同：日文维基“三國志IV”明确 GBA 版《三國志》(2001) 以《三國志IV》为 base。',
        'subs': [
            ('FC Sangokushi (1988)', True, ['CAL-a8ecfa056e6b'], 'https://ja.wikipedia.org/wiki/%E4%B8%89%E5%9C%8B%E5%BF%97_(%E3%82%B2%E3%83%BC%E3%83%A0)'),
            ('GBA Sangokushi (2001, based on IV)', False, ['CAL-736d16b2903b', 'CAL-c53cba869f0d'], 'https://ja.wikipedia.org/wiki/%E4%B8%89%E5%9C%8B%E5%BF%97IV'),
        ]},
    'W-7d4b8ec5feb2': {
        'note': 'PS《KING\'S FIELD》(1994, FromSoftware) 与 PS3/PS4/X360/XOne《King\'s Quest》(2015, Sierra 冒险游戏) 是不同游戏，仅中文名同为“国王密令”（Wikidata Q2427005 / Q4042212）。',
        'subs': [
            ("PS King's Field (1994)", True, ['CAL-277e2330c14f'], 'https://www.wikidata.org/wiki/Q2427005'),
            ("PS3/PS4/X360/XOne King's Quest (2015)", False, ['CAL-fea171e796a1'], 'https://www.wikidata.org/wiki/Q4042212'),
        ]},
    'W-05e48cda1c6f': {
        'note': 'PS《Oddworld: Abe\'s Exoddus》(1998) 与 Xbox《Oddworld: Munch\'s Oddysee》(2001) 为不同作品（Wikidata Q2386012 / Q1091127）。',
        'subs': [
            ("PS Oddworld: Abe's Exoddus (1998)", True, ['CAL-4f78cf5ce368'], 'https://www.wikidata.org/wiki/Q2386012'),
            ("Xbox Oddworld: Munch's Oddysee (2001)", False, ['CAL-a8547391f8e8', 'CAL-f69bb647e95a'], 'https://www.wikidata.org/wiki/Q1091127'),
        ]},
    'W-6bba4c01b432': {
        'note': 'NG/SFC《SAMURAI SPIRITS》(1993/1994) 与 NGP《サムライスピリッツ!》(1998) 不同：日文维基“サムライスピリッツ”注明 NGP 版是《サムライスピリッツ 天草降臨》(SSIV) 的 Q 版改编作品，非初代。',
        'subs': [
            ('NG/SFC Samurai Spirits (1993)', True, ['CAL-9cf0acb088a0', 'CAL-2b9fc92a8843'], 'https://www.wikidata.org/wiki/Q1209867'),
            ('NGP Samurai Spirits! (1998)', False, ['CAL-8fee5af93fb9'], 'https://ja.wikipedia.org/wiki/%E3%82%B5%E3%83%A0%E3%83%A9%E3%82%A4%E3%82%B9%E3%83%94%E3%83%AA%E3%83%83%E3%83%84'),
        ]},
    'W-186b5bf96da0': {
        'note': '《Tony Hawk\'s Underground》(2003) 与《Tony Hawk\'s Underground 2》(2004) 为不同作品（Wikidata Q2334495 / Q2378963）。',
        'subs': [
            ("Tony Hawk's Underground (2003)", True, ['CAL-88c47112712b'], 'https://www.wikidata.org/wiki/Q2334495'),
            ("Tony Hawk's Underground 2 (2004)", False, ['CAL-95c3773442c8'], 'https://www.wikidata.org/wiki/Q2378963'),
        ]},
    'W-b869cc234cc2': {
        'note': '《Need for Speed: Underground》(2003) 与 PSP《Need for Speed: Underground Rivals》(2005) 为不同作品（Wikidata Q247210 / Q11790442）。',
        'subs': [
            ('Need for Speed Underground (2003)', True, ['CAL-053f90547133', 'CAL-50482ab7526b', 'CAL-570abb38d592'], 'https://www.wikidata.org/wiki/Q247210'),
            ('PSP Need for Speed Underground Rivals (2005)', False, ['CAL-116d6b9324f1'], 'https://www.wikidata.org/wiki/Q11790442'),
        ]},
    'W-f6664ff7242f': {
        'note': 'PS2《Transformers》(2003/2004, Atari/Melbourne House) 与《Transformers: The Game》(2007, 电影改编) 为不同作品（Wikidata Q3997509 / Q1326987）。',
        'subs': [
            ('PS2 Transformers (2003/2004)', True, ['CAL-2eee3091d2a1', 'CAL-381510ef3d8c', 'CAL-2b5c3a2912b5', 'CAL-8bf31a54c82c', 'CAL-ec082ff80c9f'], 'https://www.wikidata.org/wiki/Q3997509'),
            ('Transformers: The Game (2007)', False, ['CAL-bbdf134ebacb'], 'https://www.wikidata.org/wiki/Q1326987'),
        ]},
    'W-63102767a0e5': {
        'note': 'PS《モンスターファーム2》(1999) 与 GBA《モンスターファームアドバンス2》(2002) 为系列不同作品（Wikidata Q6902804 / Q6902814）。',
        'subs': [
            ('PS Monster Farm 2 (1999)', True, ['CAL-118cc17c03c4', 'CAL-e8c9816ae6ee'], 'https://www.wikidata.org/wiki/Q6902804'),
            ('GBA Monster Farm Advance 2 (2002)', False, ['CAL-ba7e5d9ef3ce'], 'https://www.wikidata.org/wiki/Q6902814'),
        ]},
    'W-e111e199e1a6': {
        'note': 'GBA《ウイ・イレ》(2002, Winning Eleven 系列) 与 X360《WORLD SOCCER WINNING ELEVEN X》(2006, 即 WE10/PES6, Wikidata Q739125) 为不同作品。',
        'subs': [
            ('GBA Winning Eleven (2002)', True, ['CAL-de5fb8ecd7fd'], 'https://ja.wikipedia.org/wiki/%E3%82%A6%E3%82%A4%E3%83%8B%E3%83%B3%E3%82%B0%E3%82%A4%E3%83%AC%E3%83%96%E3%83%B3%E3%82%B7%E3%83%AA%E3%83%BC%E3%82%BA'),
            ('X360 World Soccer Winning Eleven X (2006)', False, ['CAL-2f0a5c242ba5'], 'https://www.wikidata.org/wiki/Q739125'),
        ]},
    'W-f9c25eeb2a30': {
        'note': 'PSP《ナルティメットアクセル3》(2009, Ultimate Ninja Heroes 3) 与 PS3/X360《ナルティメットストーム3》(2013, Ultimate Ninja Storm 3) 为不同作品（Wikidata Q3870464 / Q2074440）。',
        'subs': [
            ('PS3/X360 Naruto Storm 3 (2013)', True, ['CAL-d72bd34253e2'], 'https://www.wikidata.org/wiki/Q2074440'),
            ('PSP Naruto Accel 3 (2009)', False, ['CAL-cfd193405f30'], 'https://www.wikidata.org/wiki/Q3870464'),
        ]},
}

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
        if not p:
            continue
        up = p.upper()
        t = PLATFORM_ALIASES.get(up, p)
        if t not in out:
            out.append(t)
    return out

def rebuild_work_platforms(db):
    wkmap = {}
    for a in db.execute("SELECT * FROM v5_records_resolved WHERE v5_record_status='active'"):
        wkmap.setdefault(a['work_key'], []).append(a)
    db.execute("DELETE FROM v5_work_platforms")
    order = {t: i for i, t in enumerate(PLATFORM_TOKENS)}
    for wk, recs in wkmap.items():
        toks = []
        for r in recs:
            for t in plat_tokens(r['platform_printed']):
                if t not in toks:
                    toks.append(t)
        toks = sorted(toks, key=lambda x: (order.get(x, 999), x))
        db.execute("INSERT INTO v5_work_platforms (work_key,title_zh_canonical,platform_set,platform_count,primary_record_count) VALUES (?,?,?,?,?)",
                   (wk, recs[0]['title_zh'], "/".join(toks), len(toks), len(recs)))
    return len(wkmap)

def classify_keep(trig):
    t = set(trig.split('|'))
    if t == {'chinese_title_variant_original_consistent_info'}:
        return 'keep_chinese_title_variant_original_consistent'
    if t == {'year_span_ge_6_non_port_manual_review'}:
        return 'keep_port_remake_or_series_reissue'
    if t == {'normalized_original_title_inconsistency'}:
        return 'keep_original_title_variant_same_work'
    return 'keep_title_variant_and_port_or_remake'

def main():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    # snapshot original 469 audit rows
    orig = [dict(r) for r in db.execute("SELECT * FROM v5_work_key_aggregation_audit ORDER BY work_key")]
    assert len(orig) == 469, f'expected 469 audit rows, got {len(orig)}'
    existing_groups = {r[0] for r in db.execute("SELECT DISTINCT group_id FROM v5_work_key_migrations")}
    overlap = set(SPLITS) & existing_groups
    assert not overlap, f'already split groups: {overlap}'

    # verify record sets match DB
    for wk, info in SPLITS.items():
        all_rids = [rid for (_l, _c, rids, _u) in info['subs'] for rid in rids]
        db_rids = {r[0] for r in db.execute("SELECT record_id FROM v4_primary_search WHERE work_key=?", (wk,))}
        active_rids = {r[0] for r in db.execute("SELECT record_id FROM v5_all_records_search WHERE work_key=? AND v5_record_status='active'", (wk,))}
        assert set(all_rids) == active_rids == db_rids, (wk, sorted(set(all_rids) ^ active_rids), sorted(db_rids ^ active_rids))

    new_keys = {}
    for wk, info in SPLITS.items():
        canonical_rid = None
        for label, is_can, rids, url in info['subs']:
            if is_can:
                canonical_rid = rids[0]
        assert canonical_rid
        for label, is_can, rids, url in info['subs']:
            if is_can:
                nwk = wk
            else:
                seed = f"{wk}|{label}|" + "|".join(sorted(rids))
                nwk = "W-" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:12]
                new_keys.setdefault(wk, []).append({'label': label, 'new_work_key': nwk, 'records': rids, 'evidence_url': url})
            for rid in rids:
                db.execute("""INSERT OR REPLACE INTO v5_work_key_migrations
                    (record_id,old_work_key,new_work_key,group_id,subgroup_label,canonical_record_id,is_canonical,reason,evidence_url,audit_record_id,status)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (rid, wk, nwk, wk, label, canonical_rid, 1 if is_can else 0,
                     f"同名异作拆分复核 {wk}：{label}；{info['note']}", url, rid, 'applied_work_key_split_p2_review'))
    db.commit()

    nworks = rebuild_work_platforms(db)
    db.commit()

    # re-run aggregation audit script
    subprocess.run([sys.executable, '-B', os.path.join(HERE, 'work_key_aggregation_v5.py')], check=True)
    # reload updated audit
    new_audit = [dict(r) for r in db.execute("SELECT * FROM v5_work_key_aggregation_audit ORDER BY work_key")]
    print('audit rows', len(orig), '->', len(new_audit), 'works', nworks)

    # write review csv for all 469 original groups
    review = []
    for r in orig:
        wk = r['work_key']
        row = {
            'work_key': wk, 'title_zh_samples': r['title_zh_samples'], 'effective_original_samples': r['effective_original_samples'],
            'platform_set': r['platform_set'], 'record_count': r['record_count'], 'year_min': r['year_min'], 'year_max': r['year_max'],
            'trigger_types': r['trigger_types'],
        }
        if wk in SPLITS:
            info = SPLITS[wk]
            row['disposition'] = 'split_false_merge'
            row['kept_records'] = ','.join([rid for (_l, c, rids, _u) in info['subs'] if c for rid in rids])
            row['moved_records'] = ','.join([rid for (_l, c, rids, _u) in info['subs'] if not c for rid in rids])
            row['new_work_keys'] = '; '.join(f"{x['label']}={x['new_work_key']}" for x in new_keys.get(wk, []))
            row['reason'] = info['note']
            row['evidence_url'] = '; '.join(dict.fromkeys([u for (_l, _c, _r, u) in info['subs']]))
        else:
            row['disposition'] = classify_keep(r['trigger_types'])
            row['kept_records'] = r['sample_records']
            row['moved_records'] = ''
            row['new_work_keys'] = ''
            row['reason'] = '逐组复核：同一作品的不同平台移植/重制/复刻、地区版标题或日英文/全半角/拼写变体，非误合并，保留原 work_key。'
            row['evidence_url'] = ''
        review.append(row)
    cols = ['work_key', 'title_zh_samples', 'effective_original_samples', 'platform_set', 'record_count', 'year_min', 'year_max',
            'trigger_types', 'disposition', 'kept_records', 'moved_records', 'new_work_keys', 'reason', 'evidence_url']
    with open(REVIEW_CSV, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(review)

    # export migrations csv
    wks = [dict(r) for r in db.execute("SELECT * FROM v5_work_key_migrations ORDER BY group_id, is_canonical DESC, record_id")]
    with open(MIG_CSV, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(wks[0].keys())); w.writeheader(); w.writerows(wks)

    # counts
    cp = os.path.join(V5_DIR, 'v5-counts.json')
    counts = json.load(open(cp, encoding='utf-8'))
    counts['work_key_migrations'] = {'rows': len(wks), 'groups': len({x['group_id'] for x in wks}),
                                     'changed_rows': sum(1 for x in wks if x['old_work_key'] != x['new_work_key'])}
    counts['work_key_review'] = {'reviewed_groups': len(review), 'split_groups': len(SPLITS),
                                 'split_moved_records': sum(1 for x in wks if x['status'] == 'applied_work_key_split_p2_review' and x['old_work_key'] != x['new_work_key']),
                                 'dispositions': dict(Counter(x['disposition'] for x in review))}
    counts['work_key_aggregation_audit'] = json.load(open(os.path.join(V5_DIR, 'v5_work_key_aggregation_counts.json'), encoding='utf-8'))
    h = hashlib.sha256(); h.update(open(DB, 'rb').read()); counts['v5_db_sha256'] = h.hexdigest()
    open(cp, 'w', encoding='utf-8').write(json.dumps(counts, ensure_ascii=False, indent=2) + '\n')
    bp = os.path.join(V5_DIR, 'audit', 'v5_build_counts.json'); bc = json.load(open(bp, encoding='utf-8'))
    bc['v5_db_sha256'] = counts['v5_db_sha256']; bc['work_key_migrations'] = counts['work_key_migrations']['rows']
    open(bp, 'w', encoding='utf-8').write(json.dumps(bc, ensure_ascii=False, indent=2) + '\n')
    print('splits', len(SPLITS), 'moved', counts['work_key_review']['split_moved_records'], 'migration rows', len(wks))
    print('review dispositions', counts['work_key_review']['dispositions'])
    print('audit counts', counts['work_key_aggregation_audit'])
    print('db sha', counts['v5_db_sha256'])
    db.close()

if __name__ == '__main__':
    main()
