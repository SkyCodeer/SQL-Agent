# ETL — 数据加工脚本

## 放什么
ODS → DWD → DWS → TDM 各层之间的数据转换、清洗、聚合 SQL。

## 文件命名
`{源层}_to_{目标层}_{内容}.sql`

## 要求
- 文件头注释：输入表、输出表、执行频率、依赖
- 幂等性：重复执行不产生重复数据
- 必须包含回滚方案（注释即可）

## 示例
```
ods_to_dwd_order_detail.sql
dwd_to_dws_user_1d.sql
dwd_to_tdm_sales_report.sql
```
