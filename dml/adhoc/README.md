# Adhoc — 临时分析

## 放什么
一次性数据探查、取数脚本、问题排查 SQL。

## 文件命名
`{日期}_{作者}_{内容}.sql`

## 要求
- 文件头注明：目的、日期、作者
- 分析完成后，有价值的脚本挪到 etl/ 或 report/
- 超过 30 天未归档的脚本考虑清理

## 示例
```
20260705_zhangsan_check_duplicate_order.sql
20260705_lisi_export_vip_users.sql
```
