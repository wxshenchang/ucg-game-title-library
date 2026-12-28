# UCG 游戏译名库 · 最终交付 v4

38 份年鉴、2,875 页，正式游戏条目 9,760 条；9,759 条具有至少一个原名（99.9898%）。

## 使用
1. 下载或克隆仓库。
2. 将 `ucg_v4_candidates.sqlite.zip` 解压到仓库根目录，得到 `ucg_v4_candidates.sqlite`（197,898,240 字节）。
3. 运行 `python -B query_v4.py primary ICO --platform PS2`；详细说明见 `使用说明.md`。

数据库 SHA-256：`E5D83359C66F77FFAC23C6BFCB3134AD149E93FAB970E5C0E1C64A4460348789`。

所有正式条目、辅助证据、复核报告及完整查询脚本均保留。原数据库因 GitHub 单文件限制以无损 ZIP 形式存储。原始 PDF、历史工程、中间文件不在本仓库。


## v5_rc1 整改候选（分支 v5-rc1-remediation）

- v5 整改候选与审计产物见 `v5_rc1/`，说明见 `v5_rc1/README.md`，回滚见 `v5_rc1/ROLLBACK.md`。
- v4 主库未改动；Wikidata 参考库见 `reference/wikidata_console_games_28951.csv`。
