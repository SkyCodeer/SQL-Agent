# DWD 层 — 明细数据层

## 放什么
经过清洗、去重、标准化的业务过程明细表，基于维度建模。

## 文件命名
`dwd_{业务域}_{实体}.sql`

## 要求
- 每条记录代表一个明确的业务事实
- 粒度在 COMMENT 中声明
- 必须包含审计字段

## 示例
```
dwd_trade_order_detail.sql
dwd_payment_transaction.sql
dwd_user_login_log.sql
```
