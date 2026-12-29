#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1 research round 2: resolve 13 candidate holds with Japanese Wikipedia / official publisher pages."""
import csv, hashlib, json, os, re, sqlite3, unicodedata
HERE=os.path.dirname(os.path.abspath(__file__)); V5_DIR=os.path.dirname(HERE); REPO=os.path.dirname(V5_DIR)
DB=os.path.join(V5_DIR,'ucg_v5_rc1.sqlite')

def lang_of(s):
    if re.search(r'[\u3040-\u30ff]',s): return 'ja'
    if re.search(r'[A-Za-z]',s) and not re.search(r'[\u4e00-\u9fff]',s): return 'en'
    return 'ja'

# record_id: (new original, evidence_url, source_type, note)
FIX={
 'CAL-7d310a3edbfe':('桃太郎伝説','https://ja.wikipedia.org/wiki/桃太郎伝説','reliable_public_db_wikipedia','日文维基：『桃太郎伝説』1987-10-26 FC 发售；改正「說」为日标「説」。'),
 'CAL-ad1846908c0c':('銀河英雄伝説','https://ja.wikipedia.org/wiki/銀河英雄伝説_(ゲーム)','reliable_public_db_wikipedia','日文维基《銀河英雄伝説 (ゲーム)》确认作品名；改正「說」为日标「説」。'),
 'CAL-3ab604f16240':('史記英雄伝 〜人竜伝説〜','https://superfamicom.org/info/shiki-eiyuuden','reliable_public_db','SuperFamicom.org / ファミコンタウン：SFC 1995-07-07『史記英雄伝 〜人竜伝説〜』；改正「說」为「説」并规范空格。'),
 'CAL-264463f70ad7':('三國志VII','https://ja.wikipedia.org/wiki/三國志VII','reliable_public_db_wikipedia','日文维基《三國志VII》：2000 年 Koei 作品，PS 移植；改用官方「三國志VII」。'),
 'CAL-54427974fd69':('三國志VII','https://ja.wikipedia.org/wiki/三國志VII','reliable_public_db_wikipedia','日文维基《三國志VII》：2000 年 Koei 作品，PS 移植；改用官方「三國志VII」。'),
 'CAL-98c02bf0c9c9':('サクラ大戦オンライン ～帝都の長い日々～ / ～巴里の優雅な日々～','https://ja.wikipedia.org/wiki/サクラ大戦オンライン','reliable_public_db_wikipedia','日文维基：2001-12-20 DC 同时发售『サクラ大戦オンライン ～帝都の長い日々～』『～巴里の優雅な日々～』；本合并条按两官方标题并列，保留双版本。'),
 'CAL-f36271ba73ad':('三國志12','https://ja.wikipedia.org/wiki/三國志12','reliable_public_db_wikipedia','日文维基《三國志12》：2012 年 Koei 作品（PSV 版发行）；改用官方「三國志12」。'),
 'CAL-ab7a98836a1d':('〜聖魔導物語〜','https://ja.wikipedia.org/wiki/〜聖魔導物語〜','reliable_public_db_wikipedia','日文维基：PSV 2013-03-28『〜聖魔導物語〜』；简体「圣魔导」改官方日文。'),
 'CAL-a4f22c2b3dc4':('大航海時代外伝','https://ja.wikipedia.org/wiki/大航海時代外伝','reliable_public_db_wikipedia','日文维基：1997 年 Koei『大航海時代外伝』，对应机种含 Sega Saturn；改正简体。'),
 'CAL-ba377a44bbfb':('仙剣奇侠伝','https://ja.wikipedia.org/wiki/仙剣奇侠伝','reliable_public_db_wikipedia','日文维基《仙剣奇侠伝》确认日文官方题名（繁体 仙劍奇俠傳）；SS 日版用日文题名。'),
 'CAL-1b39efec6934':('戦国夢幻','https://ja.wikipedia.org/wiki/戦国夢幻','reliable_public_db_wikipedia','日文维基：2001-05-31 PS バンプレスト『戦国夢幻』；改正简体「战国梦幻」。'),
 'CAL-7e866bf74662':('カムライ-神来-','https://www.bandainamcoent.co.jp/corporate/press/namco/2000/oct/press-01.html','publisher_official','南梦宫官方新闻稿（2000-10-02）：PS 用 RPG「カムライ-神来-」2000-10-05 发售。'),
 'CAL-c0d9f67d517f':('侍 ～SAMURAI～','https://www.acquire.co.jp/product/samurai1','publisher_official','Acquire 官方产品页 / GAME Watch 评测：PS2 2002-02-07『侍～SAMURAI～』；补官方副标题。'),
}
def main():
    db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
    rows=[]; diff=[]
    for rid,(new,url,st,note) in FIX.items():
        r=db.execute("SELECT * FROM v5_all_records_search WHERE record_id=?",(rid,)).fetchone()
        if not r: raise RuntimeError('missing '+rid)
        old=(r['effective_original_title'] or '').strip()
        db.execute("""INSERT OR REPLACE INTO v5_original_overrides
            (record_id,old_original,new_original,original_language,alt_label,original_variants_json,note,source_type,evidence_url,audit_record_id,batch_id,status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (rid, old, new, lang_of(new), '', '', note, st, url, rid, 'V5_P1_research_round2', 'applied_candidate_fix_research'))
        db.execute("UPDATE v5_candidate_disposition SET disposition=?, new_original=?, evidence_url=?, evidence_note=?, action=? WHERE record_id=?",
                   ('fixed_official_japanese_from_research', new, url, note, 'update_original', rid))
        diff.append({'record_id':rid,'title_zh':r['title_zh'],'field':'effective_original_title','old_value':old,'new_value':new,
                     'evidence_url':url,'evidence_note':note,'batch_id':'V5_P1_research_round2','status':'applied_candidate_fix_research'})
    db.commit()
    # append to P1 diff CSV
    p=os.path.join(V5_DIR,'v5_p1_field_diff.csv')
    oldrows=list(csv.DictReader(open(p,encoding='utf-8-sig',newline='')))
    cols=['record_id','title_zh','field','old_value','new_value','evidence_url','evidence_note','batch_id','status']
    with open(p,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(oldrows); w.writerows(diff)
    # rewrite candidates disposition CSV
    disp=[dict(x) for x in db.execute('SELECT record_id,risk_tags,title_zh,old_original,platform_printed,region,source_ref_page,disposition,new_original,evidence_url,evidence_note,action FROM v5_candidate_disposition ORDER BY record_id')]
    with open(os.path.join(V5_DIR,'candidates_197_disposition.csv'),'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['record_id','risk_tags','title_zh','old_original','platform_printed','region','source_ref_page','disposition','new_original','evidence_url','evidence_note','action']); w.writeheader(); w.writerows(disp)
    # update counts json
    cp=os.path.join(V5_DIR,'v5-counts.json'); counts=json.load(open(cp,encoding='utf-8'))
    from collections import Counter
    counts['original_overrides_total']=db.execute('SELECT COUNT(*) FROM v5_original_overrides').fetchone()[0]
    counts['original_overrides_by_batch']={r[0]:r[1] for r in db.execute('SELECT batch_id,COUNT(*) FROM v5_original_overrides GROUP BY 1 ORDER BY 2 DESC')}
    counts['candidate_dispositions']=dict(Counter(r['disposition'] for r in disp))
    h=hashlib.sha256(); h.update(open(DB,'rb').read()); counts['v5_db_sha256']=h.hexdigest()
    open(cp,'w',encoding='utf-8').write(json.dumps(counts,ensure_ascii=False,indent=2)+'\n')
    print('applied',len(FIX),'new db sha',h.hexdigest())
    print('dispositions',counts['candidate_dispositions'])
    db.close()
if __name__=='__main__': main()
