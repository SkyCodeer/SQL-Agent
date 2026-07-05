# DIM 层 — 维度表

## 放什么
公共维度表，支持缓慢变化维管理。

## 文件命名
`dim_{维度名}.sql`

## 要求
- 主键为维度 ID
- 包含历史快照或拉链表逻辑（如需）
- 必须包含审计字段

## 示例
```
dim_customer.sql
dim_product.sql
dim_date.sql
```
