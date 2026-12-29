# UCG 游戏译名库 v5_rc1（质量整改候选版）

本目录是 UCG 游戏译名库基于 v4 的可回滚整改候选版本。**v4 基线与 `main` 未改动**；全部整改在独立分支 `v5-rc1-remediation` 的独立数据库副本 `ucg_v5_rc1.sqlite` 上，通过 `v5_*` 增量覆盖表/视图完成。

- v4 基线库 SHA-256：`e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789`（未变）
- v5_rc1 库 SHA-256：`530547a3fffc2fd1eed5de6861dd1fc6996e5e28a691884f41b9e5077f0f0f24`
- 数据库完整性：`PRAGMA integrity_check=ok`，外键 0 违规
- 验证：`validate_v5.py` **29/29 检查 + 13/13 CLI 测试通过**；`regression_check.py` **20/20 通过**
- **原貌与人工确认**：9,760 条 `title_zh` 中 9,755 条与 v4 完全一致；**仅 5 条经用户人工对照原刊确认的 OCR 修正**写入 `v5_title_zh_overrides`（`manual_scan_review.csv` 有前后值）；原 v4 库未改。`CAL-dfa4cab0c8bc` 保持空值 + `ambiguous_hold` + `multi_sku_combined_entry`；6 条人工核验均已 resolved（其中 `CAL-6a8c06cbfce6` 确认原名无误）。

## 一、输入核对（与实际文件一致）

| 输入 | 实际行数 |
|---|---:|
| `ucg_v4_audit_errors (1).csv` | 236 行含表头 = **235 条数据**（227 确认错误 + 5 待核原刊 + 3 建议规范） |
| `ucg_v4_remaining_v2_candidates.csv` | 198 行含表头 = **197 条数据** |
| `wikidata_console_games_28951.csv` | 28,952 行含表头 = **28,951 条数据**，QID 28,951 唯一 |
| 缺失 `year_as_printed`（v4 活动正式条目） | **1,065 条**（连同被取消/重复排除的 1 条为 1,066 条；brief 写 817，已按实际数据说明） |

> 已确认口径：CSV 235 数据行是唯一权威清单；brief 的 228/236 与 817 两个数字与文件实际值不同，交付物按实际文件与数据库值执行并显式记录差异。

## 二、阶段 1：P0 整改结果

- **227 条确认错误 100% 闭环**（`P0_diff_report.csv` 227 行，全部 `closed` / `closed_canonical_retained`；`P0_field_diff.csv` 285 条字段级 diff）。
- **证据逐条复核**：227 条对应 180 个唯一 URL；实际抓取/缓存 + 失败恢复（Wikipedia API、Wayback、Wikidata 回退）后 227 条全部有验证状态：
  - `verified_live_title` 94、`verified_recovered_title` 87、`verified_evidence_page_accessible` 25、`verified_bbox_overlap` 15、`verified_wikidata_fallback` 6。
  - 原始证据缓存/状态在 `audit/evidence_verification.json`（含抓取文本摘要与备用 URL）。
- **人工对照原刊确认（6 条全部 resolved）**：用户对照原刊扫描页确认后更新 `manual_scan_review.csv` 与 `v5_human_confirmations.csv`：
  - `CAL-64697058ec74`：`魔洞战记川勇士之旅` → `魔洞战记III勇士之旅`；
  - `CAL-fcc28c69595c`：`梦幻之星川时之继承者` → `梦幻之星III时之继承者`；
  - `CAL-c58e7bf60150`：`口袋妖怪蓝红宝石·红宝石` → `口袋妖怪红宝石·红宝石`；
  - `CAL-622582f1a1cd`：`三年级2班金八老师 屹立在传说的讲台前！` → `三年级B班金八老师 屹立在传说的讲台前！`；
  - `CAL-0812e84d8102`：`米老鼠ııı` → `米老鼠III`（原名此前已修正为 `ミッキーマウスIII 夢ふうせん`）；
  - `CAL-6a8c06cbfce6`：人工确认 `Dragon Ball Z Legend` 与 `龙珠Z 传奇` 均无误，不改。
  - 以上 5 条 `title_zh` 改动只存于 v5 覆盖表 `v5_title_zh_overrides`，其余 9,755 条 `title_zh` 与 v4 一致；原 v4 库和原始输入未动。
- **3 条建议规范全部采纳并记录**：
  - `CAL-66fdfd1b9b6c` ICO：保留 `year_as_printed=2004`，新增 `v5_release_year=2003` / `v5_release_date=2003-12-20`；
  - `CAL-19372cb903e4` 星之海洋5：统一日版 `スターオーシャン5 -Integrity and Faithlessness-`，欧美写法存 `v5_original_variants`；
  - `CAL-d8195aac0d2e` 亚克传承：规范为 `アークザラッド 精霊の黄昏`。
- **v3 继承 v2 源头修复**：`V5_P0_inheritance_sync` 额外同步修正 6 条同 work 的 v2 源头记录（如《捉猴啦2》3 条源头同步为 `サルゲッチュ2`，《智龙迷城》1 条同步官方格式等）。
- **平台修正**：10 条独占/错配/已取消平台生效字段直接修正（MD/N64/NGC/SFC/PCE/PS 等）；`CAL-88be2371243b` 改 `PS4/PSV`；`CAL-a3b51063386b` 标 `cancelled_no_release` 并从活动正式条目排除（原行保留，`platform_status=cancelled`）。
- **REF36 同页重复**：15 条冗余记录软排除（`v5_exclusions.duplicate_merged`，保留原行 + 关联正本；未物理删除），活动视图不含重复；15 条均验证与正本同页 bbox 重叠。
- **同名异作 work_key 拆分**：P0 阶段 17 组、53 条 work_key 映射（31 条实际换新 key；17 条正本保留旧 key）；P2 work_key 触发复核阶段再拆 24 组、74 条映射（34 条实际换新 key、25 个新 work_key、24 条正本保留旧 key）；合计 41 组、127 条映射、65 条换新 key，输出 `v5_work_key_migrations.csv`。
- **年份错误**：DQX 2012-08-02、铁拳6 2007-11-26、怪物猎人4 2013-09-14、质量效应2 PS3 2011-01-18、御伽2 2003-12-25、ICO 2003-12-20 均写入 `v5_year_facts`；`year_as_printed` 原印值保持。

## 三、阶段 2：P1 风险清理结果

### 197 条候选池（`candidates_197_disposition.csv`，197 行全部处置）

| 处置分类 | 条数 |
|---|---:|
| `same_form_legal_keep` 中日同形/合法保留 | 71 |
| `not_duplicate_keep` 同刊不同页/非重复保留 | 48 |
| `fixed_official_japanese_from_wikidata` 按 Wikidata 官方日文题名修正 | 32 |
| `fixed_official_japanese_from_research` 按日文维基/官方页复核修正 | 13 |
| `fixed_user_confirmed_japanese` 用户人工确认后修正 | 2 |
| `official_chinese_version_keep` 官方中文/区域版保留 | 27 |
| `human_confirmed_keep` 用户人工确认为正确保留 | 1 |
| `resolved_by_P0` 已由 P0 继承源头修正 | 3 |
| 待人工 hold | 0 |

- 47 条 P1 修正：32 条按 Wikidata（batch `V5_P1_candidate_fix`）；13 条按日文维基/官方发布页（batch `V5_P1_research_round2`）；2 条按用户人工确认（`斬 夜叉円舞曲`、`零 zero`，batch `V5_P1_user_confirm_round3`）。另 `三国志` GBA 经用户确认原名无误保留（`human_confirmed_keep`）。字段 diff 见 `v5_p1_field_diff.csv`。
- 官方中文版（iQue/神游机、中国大陆/港台中文版）保留原中文题名，不做机械繁简转换；48 条同刊疑似重复逐组核对来源页码，未发现同页 bbox 重叠，按 Q22 保留；候选池已无 `hold_unverified`：原剩 3 条已由用户确认/指定来源解决（斬 夜叉円舞曲、零 zero；三国志保留）。

### 三源未命中长尾复核（`unmatched_499_review.csv`）

- 按可复现筛选（v2 有原名、排除审计错误/197 候选、Wikidata 精确标签+平台交集未命中）实际得到 **2,831 条**（不是 brief 预估的约 499 条；文件保留约定名并在表内/`v5-counts.json` 明确实际数量）。
- 初筛后进一步复核：`no_issue_found_semantic_translation` **2,506** 条；`no_issue_found_translation_or_abbreviation` **226** 条（仅题名含拉丁/数字或题名同形，未见实际冲突的软标记）；`fixed_resolved_by_review_round1` **12** 条；`reviewed_keep_translation_or_abbreviation` **87** 条（人工复核确认属系列缩写、中文译名、全半角或官方外文名转写差异，保留原值）；**`hold_unverified` 0 条**。
  - 第 1 轮长尾复核修正 12 条（`v5_longtail_round1_field_diff.csv`）：6 条《真・三國無双/戦国》系列简体「无/国」问题（真・三國無双2、PSP 真・三國無双、真・ガンダム無双、真・三國無双7 Empires、ワンピース 海賊無双3、無双OROCHI 2 Ultimate），以及 `Double Dragon Advance`×2、`TEKKEN TAG TOURNAMENT`、`Virtua Fighter CYBER GENERATION`、`Star Fox: Assault`、`Call of Duty: Black Ops III` 拼写/官方写法修正。
  - 原 `original_may_contain_simplified` 风险中「国」为日文常用字造成的误报已修正统计；原剩余 87 条经人工复核均为缩写/译名/全半角差异，已转为保留；当前长尾待人工 0 条（其中不少仍是 GT赛车/Gran Turismo、DDR3/Dance Dance Revolution 3rd MIX 这类缩写/翻译误报）。
- 未对无外部证据的条目做猜测性修改；完整标记理由在 CSV `risk_flags` / `evidence_note`。

## 四、阶段 3：P2 规则加固与年份排查

- **`work_key_aggregation_v5.py`**：实现“同一 work_key 发售年份跨度 ≥ 6 年且非明确移植/复刻 → 触发人工核验”和“规范化原名一致性优先于中文译名聚类”两条规则；初筛输出 469 个 work 触发（年份跨度规则 53、原名不一致 442、中文题名变体但原名一致提示 6；均为 `manual_review_no_auto_rekey`，未盲目全库重键）。
- **469 个触发组逐组人工复核**（`v5_work_key_review.csv`，469 行）：确认 **24 组同名异作误合并**并拆分（`split_false_merge`：日期/版本/西文同名但不同作品的记录，如《God of War》2005/2018、《Prey》2006/2017、《Medal of Honor》1999/2010、《King's Field / King's Quest》、《Monster Hunter / Monster Hunter Cross》、《三國志 FC / GBA(三國志IV base)》、《Tetris GB / PSP / 3DS》、《Derby Stallion FC / PS》等；拆出 34 条记录到 25 个确定性新 work_key，每条带 Wikidata/日文维基证据 URL）；其余 445 组逐组标记为同一作品（`keep_original_title_variant_same_work` 401、`keep_title_variant_and_port_or_remake` 23、`keep_port_remake_or_series_reissue` 15、`keep_chinese_title_variant_original_consistent` 6）。拆分后重跑规则剩余 **439 个触发**（年份跨度 38、原名不一致 418、中文变体提示 6），全部已覆盖复核，无待人工项。
- **年份缺口**：`v5_year_gap_review.csv` 共 **1,066 条**（含 1 条被取消/重复排除记录；活动正式条目 1,065 条）；其中 **82 条** `date_as_printed` 明确含 4 位年份 → 填 `v5_year_printed_fills`（`filled_from_date_as_printed`）；**984 条**原刊未印年份，保留空值标 `not_printed_in_source`，`wikidata_min_year` 仅列在独立参考列，**未覆盖 `year_as_printed`**。

## 五、回归与验收（真实数字）

- 活动正式条目：**9,744** = 9,760 − 15 重复 − 1 已取消；排除表 **16** 条。
- 有效原名覆盖：活动条目 **9,743/9,744**（唯一缺口 `CAL-dfa4cab0c8bc` 保持空值）。
- `title_zh`：**5 条人工确认 OCR 修正**（其余 9,755 条与 v4 完全一致；原 v4 库未改）。
- 假名/英文混排非日标 CJK 简体：**0**（唯一官方中文版 `CAL-4c06a176c69c` F-Zero X 中文版按红线保留并显式排除）。
- REF36 同页同标题同平台重叠 bbox 重复：**0**。
- 罗马数字断字空格：**0**。
- 已取消/独占错配平台（Mighty No. 9 3DS 取消、SD高达 PS3、TMNT 2007 PS3、报告 7 条独占错配等）：**全部清零/按口径排除**。
- `CAL-dfa4cab0c8bc`：原名空值 + `ambiguous_hold` + `multi_sku_combined_entry`。
- 完整报告：`v5_regression_report.md/.json`、`v5_validation_report.md/.json`。

## 六、文件清单

| 文件 | 说明 |
|---|---|
| `ucg_v5_rc1.sqlite` | v5_rc1 独立数据库（含 v5_* 覆盖表/视图；v4/v3 原表保留） |
| `query_v5.py` | v5 查询脚本（active 正式条目；`gaps`/`auxiliary`/`stats`） |
| `scripts/` | `build_v5.py`、`apply_p1_p2.py`、`apply_p1_research_round2.py`、`apply_p1_user_confirm_round3.py`、`apply_p2_longtail_round1.py`、`apply_p2_work_key_review.py`、`apply_manual_confirmations.py`、`make_reports.py`、`analyze_unmatched.py`、`work_key_aggregation_v5.py`、`regression_check.py`、`validate_v5.py`、`verify_evidence.py`、`recover_evidence*.py` |
| `inputs/` | 本轮输入 brief/两份审计 CSV 副本（Wikidata 在仓库 `reference/`） |
| `P0_diff_report.csv` `P0_field_diff.csv` | 227 条确认错误逐条闭环 + 285 条字段级 diff |
| `P0_suggested_and_pending_decisions.csv` | 5 待核 + 3 建议规范的逐条记录 |
| `manual_scan_review.csv` | 6 条人工原刊核验已全部 resolved，含修正前后值/ref/page/bbox |
| `v5_human_confirmations.csv` | 6 条人工确认记录（1 条无需修改 + 5 条 title_zh OCR 修正） |
| `candidates_197_disposition.csv` `v5_p1_field_diff.csv` | 197 候选池逐条处置 + 32 条 P1 字段 diff |
| `unmatched_499_review.csv` | 实际 2,831 条长尾复核表 |
| `v5_year_gap_review.csv` | 1,066 条缺年排查表 |
| `v5_work_key_migrations.csv` `v5_work_key_aggregation_audit.csv` `v5_work_key_review.csv` | work_key 拆分映射（41 组/127 行）+ 规则触发审计（当前 439 触发）+ 469 触发组逐组复核处置 |
| `v5_regression_report.md/.json` `v5_validation_report.md/.json` `v5_longtail_round1_field_diff.csv` | 回归自检、最终验证、长尾第1轮12条修正 diff |
| `v5-counts.json` `v5_reports_summary.json` `audit/` | 最终计数、证据抓取状态 |
| `README.md` `ROLLBACK.md` | 说明与回滚手册 |

## 七、边界

- 没有改 `main`、没有覆盖 v4 原库或原始输入文件；全部变更在本分支副本。
- 没有重扫原始 38 份 PDF；`title_zh` 仅按用户人工对照原刊确认修正 5 条 OCR 错字，其余 9,755 条与 v4 一致；未猜测任何未确认 OCR。
- 未命中长尾实际为 2,831 条（brief 约 499 为原始审计估计）；已逐条复核闭环（12 条修正、87 条人工复核保留、其余自动语义/缩写复核），无 `hold_unverified`。197 条候选池、469 个 work_key 触发组均已复核闭环；P0 的 227 条已按外部证据/抓取恢复全部闭环。v5 仍是 `rc1` 候选版，待人工抽查后再决定合并。
