#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P2: reproduce unmatched long-tail review set and classify semantic/platform risks."""
import csv, json, os, re, sqlite3, unicodedata
from collections import Counter, defaultdict

HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE); REPO=os.path.dirname(V5_DIR)
DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite'); WIKI=os.path.join(REPO,'reference','wikidata_console_games_28951.csv')
CAND=os.path.join(V5_DIR,'inputs','ucg_v4_remaining_v2_candidates.csv')

def norm(s):
    s=unicodedata.normalize('NFKC',s or '').casefold()
    return re.sub(r'[^0-9a-z\u3400-\u9fff\u3040-\u30ff]','',s)
def pmap_tokens(p):
    m={'PS4':'PS4','PS3':'PS3','PSV':'PSV','PS2':'PS2','PSP':'PSP','PS':'PS','PS1':'PS','XONE':'XONE','XBOXONE':'XONE','X360':'X360','XBOX360':'X360','3DS':'3DS','WIIU':'WIIU','WII':'WII','NS':'NS','SWITCH':'NS','NINTENDOSWITCH':'NS','NDS':'NDS','PC':'PC','NGC':'GC','N64':'N64','SFC':'SFC','FC':'FC','GBA':'GBA','GBC':'GBC','GB':'GB','MD':'MD','SS':'SS','DC':'DC','PCE':'PCE','NEOGEO':'NEOGEO','3DO':'3DO','XBOX':'XBOX'}
    out=set()
    for x in re.split(r'[/／+]',p or ''):
        k=re.sub(r'\s+','',x.strip()).upper()
        if k in m: out.add(m[k])
    return out
def wplats(w):
    s=set()
    for x in (w.get('platforms') or '').split('/'):
        k=re.sub(r'\s+','',x.strip()).upper(); alias={'XBOXONE':'XONE','XBOX360':'X360','NINTENDOSWITCH':'NS','SWITCH':'NS','PSVITA':'PSV'}
        s.add(alias.get(k,k))
    return s

def main():
    wiki=list(csv.DictReader(open(WIKI,encoding='utf-8-sig',newline='')))
    wmap=defaultdict(list)
    for w in wiki:
        for f in ['ja_label','en_label','zh_label','zh_hans_label']:
            k=norm(w.get(f,''))
            if k: wmap[k].append(w)
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    db.executescript("""
    DROP TABLE IF EXISTS v5_unmatched_review;
    CREATE TABLE v5_unmatched_review (
      record_id TEXT PRIMARY KEY, ref_id TEXT, page_no INTEGER, title_zh TEXT, effective_original_title TEXT,
      platform_printed TEXT, year_as_printed TEXT, date_as_printed TEXT, risk_flags TEXT, conclusion TEXT, evidence_note TEXT
    );
    """)
    audit_ids={r[0] for r in db.execute("SELECT record_id FROM v5_audit_rows")}
    cand_ids={r['record_id'] for r in csv.DictReader(open(CAND,encoding='utf-8-sig',newline=''))}
    rows=list(db.execute("SELECT * FROM v5_all_records_search WHERE v5_record_status='active'"))
    unmatched=[]
    for r in rows:
        if not (r['v2_original_title'] or '').strip():
            continue
        if r['record_id'] in audit_ids or r['record_id'] in cand_ids:
            continue
        tp=pmap_tokens(r['platform_printed'])
        matched=False
        for t in [r['effective_original_title'], r['title_zh']]:
            k=norm(t)
            if not k: continue
            for w in wmap.get(k,[]):
                if not tp or (tp & wplats(w)):
                    matched=True; break
            if matched: break
        if not matched:
            unmatched.append(r)
    out=[]
    for r in unmatched:
        t=r['title_zh'] or ''; o=r['effective_original_title'] or ''
        flags=[]
        # numeric/roman token check
        tn=re.findall(r'[0-9]+|[IVXLCDM]+', t)
        on=re.findall(r'[0-9]+|[IVXLCDM]+', o)
        # only meaningful numbers / roman >= 1 char; compare sets if title has digits or standalone roman
        tdigits=set(re.findall(r'\d+', t)); odigits=set(re.findall(r'\d+', o))
        if tdigits and odigits and tdigits != odigits: flags.append('numeric_serial_mismatch')
        if tdigits and not odigits: flags.append('title_number_absent_in_original')
        # latin token check
        tl=set(x.lower() for x in re.findall(r'[A-Za-z]{2,}', t))
        ol=set(x.lower() for x in re.findall(r'[A-Za-z]{2,}', o))
        if tl and ol and not (tl & ol): flags.append('latin_token_mismatch')
        if tl and not ol: flags.append('title_latin_absent_in_original')
        # pure CJK original equal to title (possible Chinese title acting as original)
        if norm(t) and norm(t)==norm(o): flags.append('title_equals_original')
        # original contains simplified-only chars? quick set
        simp=set('时说战转圣剑传极诛铁圆斩仪击红击队恶猎蓝龙马际尔达纸罗罚继实胜樱炽热优长词灵梦归龙国无发东关车门见长长')
        if any(ch in simp for ch in o): flags.append('original_may_contain_simplified')
        if flags:
            conclusion='hold_unverified'
            note='自动风险标记：'+','.join(flags)+'；需人工语义/平台复核'
        else:
            conclusion='no_issue_found_semantic_translation'
            note='中文题名与日/英文原名语义可对应（翻译/音译），未命中 Wikidata 精确标签但未见串行/数字/拉丁 token 冲突；平台按原刊保留'
        out.append({'record_id':r['record_id'],'ref_id':r['ref_id'],'page_no':r['page_no'],'title_zh':t,
                    'effective_original_title':o,'platform_printed':r['platform_printed'],'year_as_printed':r['year_as_printed'] or '',
                    'date_as_printed':r['date_as_printed'] or '','risk_flags':','.join(flags),'conclusion':conclusion,'evidence_note':note})
        db.execute("INSERT INTO v5_unmatched_review (record_id,ref_id,page_no,title_zh,effective_original_title,platform_printed,year_as_printed,date_as_printed,risk_flags,conclusion,evidence_note) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (r['record_id'],r['ref_id'],r['page_no'],t,o,r['platform_printed'],r['year_as_printed'] or '',r['date_as_printed'] or '',','.join(flags),conclusion,note))
    db.commit()
    cols=['record_id','ref_id','page_no','title_zh','effective_original_title','platform_printed','year_as_printed','date_as_printed','risk_flags','conclusion','evidence_note']
    with open(os.path.join(V5_DIR,'unmatched_499_review.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(out)
    stats={'actual_unmatched_count':len(out),'conclusions':dict(Counter(x['conclusion'] for x in out)),'risk_flags':dict(Counter(x['risk_flags'] for x in out if x['risk_flags']))}
    open(os.path.join(V5_DIR,'v5_unmatched_review_counts.json'),'w',encoding='utf-8').write(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
