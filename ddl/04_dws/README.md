# DWS 层 — 汇总数据层

## 放什么
轻度汇总表，面向主题域，跨业务复用。

## 文件命名
`dws_{主题}_{粒度}.sql`

## 要求
- 表名体现聚合粒度（1d / 1w / 1m）
- COMMENT 声明聚合维度
- 必须包含审计字段

## 示例
```
dws_trade_user_1d.sql
dws_trade_category_1d.sql
dws_content_article_1h.sql
```
