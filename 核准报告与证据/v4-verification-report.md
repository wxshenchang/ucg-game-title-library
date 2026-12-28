# UCG v4 原名复核候选库验证报告

- 检查: 32 项，通过 32，失败 0
- CLI 查询测试: 18/18 通过
- 原 master SHA-256 未变: `67739c43cebf0cd2b9d2add70bded353b8fdbb894cbb9c9aeb9e7c33a075d0a9`
- v2 staging SHA-256 未变: `61995497d70b2eb14d63e807c54eb7a681b892f3bb3c5e953143694fe6f59f5a`
- v3 候选库 SHA-256 未变: `91b244ae4052a607abed622ba978c7d7f7d978ff763b1991030df78386f6fde6`
- v4 候选库 SHA-256: `e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789`

## 关键计数
```json
{
  "primary_total": 9760,
  "v2_has_original": 9508,
  "v2_missing_original": 252,
  "v3_filled_total": 139,
  "v3_remaining_holds": 113,
  "v4_held_input_total": 113,
  "v4_filled_total": 112,
  "v4_holds_remaining": 1,
  "v4_fill_by_review_status": {
    "verified_fill_bangumi": 72,
    "verified_fill_official": 32,
    "verified_fill_press": 7,
    "verified_fill_public_db": 1
  },
  "v4_fill_by_source_type": {
    "reliable_public_db_bangumi": 72,
    "publisher_official": 31,
    "reliable_press": 7,
    "reliable_public_db_indienova": 1,
    "platform_store_official": 1
  },
  "v4_fill_by_batch": {
    "V4_B3_bangumi_public_db": 72,
    "V4_B2_official_public_pages": 26,
    "V4_B4_reliable_press": 7,
    "V4_B1_named_official": 6,
    "V4_B4_reliable_public_db": 1
  },
  "v4_hold_by_status": {
    "ambiguous_hold": 1
  },
  "effective_covered_after_v4": 9759,
  "effective_coverage_after_v4": 0.999898,
  "remaining_missing_after_v4": 1,
  "staging_integrity": "ok",
  "staging_fk_violations": 0
}
```

## 检查明细
| 检查 | 结果 | 详情 |
|---|---|---|
| `master_unchanged_sha256` | PASS | 67739c43cebf0cd2b9d2add70bded353b8fdbb894cbb9c9aeb9e7c33a075d0a9 |
| `v2_staging_unchanged_sha256` | PASS | 61995497d70b2eb14d63e807c54eb7a681b892f3bb3c5e953143694fe6f59f5a |
| `v3_candidate_unchanged_sha256` | PASS | 91b244ae4052a607abed622ba978c7d7f7d978ff763b1991030df78386f6fde6 |
| `v4_db_exists` | PASS | E:\ai\前田寻之\年鉴-译名资料库\独立复核-DeepSeek\v4原名复核\ucg_v4_candidates.sqlite |
| `v4_integrity_check_ok` | PASS | ok |
| `v4_foreign_key_check_zero` | PASS | n=0 |
| `v4_counts_json_hashes_match` | PASS | e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789 |
| `v4_counts_json_baseline_hashes_actual` | PASS |  |
| `v4_preserves_all_v3_tables_rows_exact_no_v3_record_modified` | PASS | bad=[] |
| `v4_keeps_v3_counts_9760_31516_252_139_113` | PASS | v3 counts inside v4 copy |
| `v4_candidates_ids_equal_v3_hold_113_ids` | PASS | v3_holds=113 v4=113 |
| `v4_all_v3_hold_titles_and_platforms_match_candidates` | PASS |  |
| `v4_primary_9760_v2_9508_v3_139_v4_112_covered_9759_missing_1` | PASS | primary=9760 v2=9508 v3fill=139 v4fill=112 covered=9759 missing=1 |
| `v4_candidate_status_counts_112_fills_1_hold` | PASS | {'verified_fill_official': 32, 'verified_fill_bangumi': 72, 'verified_fill_press': 7, 'verified_fill_public_db': 1, 'ambiguous_hold': 1} |
| `v4_evidence_source_type_counts` | PASS | {'publisher_official': 31, 'reliable_public_db_bangumi': 72, 'reliable_press': 7, 'reliable_public_db_indienova': 1, 'platform_store_official': 1} |
| `v4_evidence_table_112_rows_exact_matching_filled_candidates` | PASS |  |
| `v4_fills_112_all_have_url_quote_platform_match_note_language_and_view_updated` | PASS | bad=[] |
| `v4_hold_1_combined_versions_left_empty_with_reason` | PASS | holds=['CAL-dfa4cab0c8bc'] bad=[] |
| `v4_bangumi_fills_72_all_source_url_detail_name_platform_intersection_quote_verified` | PASS | bad=[] |
| `v4_manual_40_fills_original_title_present_in_evidence_quote_normalized` | PASS | bad=[] |
| `v4_specific_named_and_high_risk_values_verified_by_record` | PASS | [] |
| `v4_no_fill_has_empty_platform_match` | PASS |  |
| `v4_platform_coverage_sums_match_9760_9508_252_139_112_1_9759` | PASS | {'primary_records': 9760, 'v2_has_original': 9508, 'v2_missing': 252, 'v3_filled_total': 139, 'v4_filled_total': 112, 'remaining_missing': 1, 'covered_after_v4': 9759} |
| `v4_era_coverage_sums_match` | PASS | {'primary_records': 9760, 'v2_missing': 252, 'v3_filled_total': 139, 'v4_filled_total': 112, 'remaining_missing': 1, 'covered_after_v4': 9759} |
| `v4_platform_era_coverage_510_rows_sums_match` | PASS | {'primary_records': 9760, 'v2_missing': 252, 'v3_filled_total': 139, 'v4_filled_total': 112, 'remaining_missing': 1, 'covered_after_v4': 9759} |
| `v4_work_coverage_6280_and_sums_match_1_missing_work` | PASS | works=6280 remaining=1 |
| `v4_source_type_coverage_sums_113_112_1` | PASS | [('', 1, 0, 1), ('platform_store_official', 1, 1, 0), ('publisher_official', 6, 6, 0), ('publisher_official', 25, 25, 0), ('reliable_press', 7, 7, 0), ('reliable_public_db_bangumi', 72, 72, 0), ('reliable_public_db_indienova', 1, 1, 0)] |
| `v4_layers_kept_primary_9760_aux_31696_unknown_458_no_index_in_primary` | PASS | idx=0 aux=31696 unk=458 |
| `v4_chinese_titles_v2_original_and_layers_untouched` | PASS | bad=0 |
| `v4_tsv_exports_12_files_row_counts_exact` | PASS | bad=[] |
| `v4_before_after_overall_252_to_113_to_1` | PASS | [('v2_baseline', '9508', '252'), ('v3_after', '9647', '113'), ('v4_after', '9759', '1')] |
| `v4_cli_query_tests_all_pass` | PASS | passed=18/18 failed=[] |

## CLI 查询测试
| 测试 | 结果 | 详情 |
|---|---|---|
| `primary_铁拳6_街机_TEKKEN_6_official` | PASS | total=1 hit=[{'record_id': 'CAL-eb462f920cdf', 'work_key': 'W-643435e7e8bc', 'title_zh': '铁拳6', 'title_original': '', 'v2_original_title': '', 'v3_original_title': '', 'v3_original_status': 'unresolved_missing', 'v3_original_source_type': '', 'v3_original_s... |
| `primary_东京异境_PSV_v4_two_records_東亰ザナドゥ` | PASS | total=4 ids=['CAL-65e610bf2ac9', 'CAL-5c2a6b76862a', 'CAL-a88c409ffc0f', 'CAL-fe543fad9c7d'] |
| `primary_脑锻炼_Switch_NS_full_official_title` | PASS | total=1 |
| `primary_ICO_PS2_two_v4_records_ICO` | PASS | total=5 |
| `primary_filter_v4_filled_112_all_v4` | PASS | total=112 |
| `primary_filter_missing_1_combined_versions_empty` | PASS | total=1 |
| `gaps_total_1_combined_versions_ambiguous_hold` | PASS | total=1 |
| `primary_filter_v3_filled_139_preserved` | PASS | total=139 |
| `primary_filter_v2_original_9508_preserved` | PASS | total=9508 |
| `v3_血源诅咒_PS4_Bloodborne_preserved` | PASS | hits=1 |
| `primary_魔方终止符_PSV_Period_Cube` | PASS | hits=1 |
| `primary_幸运奇迹R_PSV_Wand_of_Fortune_R` | PASS | hits=1 |
| `primary_海贼王热血沸腾_PS4_ONE_PIECE_BURNING_BLOOD` | PASS | hits=2 |
| `primary_大乱斗3DS_v4_two_records_official_title` | PASS | total=4 |
| `v4_keeps_layers_witch3_PS3_primary_zero_aux_hint` | PASS | records=0 aux=2 |
| `v4_auxiliary_witch3_REF31_PS3_index_preserved` | PASS | total=2 |
| `stats_platform_and_source_coverage_sums` | PASS | platforms=287 remaining=1 |
| `primary_生化危机0重制版_PS4_v4_biohazard0_HD` | PASS | hits=1 |

> 本报告由 `validate_v4.py` 生成；v4 为独立候选库，未替换原 master/v2/v3。

