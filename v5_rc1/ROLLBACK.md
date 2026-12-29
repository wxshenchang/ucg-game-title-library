# UCG v5_rc1 迁移与回滚说明

## 1. 基线保护

- 迁移基线：`UCG-游戏译名库-最终交付-v4/ucg_v4_candidates.sqlite`
  - SHA-256 `e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789`
  - 该文件在迁移前后 SHA-256 相同，未覆盖。
- 迁移在独立分支 `v5-rc1-remediation` 中进行；`main` 保持 v4 提交 `5d6a4b6` 不变，不合并、不推送 `main`。
- 所有变更在 `v5_rc1/ucg_v5_rc1.sqlite` 副本内以 `v5_*` 表/视图保存，原 `v3_direct_titles`、`v4_original_candidates`、`v4_primary_search` 等表逐表保留。

## 2. 迁移执行顺序（可复现）

在仓库根目录执行：

```powershell
python -B v5_rc1\scripts\build_v5.py          # 复制 v4 为 v5；写 v5_* 覆盖表、P0 修复、v5 视图
python -B v5_rc1\scripts\apply_p1_p2.py       # 写 P1 32 条修正、197 候选处置、1,066 缺年复核、重建视图
python -B v5_rc1\scripts\analyze_unmatched.py # 写 2,831 长尾复核
python -B v5_rc1\scripts\work_key_aggregation_v5.py # work_key 规则触发审计
python -B v5_rc1\scripts\apply_p2_longtail_round1.py # 长尾第1轮12条修正（同样按顺序应早于复审）
python -B v5_rc1\scripts\apply_p1_research_round2.py # P1 round2 13条
python -B v5_rc1\scripts\apply_p1_user_confirm_round3.py # P1 round3 3条
python -B v5_rc1\scripts\apply_p2_work_key_review.py # 469触发组复核：拆24组误合并并重跑审计
python -B v5_rc1\scripts\make_reports.py      # P0_diff_report / manual_scan_review / work_key exports
python -B v5_rc1\scripts\regression_check.py  # 回归自检
python -B v5_rc1\scripts\validate_v5.py       # 最终验证
```

`build_v5.py` 使用 `v5_rc1/audit/evidence_verification.json`（证据抓取/恢复缓存汇总，已随分支保存），无需重新联网即可复现证据状态；如需重新抓取可运行 `verify_evidence.py` 与 `recover_evidence*.py`（结果仅用于证据缓存，不会上传本地扫描件）。

## 3. 覆盖表与 diff 位置

| 变更类别 | 数据库表 | 差异文件 |
|---|---|---|
| P0/P1 原名修正 | `v5_original_overrides` | `P0_field_diff.csv`、`v5_p1_field_diff.csv` |
| 平台修正/取消标记 | `v5_platform_overrides` | `P0_field_diff.csv` |
| 同名异作 work_key 拆分 | `v5_work_key_migrations` | `v5_work_key_migrations.csv`、`P0_field_diff.csv` |
| REF36 重复软排除、3DS 取消排除 | `v5_exclusions` | `P0_diff_report.csv`、`P0_field_diff.csv` |
| 年份事实/缺年补印 | `v5_year_facts`、`v5_year_printed_fills`、`v5_year_gap_review` | `v5_year_gap_review.csv` |
| 197 候选处置 | `v5_candidate_disposition` | `candidates_197_disposition.csv` |
| 长尾复核 | `v5_unmatched_review` | `unmatched_499_review.csv` |
| 手动原刊核验清单 | `v5_audit_rows`、`v5_record_notes` | `manual_scan_review.csv` |
| 证据验证状态 | `v5_evidence_verification` | `audit/evidence_verification.csv/.json` |
| work_key 规则触发与人工复核 | `v5_work_key_aggregation_audit` | `v5_work_key_aggregation_audit.csv`、`v5_work_key_review.csv` |

## 4. 回滚方式

### 4.1 整分支回滚（推荐）

```powershell
# 切回 main；v5 分支与产物保留在历史或可删除
git checkout main
git branch -D v5-rc1-remediation
```

若已推送整改分支但不想保留：在远端删除 `v5-rc1-remediation` 分支即可（未合并 `main`）。v4 基线库始终未变。

### 4.2 数据库内回滚

v5 所有整改都在 `v5_*` 表中；丢弃覆盖层即可回到与原 v4 等价状态（副本内）：

```sql
-- 在 v5 副本上执行（示例）
DROP VIEW IF EXISTS v5_primary_search;
DROP VIEW IF EXISTS v5_all_records_search;
DROP VIEW IF EXISTS v5_excluded_records;
DROP VIEW IF EXISTS v5_records_resolved;
DROP VIEW IF EXISTS v5_platform_original_coverage;
DROP VIEW IF EXISTS v5_era_original_coverage;
DROP VIEW IF EXISTS v5_work_original_coverage;
DROP VIEW IF EXISTS v5_source_type_coverage;
DROP TABLE IF EXISTS v5_audit_rows;
DROP TABLE IF EXISTS v5_original_overrides;
DROP TABLE IF EXISTS v5_platform_overrides;
DROP TABLE IF EXISTS v5_work_key_migrations;
DROP TABLE IF EXISTS v5_exclusions;
DROP TABLE IF EXISTS v5_year_facts;
DROP TABLE IF EXISTS v5_year_printed_fills;
DROP TABLE IF EXISTS v5_record_notes;
DROP TABLE IF EXISTS v5_evidence_verification;
DROP TABLE IF EXISTS v5_year_gap_review;
DROP TABLE IF EXISTS v5_candidate_disposition;
DROP TABLE IF EXISTS v5_unmatched_review;
DROP TABLE IF EXISTS v5_work_key_aggregation_audit;
DROP TABLE IF EXISTS v5_work_platforms;
-- 原 v4/v3 表未改，可直接继续使用原 v4_primary_search / v4 库
```

或直接重新复制 v4 基线：

```powershell
Copy-Item "UCG-游戏译名库-最终交付-v4\ucg_v4_candidates.sqlite" "v5_rc1\ucg_v5_rc1.sqlite" -Force
```

## 5. 不回滚/受保护项

- `title_zh`：仅 5 条经人工对照原刊确认的 OCR 修正（`v5_title_zh_overrides` / `v5_human_confirmations`），其余 9,755 条与 v4 完全一致；原 v4 库未改。回归检查 `title_zh_5_human_confirmed_OCR_corrections_9755_unchanged`。
- `CAL-dfa4cab0c8bc` 未填原名、保留 `ambiguous_hold` 与 `multi_sku_combined_entry`。
- 6 条人工原刊核验已 resolved：5 条按用户确认修正 `title_zh`，`CAL-6a8c06cbfce6` 确认原名/中文名无误未改；记录在 `manual_scan_review.csv` 与 `v5_human_confirmations.csv`。
- 原始 v4 库、输入 CSV、Wikidata CSV 均保留；v5 仅为候选整改分支。
