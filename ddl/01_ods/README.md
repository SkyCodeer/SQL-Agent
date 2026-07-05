# ODS 层 — 原始数据层

## 放什么
贴源存储的建表语句，结构与源系统保持一致，不做清洗转换。

## 文件命名
`{源系统}_{表名}.sql`

## 必须字段
- `etl_time` — ETL 加载时间
- `src_system` — 来源系统
- `data_version` — 数据版本号

## 示例
```
ods_crm_customer.sql
ods_erp_inventory.sql
ods_log_user_action.sql
```
