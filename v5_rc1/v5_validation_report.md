# UCG v5_rc1 验证报告

- 检查: 29/29 通过，失败 0
- CLI 测试: 13/13 通过
- v4 基线 SHA-256: `e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789`
- v5 库 SHA-256: `530547a3fffc2fd1eed5de6861dd1fc6996e5e28a691884f41b9e5077f0f0f24`

| 检查 | 结果 | 详情 |
|---|---|---|
| `v4_baseline_sha256_unchanged` | PASS | e5d83359c66f77ffac23c6bfcb3134ad149e93fab970e5c0e1c64a4460348789 |
| `v5_db_integrity_ok` | PASS | ok |
| `v5_fk_zero` | PASS | 0 |
| `v5_counts_9760_9744_16_missing1` | PASS | (9744, 16) |
| `v5_audit_235_227_5_3` | PASS | 235 |
| `P0_diff_report_227_all_closed` | PASS | Counter({'closed': 210, 'closed_canonical_retained': 17}) |
| `P0_field_diff_present_285` | PASS | 285 |
| `evidence_verification_227_all_verified` | PASS | {'verified_live_title': 94, 'verified_evidence_page_accessible': 25, 'verified_recovered_title': 87, 'verified_wikidata_fallback': 6, 'verified_bbox_overlap': 15} |
| `manual_scan_review_6_rows_all_human_confirmed` | PASS | [] |
| `CAL_dfa4cab0c8bc_empty_ambiguous_hold_multi_sku` | PASS | {'effective_original_title': '', 'v5_record_status': 'active', 'v5_note': '原刊合并双版本报道：官方仅发售两个独立 SKU（カブトVer./クワガタVer.）；保持 ambiguous_hold，不构造合并原名'} |
| `title_zh_5_human_confirmed_OCR_corrections_9755_unchanged` | PASS | {'changed': 5, 'bad': [], 'human_confirmations': 6, 'title_zh_overrides': 5} |
| `candidates_197_all_fixed47_holds0` | PASS | {'same_form_legal_keep': 71, 'official_chinese_version_keep': 27, 'fixed_official_japanese_from_wikidata': 32, 'not_duplicate_keep': 48, 'fixed_official_japanese_from_research': 13, 'fixed_user_confirmed_japanese': 2, 'resolved_by_P0': 3, 'human_confirmed_keep': 1} |
| `unmatched_review_actual_2831_12_fixed_87_reviewed_keep_0_hold` | PASS | Counter({'no_issue_found_semantic_translation': 2506, 'no_issue_found_translation_or_abbreviation': 226, 'reviewed_keep_translation_or_abbreviation': 87, 'fixed_resolved_by_review_round1': 12}) |
| `longtail_round1_12_overrides_evidence` | PASS | 12 |
| `year_gap_1066_82_984` | PASS | Counter({'not_printed_in_source': 984, 'filled_from_date_as_printed': 82}) |
| `work_key_splits_127_rows_41_groups_65_changed` | PASS | (127, 41, 65) |
| `work_key_aggregation_audit_439_remaining_triggers` | PASS | 439 |
| `work_key_review_469_24_splits_34_moved_25_newkeys` | PASS | (469, 24, 34, 25) |
| `work_key_remaining_439_all_reviewed` | PASS | [] |
| `work_key_split_migrations_applied` | PASS | [] |
| `regression_all_pass` | PASS | (20, 20) |
| `P1_32_overrides_have_wikidata_url` | PASS | [] |
| `P1_research_round2_13_overrides_have_url` | PASS | 13 |
| `P1_user_confirm_round3_2_overrides_and_C53_keep` | PASS | 2 |
| `P0_inherited_source_sync_6` | PASS | 6 |
| `layers_preserved_primary_aux_unknown` | PASS | (31696, 458) |
| `platform_exclusive_fixes_10_applied` | PASS | [] |
| `mighty_no9_3ds_excluded` | PASS |  |
| `v5_cli_tests_all_pass` | PASS | passed=13/13 failed=[] |

| CLI 测试 | 结果 | 详情 |
|---|---|---|
| `primary_铁拳6_街机_TEKKEN_6` | PASS | total=1 |
| `primary_filter_v5_filled_232` | PASS | total=232 |
| `primary_filter_missing_1_dfa4` | PASS | total=1 |
| `gaps_1_dfa4` | PASS | total=1 |
| `P0_inherited_sync_捉猴啦_all_sarugetchu2` | PASS | total=4 |
| `P0_SD高达_platform_PS4_PSV` | PASS | hits=1 |
| `cancelled_MightyNo9_3DS_not_in_primary` | PASS | total=0 |
| `P1_妖怪俱乐部_妖怪倶楽部` | PASS | hits=1 |
| `v4_魔方终止符_PeriodCube_preserved` | PASS | hits=1 |
| `layers_witch3_PS3_zero_primary_aux_hint` | PASS | total=0 |
| `stats_platform_active_sums_9744_rem1` | PASS | sum=9744 |
| `primary_filter_v2_original_9493` | PASS | total=9493 |
| `primary_filter_v3_filled_139` | PASS | total=139 |
