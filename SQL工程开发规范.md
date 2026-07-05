# SQL 工程开发规范

> 核心设计思想：给 SQL 工程一个「文件系统形态」的工作空间——**渐进式披露、路径即句柄、搜索可限定范围、下推操作、行号追溯、两层架构、降低认知负担**。

---

## 目录

1. [设计总纲](#一设计总纲)
2. [命名规范：路径即句柄](#二命名规范路径即句柄)
3. [表设计规范：渐进式披露](#三表设计规范渐进式披露)
4. [SQL 编写规范：Token 经济](#四sql-编写规范token-经济)
5. [查询优化规范：下推操作](#五查询优化规范下推操作)
6. [索引规范：搜索可限定范围](#六索引规范搜索可限定范围)
7. [元数据与注释：Catalog 体系](#七元数据与注释catalog-体系)
8. [数据分层规范：两层架构](#八数据分层规范两层架构)
9. [审计追溯规范：行号溯源](#九审计追溯规范行号溯源)
10. [变更与版本管理](#十变更与版本管理)
11. [安全规范](#十一安全规范)
12. [附录：反模式清单](#附录反模式清单)

---

## 一、设计总纲

### 1.1 核心理念

SQL 工程规范并非空中楼阁，其底层设计思想映射自现代 Agent 系统中被验证的接口哲学：

| 设计原则 | 含义 | SQL 工程映射 |
|---------|------|-------------|
| **渐进式披露** | 先低成本发现，再按需读取 | 元数据目录 → 视图导航 → 精准查询 |
| **路径即句柄** | 名字即地址，可稳定引用 | 命名规范的稳定性，跨系统引用一致性 |
| **搜索可限定范围** | 全局 grep 发现，目录内 grep 提取 | 索引 + 分区裁剪 + WHERE 收敛 |
| **下推操作** | 过滤/排序/limit/投影一次完成 | 索引下推、单次查询完成聚合，避免 N+1 |
| **行号追溯** | 审计证据天然可引用 | 主键 + 审计字段 + 时间戳 + 版本号 |
| **两层架构** | 底层可靠存储，上层 workspace 视图 | ODS → DW → DM 分层，视图封装 |
| **降低认知负担** | 接口简单清晰，无需脑内重建关系 | 命名自解释、格式化一致、SQL 模块化 |

### 1.2 适用场景

本规范适用于：
- 数据仓库（数仓）建模与 ETL 开发
- 业务系统数据库设计与 SQL 编写
- BI 分析、数据产品、报表开发
- 数据工程 pipeline 中的 SQL 环节

### 1.3 核心原则速查卡

```
┌─────────────────────────────────────────────────────────┐
│  SQL 工程五条铁律                                        │
│                                                         │
│  1. 先声明意图，再检索数据 — 让每个 SQL 开头说清楚做什么 │
│  2. 一次查询做完一件事 — 下推到底，不拉回来再处理        │
│  3. 每个字段都有注释 — 数据字典就是你的 Catalog 目录     │
│  4. 每条记录都可追溯 — 谁创建、何时创建、从哪来、去哪了   │
│  5. 每次变更都留痕迹 — Schema 即代码，纳入版本控制       │
└─────────────────────────────────────────────────────────┘
```

---

## 二、命名规范：路径即句柄

> 设计思想：就像文件系统中 `/runs/abc/stdout.log` 既是名字也是地址，数据库对象的命名必须稳定、可预测、自解释，成为跨系统引用的稳定句柄。

### 2.1 通用命名规则

| 规则 | 说明 | 示例 |
|------|------|------|
| 全小写 | 所有对象名统一小写，避免大小写歧义 | `user_profile` ✅ / `UserProfile` ❌ |
| 下划线分隔 | 使用 `_` 分隔单词，不使用驼峰 | `order_detail` ✅ / `orderDetail` ❌ |
| 表意明确 | 名字即文档，见名知义 | `user_login_log` ✅ / `t_ull` ❌ |
| 避免缩写 | 除非是行业通用缩写 | `category_id` ✅ / `cat_id` ❌ |
| 避免保留字 | 不碰 SQL 标准和各引擎保留字 | `order` ❌ → `purchase_order` ✅ |
| 长度控制 | 不超过 64 字符（大多数引擎上限） | 控制在 3-5 个单词以内 |
| 禁止前缀 | 不加 `t_`, `v_`, `sp_` 等匈牙利前缀 | `user` ✅ / `t_user` ❌ |
| 临时对象 | 统一 `tmp_` 前缀，标注目的和日期 | `tmp_backup_user_20260705` |

### 2.2 表命名

```sql
-- 格式: [层次前缀_]<业务域>_<实体名>[_后缀]
-- 层次前缀（数仓场景）:
--   ods_  原始数据层
--   dwd_  明细数据层
--   dws_  汇总数据层
--   dim_  维度表
--   tdm_  数据应用层（TDM）

-- ✅ 好的命名
dwd_trade_order_detail      -- DWD层 + 交易域 + 订单明细
dim_customer_base            -- 维度表 + 客户 + 基础信息
ods_payment_transaction      -- ODS层 + 支付域 + 交易流水

-- ❌ 差的命名
t_order_20260705             -- 无层次前缀，日期后缀暗示非正规
table1                       -- 无信息量
OrderInfo                    -- 驼峰命名，大小写歧义
a_order                      -- 神秘前缀
```

### 2.3 字段命名

```sql
-- 格式: <属性名>[_类型后缀]
-- 类型后缀:
--   _id    主键或外键
--   _no    业务编号 (字符串)
--   _name  名称
--   _flag  布尔标记 (0/1)
--   _time  时间戳
--   _date  日期
--   _amt   金额 (分为单位或 decimal)
--   _rate  比率
--   _cnt   数量
--   _desc  描述文本
--   _type  类型枚举
--   _json  JSON 扩展字段

-- ✅ 好命名
customer_id      BIGINT       NOT NULL COMMENT '客户ID'
order_no         VARCHAR(32)  NOT NULL COMMENT '订单编号'
is_deleted_flag  TINYINT      DEFAULT 0 COMMENT '删除标记: 0-未删除 1-已删除'
create_time      DATETIME     NOT NULL COMMENT '创建时间'
pay_amt          DECIMAL(18,2) COMMENT '支付金额'

-- ❌ 坏命名
id               -- 不知道谁的 ID
status           -- 什么状态？订单状态还是支付状态？
c_time           -- 缩写不明，created 还是 changed？
amount           -- 什么金额？什么单位？
```

### 2.4 索引命名

```sql
-- 主键: pk_<表名简写>
-- 唯一索引: uk_<表名简写>_<字段1>[_<字段2>]
-- 普通索引: idx_<表名简写>_<字段1>[_<字段2>]

-- ✅ 好命名
pk_user_profile               -- 主键
uk_user_profile_mobile        -- 手机号唯一索引
idx_order_main_user_id_create_time  -- user_id + create_time 联合索引

-- ❌ 坏命名
PRIMARY                       -- 不标准
index_1                       -- 无信息量
order_idx                     -- 前缀而非后缀
```

### 2.5 视图与函数命名

```sql
-- 视图: v_<业务含义>
v_sales_daily_summary          -- 日销售汇总视图
v_active_user_7d               -- 7日活跃用户视图

-- 自定义函数: fn_<动词>_<宾语>
fn_format_phone_number         -- 手机号格式化
fn_calculate_age               -- 年龄计算

-- 存储过程: proc_<动词>_<宾语>
proc_sync_daily_report         -- 日报同步
```

---

## 三、表设计规范：渐进式披露

> 设计思想：就像文件系统中 `ls` 看有哪些文件、`stat` 看对象卡片、`read` 才打开内容。表设计应当让使用者在不同粒度上逐步了解数据，而非一次性暴露所有复杂度。

### 3.1 字段顺序原则

```sql
-- 字段顺序: 主键 → 业务键 → 核心属性 → 关联字段 → 扩展字段 → 审计字段

-- ✅ 规范排列
CREATE TABLE dwd_trade_order_detail (
    id              BIGINT       NOT NULL AUTO_INCREMENT  COMMENT '自增主键',
    order_no        VARCHAR(32)  NOT NULL                 COMMENT '订单编号',
    customer_id     BIGINT       NOT NULL                 COMMENT '客户ID',
    order_status    TINYINT      NOT NULL DEFAULT 0       COMMENT '订单状态: 0-待支付 1-已支付 2-已取消',
    product_id      BIGINT       DEFAULT NULL             COMMENT '商品ID',
    sku_id          BIGINT       DEFAULT NULL             COMMENT 'SKU ID',
    pay_amt         DECIMAL(18,2) DEFAULT 0.00            COMMENT '支付金额(元)',
    discount_amt    DECIMAL(18,2) DEFAULT 0.00            COMMENT '优惠金额(元)',
    ext_json        JSON         DEFAULT NULL             COMMENT '扩展字段(JSON)',
    create_by       VARCHAR(64)  NOT NULL                 COMMENT '创建人',
    create_time     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_by       VARCHAR(64)  DEFAULT NULL             COMMENT '更新人',
    update_time     DATETIME     DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_order_detail_order_no (order_no),
    KEY idx_order_detail_customer_id_create_time (customer_id, create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='交易订单明细表';
```

### 3.2 数据类型选择

| 数据类别 | 推荐类型 | 禁止类型 | 原因 |
|---------|---------|---------|------|
| 主键ID | `BIGINT` | `INT` | 防止溢出，统一口径 |
| 业务编号 | `VARCHAR(N)` | `INT` | 编号不参与数学运算 |
| 金额 | `DECIMAL(18,2)` | `FLOAT/DOUBLE` | 精度无损，分或元 |
| 精确金额 | `BIGINT` (单位:分) | — | 整数运算最快，无浮点误差 |
| 日期 | `DATE` | `VARCHAR` | 可索引，可计算 |
| 时间戳 | `DATETIME(3)` | `TIMESTAMP` | 2038问题，毫秒精度 |
| 布尔标记 | `TINYINT` | `BOOLEAN` | 跨引擎兼容性好 |
| 枚举类型 | `TINYINT` + 注释 | `ENUM` | 扩展困难，ALTER代价大 |
| 文本(短) | `VARCHAR(N)` | `TEXT` | 可索引，内存表友好 |
| 文本(长) | `TEXT` / `MEDIUMTEXT` | `VARCHAR(超大)` | 65535 字节限制 |
| JSON/扩展 | `JSON` | `VARCHAR` 存 JSON | 原生 JSON 函数支持 |
| 哈希值 | `CHAR(32)` | `VARCHAR(32)` | 定长更适合索引 |
| IP 地址 | `INT UNSIGNED` / `VARBINARY(16)` | `VARCHAR(15)` | INET_ATON/IPv6 |

### 3.3 冗余与规范化的平衡

```
┌──────────────────────────────────────────────────────┐
│  设计决策树                                          │
│                                                     │
│  这个字段会频繁 JOIN 查询吗？                        │
│  ├─ 是 → 考虑适度冗余（宽表）                        │
│  └─ 否 → 保持规范化                                  │
│                                                     │
│  这个冗余字段的长度/大小可控吗？                      │
│  ├─ 是 → 可以冗余                                    │
│  └─ 否 → 保持外键关联                                │
│                                                     │
│  冗余数据的更新频率？                                │
│  ├─ 低频（日级）→ 冗余问题不大                       │
│  └─ 高频（实时）→ 必须关联表 + 合理索引              │
└──────────────────────────────────────────────────────┘
```

```sql
-- ✅ 适度冗余：高频查询的维度字段嵌到事实表
CREATE TABLE dws_sales_daily (
    product_id   BIGINT NOT NULL,
    product_name VARCHAR(128) NOT NULL,   -- 冗余，避免每次 JOIN 商品表
    category_id  BIGINT NOT NULL,
    category_name VARCHAR(64) NOT NULL,   -- 冗余，避免 JOIN 类目表
    sales_amt    DECIMAL(18,2),
    order_cnt    BIGINT,
    PRIMARY KEY (product_id, stat_date)
);

-- 代价说明：product_name/category_name 变更时需要同步更新
-- 决策前提：这些字段变更频率极低（月级），且查询频率极高（每次报表都要）
```

### 3.4 分区设计

```sql
-- 分区字段规则:
-- 1. 使用 DATE 或 DATETIME 类型，不拼字符串
-- 2. 分区键必须是主键或唯一索引的一部分
-- 3. 分区粒度以日/月为主，单分区数据量控制在 5000 万行以内

-- ✅ 按日期分区（日级）
ALTER TABLE dwd_trade_order_detail
PARTITION BY RANGE (TO_DAYS(order_date)) (
    PARTITION p20260701 VALUES LESS THAN (TO_DAYS('2026-07-02')),
    PARTITION p20260702 VALUES LESS THAN (TO_DAYS('2026-07-03')),
    ...
    PARTITION p_future VALUES LESS THAN MAXVALUE
);

-- ✅ 按日期分区（月级）
ALTER TABLE dws_sales_daily
PARTITION BY RANGE (TO_DAYS(stat_date)) (
    PARTITION p202601 VALUES LESS THAN (TO_DAYS('2026-02-01')),
    PARTITION p202602 VALUES LESS THAN (TO_DAYS('2026-03-01')),
    ...
);
```

### 3.5 字符集与排序规则

| 场景 | 字符集 | 排序规则 | 说明 |
|------|--------|---------|------|
| 通用业务表 | `utf8mb4` | `utf8mb4_general_ci` | 兼容 emoji，大小写不敏感 |
| 密码/Token | `utf8mb4` | `utf8mb4_bin` | 大小写敏感 |
| 纯英文日志 | `latin1` | `latin1_swedish_ci` | 节省空间 |

---

## 四、SQL 编写规范：Token 经济

> 设计思想：每多读一段无关数据、每多一次错误查询、每多一轮工具调用，都在消耗"token"。SQL 编写同理——每个多余的 `SELECT *`、每个不必要的 JOIN、每条被拉到应用层才过滤的数据，都在消耗计算资源和工程师的认知预算。

### 4.1 格式化规范

```sql
-- ──────────────────────────────────────────────────────
-- 功能: 查询近7天各品类销售额TOP10
-- 作者: zhangsan
-- 创建: 2026-07-05
-- 变更: 2026-07-05 初始版本
-- ──────────────────────────────────────────────────────

-- ✅ 规范格式：关键字大写，缩进对齐，每行一个字段

SELECT                                              -- 关键字独占行
    c.category_name                                 -- 字段缩进4空格
    , o.product_name                                -- 逗号前置，便于增减
    , SUM(o.pay_amt)       AS total_sales_amt       -- AS 别名
    , COUNT(DISTINCT o.customer_id) AS buyer_cnt    -- 聚合 + 别名
FROM dwd_trade_order_detail o                       -- 一行 FROM，表别名
INNER JOIN dim_product p                            -- JOIN 缩进对齐
    ON o.product_id = p.product_id                  -- ON 条件缩进
INNER JOIN dim_category c
    ON p.category_id = c.category_id
WHERE o.order_date >= DATE_SUB(CURRENT_DATE, INTERVAL 7 DAY)
    AND o.order_status = 1                          -- 已支付
    AND o.is_deleted_flag = 0                       -- 未删除
GROUP BY c.category_name                            -- GROUP BY 字段
    , o.product_name
HAVING SUM(o.pay_amt) > 0                           -- 过滤聚合结果
ORDER BY total_sales_amt DESC                       -- 排序用别名
LIMIT 10                                            -- 必须 LIMIT
;
```

### 4.2 SELECT 规范

```sql
-- ❌ 禁止 SELECT *
SELECT * FROM dwd_trade_order_detail;

-- ✅ 显式列出字段
SELECT id, order_no, customer_id, order_status, pay_amt, create_time
FROM dwd_trade_order_detail;

-- 原因:
-- 1. 表结构变更（加列/删列）不会破坏你的查询
-- 2. 只需要 5 个字段时不拖回全部 30 个字段，节省 IO 和内存
-- 3. 代码可读性：一眼就知道取了哪些字段
-- 4. 索引覆盖更可预测
```

### 4.3 WHERE 条件编写

```sql
-- ✅ 好的 WHERE：高效过滤，利用索引
SELECT ...
FROM dwd_trade_order_detail
WHERE order_date = '2026-07-05'                     -- 等值条件放前面（索引优先）
    AND order_status IN (1, 2)                      -- IN 优于多个 OR
    AND customer_id = 12345                         -- 精确匹配
    AND pay_amt > 0                                 -- 范围条件放后面
LIMIT 100
;

-- ❌ 差的 WHERE：函数包裹索引列
SELECT ...
FROM dwd_trade_order_detail
WHERE DATE(order_date) = '2026-07-05'               -- 函数包裹，索引失效
    AND (order_status = 1 OR order_status = 2)      -- 多个 OR，可用 IN 简化
    AND pay_amt + discount_amt > 100                -- 表达式计算，索引失效
;

-- ✅ 正确的时间范围写法
WHERE order_date >= '2026-07-05 00:00:00'
    AND order_date <  '2026-07-06 00:00:00'         -- 左闭右开，语义清晰
;
```

### 4.4 JOIN 规范

```sql
-- ✅ 推荐：显式 JOIN + ON 条件
SELECT ...
FROM dwd_trade_order_detail o
INNER JOIN dim_product p ON o.product_id = p.product_id
LEFT  JOIN dim_sku s    ON o.sku_id = s.sku_id
    AND s.is_deleted_flag = 0                       -- LEFT JOIN 过滤条件放 ON
WHERE o.order_date = '2026-07-05'
    AND o.order_status = 1                          -- 主表过滤条件放 WHERE
;

-- ❌ 禁止：隐式 JOIN（逗号连接）
SELECT ...
FROM dwd_trade_order_detail o, dim_product p         -- 禁止
WHERE o.product_id = p.product_id;

-- JOIN 类型选择指南
-- INNER JOIN: 两表都必须有匹配
-- LEFT  JOIN: 保留左表所有行，右表无匹配补 NULL
-- 避免 RIGHT JOIN，统一用 LEFT JOIN 改写
-- 避免 CROSS JOIN，如有需要显式书写并注释原因
```

### 4.5 子查询与 CTE

```sql
-- ✅ 复杂查询用 CTE：分步表达，每个步骤有名字，降低认知负担

WITH
-- 步骤 1：定位目标客户群（渐进式披露：先找到 cohort）
target_customers AS (
    SELECT DISTINCT customer_id
    FROM dwd_trade_order_detail
    WHERE order_date BETWEEN '2026-06-01' AND '2026-06-30'
        AND order_status = 1
        AND pay_amt > 100
),
-- 步骤 2：获取目标客户近30天行为（搜索限定范围：只看这批客户）
recent_behavior AS (
    SELECT
        o.customer_id
        , o.product_id
        , COUNT(*)        AS buy_cnt
        , SUM(o.pay_amt)  AS total_spend
    FROM dwd_trade_order_detail o
    INNER JOIN target_customers t ON o.customer_id = t.customer_id
    WHERE o.order_date >= DATE_SUB(CURRENT_DATE, INTERVAL 30 DAY)
        AND o.order_status = 1
    GROUP BY o.customer_id, o.product_id
)
-- 步骤 3：汇总输出（下推操作：一次聚合完成）
SELECT
    p.product_name
    , COUNT(DISTINCT rb.customer_id) AS customer_cnt
    , SUM(rb.buy_cnt)                AS total_sales_cnt
    , SUM(rb.total_spend)            AS total_sales_amt
FROM recent_behavior rb
LEFT JOIN dim_product p ON rb.product_id = p.product_id
GROUP BY p.product_name
ORDER BY total_sales_amt DESC
LIMIT 20
;

-- ❌ 避免：深层嵌套子查询
SELECT ...
FROM (
    SELECT ...
    FROM (
        SELECT ...                    -- 超过 3 层，认知负担爆炸
        FROM ...
    ) t1
    JOIN (
        SELECT ...
        FROM ...
    ) t2 ON ...
) t3
;
```

### 4.6 CASE WHEN 规范

```sql
-- ✅ 格式清晰
SELECT
    order_no
    , CASE
        WHEN pay_amt < 100    THEN '小额'
        WHEN pay_amt < 1000   THEN '中额'
        WHEN pay_amt < 10000  THEN '大额'
        ELSE '超大额'
    END AS amount_level
    , CASE order_status
        WHEN 0 THEN '待支付'
        WHEN 1 THEN '已支付'
        WHEN 2 THEN '已取消'
        ELSE '未知'
    END AS status_name
FROM dwd_trade_order_detail
;
```

### 4.7 聚合函数规范

```sql
-- ✅ 统计总行数用 COUNT(*)
SELECT COUNT(*) FROM dwd_trade_order_detail;

-- ✅ 统计非 NULL 值用 COUNT(字段名)
SELECT COUNT(pay_amt) FROM dwd_trade_order_detail;

-- ✅ 去重统计用 COUNT(DISTINCT 字段)
SELECT COUNT(DISTINCT customer_id) FROM dwd_trade_order_detail;

-- ✅ SUM 注意 NULL 处理
SELECT COALESCE(SUM(pay_amt), 0) FROM dwd_trade_order_detail WHERE ...;

-- ✅ 除法防零
SELECT
    CASE
        WHEN SUM(pay_amt) = 0 THEN 0
        ELSE ROUND(SUM(discount_amt) / SUM(pay_amt) * 100, 2)
    END AS discount_rate
FROM ...
;
```

---

## 五、查询优化规范：下推操作

> 设计思想：过滤、排序、LIMIT、字段投影——这些操作应该"下推"到数据库引擎完成，在一次查询调用中解决，而不是拉数据到应用层再处理。每少一次 round-trip，就少一次上下文回灌和重新计费。

### 5.1 避免 N+1 查询

```sql
-- ❌ 反模式：N+1 查询
-- 应用层伪代码
-- for customer in customers:
--     SELECT order_cnt FROM orders WHERE customer_id = customer.id

-- ✅ 一次查询获取全部
SELECT customer_id, COUNT(*) AS order_cnt
FROM dwd_trade_order_detail
WHERE customer_id IN (1, 2, 3, ..., 1000)
    AND order_date >= '2026-06-01'
GROUP BY customer_id
;

-- ✅ 或用 JOIN 替代循环
SELECT c.customer_id, c.customer_name, COALESCE(o.order_cnt, 0) AS order_cnt
FROM dim_customer c
LEFT JOIN (
    SELECT customer_id, COUNT(*) AS order_cnt
    FROM dwd_trade_order_detail
    WHERE order_date >= '2026-06-01'
    GROUP BY customer_id
) o ON c.customer_id = o.customer_id
;
```

### 5.2 GROUP BY 与 DISTINCT 选择

```sql
-- ✅ 需要聚合（COUNT/SUM/AVG）→ GROUP BY
SELECT customer_id, COUNT(*) AS order_cnt
FROM dwd_trade_order_detail
GROUP BY customer_id;

-- ✅ 仅去重 → DISTINCT
SELECT DISTINCT customer_id
FROM dwd_trade_order_detail
WHERE order_date = '2026-07-05';

-- ❌ 用 GROUP BY 做去重（语义不清）
SELECT customer_id                                    -- 没有聚合函数
FROM dwd_trade_order_detail
GROUP BY customer_id;                                 -- 应改为 DISTINCT
```

### 5.3 UNION 规范

```sql
-- ✅ UNION ALL（不去重，性能好）用于明确无重复的场景
SELECT customer_id FROM active_customers_20260701
UNION ALL
SELECT customer_id FROM active_customers_20260702;

-- ✅ UNION（去重）用于可能有重复的场景
SELECT customer_id FROM online_orders
UNION
SELECT customer_id FROM offline_orders;

-- 原则：能确认不重复就用 UNION ALL，不确定且需要去重才用 UNION
```

### 5.4 窗口函数优于自连接

```sql
-- ✅ 窗口函数：一次扫描完成
SELECT
    customer_id
    , order_no
    , pay_amt
    , ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY pay_amt DESC) AS rank_no
    , SUM(pay_amt) OVER (PARTITION BY customer_id) AS customer_total_amt
    , pay_amt / NULLIF(SUM(pay_amt) OVER (PARTITION BY customer_id), 0) AS amt_ratio
FROM dwd_trade_order_detail
WHERE order_date = '2026-07-05'
;

-- ❌ 自连接实现同样功能（两次扫描）
SELECT
    a.customer_id
    , a.order_no
    , a.pay_amt
    , COUNT(DISTINCT b.order_no) AS rank_no         -- 性能差
FROM dwd_trade_order_detail a
LEFT JOIN dwd_trade_order_detail b
    ON a.customer_id = b.customer_id
    AND b.pay_amt >= a.pay_amt
GROUP BY a.customer_id, a.order_no, a.pay_amt
;
```

### 5.5 分页查询优化

```sql
-- ✅ 游标分页（大数据量）：利用主键索引
SELECT id, order_no, customer_id, pay_amt, create_time
FROM dwd_trade_order_detail
WHERE id > 1000000                                    -- 上次最后一条的 ID
    AND order_date = '2026-07-05'
ORDER BY id ASC
LIMIT 100
;

-- ❌ OFFSET 分页（大偏移量时性能差）
SELECT *
FROM dwd_trade_order_detail
WHERE order_date = '2026-07-05'
ORDER BY create_time DESC
LIMIT 100 OFFSET 100000;                              -- 跳过 10 万行，白白扫描
```

### 5.6 避免 SELECT DISTINCT 滥用

```sql
-- ❌ DISTINCT 掩盖数据问题
SELECT DISTINCT customer_id, customer_name             -- 如果有重复说明数据/查询有问题
FROM dwd_trade_order_detail;

-- ✅ 先诊断重复原因，再对症处理
-- 1. 检查 JOIN 是否导致了笛卡尔积
-- 2. 检查是否缺少 WHERE 条件
-- 3. 确实需要去重时，明确注释原因
SELECT customer_id, customer_name
FROM dwd_trade_order_detail
WHERE ...                                              -- 精确过滤
GROUP BY customer_id, customer_name;                  -- 或明确用 GROUP BY
```

---

## 六、索引规范：搜索可限定范围

> 设计思想：就像文件系统中 `grep` 可以全局发现、也可以在特定目录内精确提取。索引让数据库能够在限定范围内快速定位数据，避免全表扫描这种 "全局 grep"。

### 6.1 索引创建决策

```
┌──────────────────────────────────────────────────────────┐
│  建索引检查清单                                          │
│                                                          │
│  □ 这个字段在 WHERE 条件中频繁出现吗？                    │
│  □ 这个字段在 JOIN ... ON 中作为关联键吗？               │
│  □ 这个字段在 ORDER BY / GROUP BY 中吗？                 │
│  □ 这个字段的区分度高吗？（> 10% 去重率才值得建索引）    │
│  □ 这个字段的值分布均匀吗？（避免倾斜严重的列）           │
│  □ 表的写入频率如何？（高频写入的表少建索引）             │
│  □ 现有查询的执行计划显示全表扫描了吗？                   │
│  □ 联合索引的字段顺序最优吗？（遵循最左前缀原则）         │
└──────────────────────────────────────────────────────────┘
```

### 6.2 索引设计原则

```sql
-- 1. 等值条件 → 范围条件 → 排序条件：按此顺序建联合索引
-- 查询: WHERE status = 1 AND create_time > '2026-07-01' ORDER BY update_time
-- 索引: (status, create_time, update_time)

CREATE INDEX idx_order_main_status_time ON dwd_trade_order_detail (order_status, create_time, update_time);

-- 2. 覆盖索引：让查询只走索引不读数据行
-- 查询: SELECT customer_id, order_no FROM ... WHERE customer_id = ?
-- 索引: (customer_id, order_no) — 直接从索引返回，避免回表

CREATE INDEX idx_order_main_customer_cover ON dwd_trade_order_detail (customer_id, order_no);

-- 3. 前缀索引：长字符串字段只用前缀建索引
CREATE INDEX idx_product_name_prefix ON dim_product (product_name(20));

-- 4. 避免冗余索引
-- (A, B) 是最左前缀 → (A) 是冗余的，不需要单独建
-- 有 (A, B) 和 (A, C) → 考虑合为 (A, B, C) 如果查询模式允许

-- 5. 单表索引数不超过 5-6 个
-- 每个索引都会拖慢 INSERT/UPDATE/DELETE
```

### 6.3 索引失效场景（必须避免）

```sql
-- ❌ 索引失效 1: 函数包裹索引列
WHERE DATE(create_time) = '2026-07-05'        -- 改为范围条件
WHERE LEFT(order_no, 4) = '2026'              -- 改为 LIKE '2026%' 或前缀列

-- ❌ 索引失效 2: 隐式类型转换
WHERE customer_id = '12345'                    -- customer_id 是 BIGINT，'12345' 是字符串
-- MySQL 优化器可能仍能处理，但 PostgreSQL 等引擎会失效，统一写成:
WHERE customer_id = 12345

-- ❌ 索引失效 3: LIKE 前置通配符
WHERE order_no LIKE '%5678'                   -- 无法使用索引
WHERE order_no LIKE '2026%'                   -- ✅ 可以使用索引

-- ❌ 索引失效 4: 联合索引不满足最左前缀
INDEX idx_a_b_c (a, b, c)
WHERE b = 1 AND c = 2                         -- ❌ 跳过了 a
WHERE a = 1 AND c = 2                         -- ✅ 用了 a，c 不走索引但 a 走

-- ❌ 索引失效 5: OR 连接不同字段
WHERE a = 1 OR b = 2                          -- 对 a 和 b 可能分别走索引，但不是最优
-- 优化: 考虑 UNION ALL
SELECT ... WHERE a = 1
UNION ALL
SELECT ... WHERE b = 2 AND a != 1
```

### 6.4 索引监控

```sql
-- MySQL: 检查未使用的索引
SELECT
    object_schema
    , object_name
    , index_name
FROM performance_schema.table_io_waits_summary_by_index_usage
WHERE index_name IS NOT NULL
    AND count_star = 0
ORDER BY object_schema, object_name;

-- 定期清理长期不用的索引，减少写入开销
```

---

## 七、元数据与注释：Catalog 体系

> 设计思想：文件系统中 `ls` 列出内容、`stat` 查看详情、`catalog` 查看可查询字段。数据库同样需要一套完善的"目录系统"——注释、数据字典、元数据视图，使任何开发者都能在 30 秒内理解一张表的结构和用途。

### 7.1 表注释（必须）

```sql
-- ✅ 每张表必须有 COMMENT，说明业务含义和数据粒度
CREATE TABLE dwd_trade_order_detail (
    ...
) COMMENT '交易订单明细表 - 每条记录代表一个订单行项，按 order_date 分区';
```

### 7.2 字段注释（必须）

```sql
-- ✅ 每个字段必须有 COMMENT
-- 枚举字段必须列出所有取值及含义
-- 金额字段必须注明单位

CREATE TABLE dwd_trade_order_detail (
    order_status  TINYINT NOT NULL DEFAULT 0
        COMMENT '订单状态: 0-待支付 1-已支付 2-部分退款 3-全额退款 4-已取消',
    pay_amt       DECIMAL(18,2) DEFAULT 0.00
        COMMENT '实际支付金额(元)，含运费，不含税',
    ext_json      JSON DEFAULT NULL
        COMMENT '扩展字段: {"channel":"渠道","campaign_id":"活动ID"}',
    ...
);
```

### 7.3 数据字典（建议生成）

每个项目应维护自动生成的数据字典，包含：

| 表名 | 表说明 | 字段名 | 字段类型 | 字段说明 | 是否必填 | 示例值 |
|------|--------|--------|---------|---------|---------|--------|
| dwd_trade_order_detail | 订单明细 | order_no | VARCHAR(32) | 订单编号 | Y | ORD20260705001 |
| dwd_trade_order_detail | 订单明细 | pay_amt | DECIMAL(18,2) | 支付金额(元) | Y | 299.00 |
| dwd_trade_order_detail | 订单明细 | order_status | TINYINT | 0-待支付 1-已支付 2-取消 | Y | 1 |

### 7.4 SQL 文件中注释规范

```sql
-- ──────────────────────────────────────────────────────
-- [文件头] 每个 SQL 文件开头必须包含以下信息
-- ──────────────────────────────────────────────────────
-- 文件名: daily_sales_report.sql
-- 功能描述: 日销售汇总报表，按品类/商品维度聚合销售数据
-- 输入表: dwd_trade_order_detail, dim_product, dim_category
-- 输出表: tdm_sales_daily_summary
-- 执行频率: 每日凌晨 02:00
-- 依赖: 上游表需在 01:30 前完成
-- 作者: zhangsan
-- 创建: 2026-07-05
-- 变更记录:
--   2026-07-05  zhangsan  初始版本
--   2026-07-10  lisi      增加优惠金额维度
-- ──────────────────────────────────────────────────────

-- 步骤说明：每个复杂 SQL 段加注释说明意图
-- Step 1: 获取近30天已支付订单

WITH paid_orders AS (
    SELECT ...
    FROM dwd_trade_order_detail
    WHERE order_date >= DATE_SUB(CURRENT_DATE, INTERVAL 30 DAY)
        AND order_status = 1
)
-- Step 2: 关联维度表获取商品和品类名称
-- Step 3: 按品类汇总并排序
...
;
```

---

## 八、数据分层规范：两层架构

> 设计思想：底层继续使用数据库负责可靠性和结构化查询，上层维护元数据、路径、视图，给使用者一个友好的 workspace。数据分层本质上就是为数据仓库构建"文件系统形态的工作空间"。

### 8.1 标准分层架构

```
┌──────────────────────────────────────────────────────────────┐
│                    数据应用层 TDM                             │
│              (数据集市，面向具体业务场景)                      │
│    tdm_sales_daily | tdm_user_portrait | tdm_activity_report  │
└──────────────────────────────────────────────────────────────┘
                              ↑
┌──────────────────────────────────────────────────────────────┐
│             数据汇总层 DWS + 数据维度层 DIM                    │
│        (轻度汇总 + 公共维度，跨业务复用)                       │
│    dws_trade_user_1d | dim_customer | dim_product             │
└──────────────────────────────────────────────────────────────┘
                              ↑
┌──────────────────────────────────────────────────────────────┐
│                    数据明细层 DWD                             │
│          (业务过程明细，基于维度建模)                          │
│      dwd_trade_order_detail | dwd_payment_transaction         │
└──────────────────────────────────────────────────────────────┘
                              ↑
┌──────────────────────────────────────────────────────────────┐
│                    原始数据层 ODS                             │
│       (贴源层，结构与源系统一致，含增量/全量标记)              │
│        ods_crm_customer | ods_erp_inventory                   │
└──────────────────────────────────────────────────────────────┘
```

### 8.2 各层职责与规范

```sql
-- ── ODS 层 ──
-- 职责: 贴源存储，不做清洗转换
-- 必须字段: etl_time (加载时间), src_system (来源系统), data_version (数据版本)

CREATE TABLE ods_crm_customer (
    id               BIGINT       NOT NULL COMMENT '源系统主键',
    customer_name    VARCHAR(128) COMMENT '客户名称',
    mobile           VARCHAR(32)  COMMENT '手机号',
    -- ... 其他源字段，保持与源系统一致 ...
    etl_time         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'ETL加载时间',
    src_system       VARCHAR(32)  NOT NULL DEFAULT 'CRM' COMMENT '来源系统',
    data_version     VARCHAR(32)  COMMENT '数据版本号(取自增量日志)',
    PRIMARY KEY (id, etl_time)    -- ODS支持多版本
);

-- ── DWD 层 ──
-- 职责: 清洗、去重、标准化，基于维度建模
-- 必须: 每条记录代表一个业务事实，粒度明确

CREATE TABLE dwd_trade_order_detail (
    -- 见前文：三、表设计规范 章节
);

-- ── DIM 层 ──
-- 职责: 维度表，缓慢变化维管理
-- 必须: 包含维度的最新状态和历史快照

CREATE TABLE dim_customer (
    customer_id      BIGINT       NOT NULL COMMENT '客户ID',
    customer_name    VARCHAR(128) COMMENT '客户名称',
    city             VARCHAR(64)  COMMENT '所在城市',
    register_date    DATE         COMMENT '注册日期',
    is_deleted_flag  TINYINT      DEFAULT 0 COMMENT '是否删除',
    create_time      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time      DATETIME     DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (customer_id)
);

-- ── DWS 层 ──
-- 职责: 轻度汇总，面向主题
-- 必须: 按天/周/月粒度，每个汇总表有明确的聚合维度和粒度

CREATE TABLE dws_trade_user_1d (
    customer_id      BIGINT       NOT NULL COMMENT '客户ID',
    stat_date        DATE         NOT NULL COMMENT '统计日期',
    order_cnt        BIGINT       DEFAULT 0 COMMENT '下单数',
    pay_amt          DECIMAL(18,2) DEFAULT 0.00 COMMENT '支付金额(元)',
    discount_amt     DECIMAL(18,2) DEFAULT 0.00 COMMENT '优惠金额(元)',
    last_order_time  DATETIME     COMMENT '最后下单时间',
    PRIMARY KEY (customer_id, stat_date)
) COMMENT '用户日度交易汇总 - 每条记录代表一个用户在某一天的总交易情况';

-- ── TDM 层 ──
-- 职责: 面向应用，直出报表
-- 必须: 表名体现业务场景，字段名接近业务术语

CREATE TABLE tdm_sales_daily_report (
    stat_date        DATE         NOT NULL COMMENT '统计日期',
    category_name    VARCHAR(64)  NOT NULL COMMENT '品类名称',
    product_name     VARCHAR(128) NOT NULL COMMENT '商品名称',
    sales_amt        DECIMAL(18,2) COMMENT '销售额(元)',
    order_cnt        BIGINT       COMMENT '订单数',
    buyer_cnt        BIGINT       COMMENT '购买人数',
    avg_order_amt    DECIMAL(18,2) COMMENT '客单价(元)',
    PRIMARY KEY (stat_date, category_name, product_name)
) COMMENT '日销售报表 - 直接用于BI展示，无需再加工';
```

### 8.3 视图：Workspace 封装

```sql
-- 视图的作用: 为不同使用场景提供定制的 workspace 视图
--    减少 Schema 复杂度，提供精准的"目录视图"

-- 财务视角：只看已支付订单
CREATE VIEW v_finance_paid_orders AS
SELECT
    order_no
    , customer_id
    , pay_amt
    , create_time
FROM dwd_trade_order_detail
WHERE order_status = 1
    AND is_deleted_flag = 0;

-- 运营视角：当日活跃订单大盘
CREATE VIEW v_ops_order_dashboard AS
SELECT
    order_status
    , COUNT(*)   AS order_cnt
    , SUM(pay_amt) AS total_amt
FROM dwd_trade_order_detail
WHERE order_date = CURRENT_DATE
    AND is_deleted_flag = 0
GROUP BY order_status;

-- 原则上: 视图不做复杂 JOIN 和聚合，复杂逻辑沉到 DWS/TDM 层
```

---

## 九、审计追溯规范：行号溯源

> 设计思想：审计、debug、事故分析都需要「证据在哪一行」。行号是最天然的引用方式。在数据库中，主键 + 审计字段 + 时间戳就是"行号"——确保每条记录可追溯、可定位、可还原。

### 9.1 审计字段模板

```sql
-- 每张业务表必须包含以下审计字段
-- DWD/DWS/DIM/TDM 层统一使用此模板

CREATE TABLE xxx (
    -- ... 业务字段 ...

    -- 审计字段（必须）
    is_deleted_flag  TINYINT      NOT NULL DEFAULT 0
        COMMENT '删除标记: 0-未删除 1-已删除',
    create_by        VARCHAR(64)  NOT NULL
        COMMENT '创建人/系统名称',
    create_time      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
        COMMENT '创建时间',
    update_by        VARCHAR(64)  DEFAULT NULL
        COMMENT '最后更新人',
    update_time      DATETIME     DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP
        COMMENT '最后更新时间',

    -- ETL 相关（数仓专用）
    etl_time         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
        COMMENT 'ETL处理时间',
    etl_batch_id     VARCHAR(64)  COMMENT 'ETL批次号，关联调度日志'
);
```

### 9.2 软删除规范

```sql
-- 原则: 业务数据不物理删除，统一使用软删除
-- 约定: is_deleted_flag = 0 为有效，1 为已删除

-- ✅ 软删除（标记删除）
UPDATE dim_product
SET is_deleted_flag = 1
    , update_by = 'admin'
    , update_time = NOW()
WHERE product_id = 12345;

-- ❌ 禁止物理删除
-- DELETE FROM dim_product WHERE product_id = 12345;

-- 所有查询必须包含 is_deleted_flag 过滤
SELECT ...
FROM dim_product
WHERE category_id = 100
    AND is_deleted_flag = 0;                     -- ← 必须
```

### 9.3 变更日志表

```sql
-- 对于关键配置表或敏感数据，建立变更日志表
CREATE TABLE audit_change_log (
    id              BIGINT       NOT NULL AUTO_INCREMENT,
    table_name      VARCHAR(64)  NOT NULL COMMENT '变更表名',
    record_id       BIGINT       NOT NULL COMMENT '变更记录ID',
    field_name      VARCHAR(64)  NOT NULL COMMENT '变更字段',
    old_value       TEXT         COMMENT '变更前值',
    new_value       TEXT         COMMENT '变更后值',
    change_by       VARCHAR(64)  NOT NULL COMMENT '变更人',
    change_time     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '变更时间',
    change_reason   VARCHAR(256) COMMENT '变更原因',
    PRIMARY KEY (id),
    KEY idx_change_log_table_record (table_name, record_id),
    KEY idx_change_log_time (change_time)
) COMMENT '数据变更审计日志';
```

### 9.4 数据血缘

```sql
-- 数据血缘: 每条数据都能回答「从哪里来」
-- 方式一: 在 DWD/DWS 表中记录源表引用

CREATE TABLE dws_trade_user_1d (
    ...
    -- 血缘字段
    src_table    VARCHAR(128) COMMENT '源数据表: dwd_trade_order_detail'
    , src_filter VARCHAR(256) COMMENT '源数据过滤条件: order_status=1'
    ...
);

-- 方式二: 维护独立的数据血缘表
CREATE TABLE meta_data_lineage (
    target_table    VARCHAR(128) NOT NULL COMMENT '目标表',
    target_field    VARCHAR(64)  COMMENT '目标字段',
    source_table    VARCHAR(128) NOT NULL COMMENT '源表',
    source_field    VARCHAR(64)  COMMENT '源字段',
    transform_logic TEXT         COMMENT '转换逻辑',
    PRIMARY KEY (target_table, target_field, source_table, source_field)
);
```

---

## 十、变更与版本管理

> 设计思想：文件系统中的文件有版本历史，Git 有 commit log。数据库 Schema 变更同样需要版本化管理——Schema 即代码，纳入 Git 管理。

### 10.1 Schema 版本管理

```
项目目录结构:
├── migrations/
│   ├── V1.0.0__init_schema.sql
│   ├── V1.0.1__add_order_remark_field.sql
│   ├── V1.1.0__create_payment_table.sql
│   └── V1.2.0__add_index_order_detail.sql
├── ddl/
│   ├── 01_ods/
│   │   └── ods_crm_customer.sql
│   ├── 02_dwd/
│   │   └── dwd_trade_order_detail.sql
│   ├── 03_dws/
│   │   └── dws_trade_user_1d.sql
│   └── 04_ads/
│       └── tdm_sales_daily_report.sql
├── dml/
│   ├── daily_report.sql
│   └── weekly_summary.sql
└── README.md
```

### 10.2 变更脚本规范

```sql
-- 文件名: V1.0.1__add_order_remark_field.sql
-- 描述: 为订单明细表增加备注字段
-- 作者: zhangsan
-- 日期: 2026-07-05
-- 关联需求: REQ-2026-0042

-- ========== 正向变更 ==========
ALTER TABLE dwd_trade_order_detail
ADD COLUMN order_remark VARCHAR(512) DEFAULT NULL COMMENT '订单备注';

-- ========== 回滚（必须提供）==========
-- ALTER TABLE dwd_trade_order_detail DROP COLUMN order_remark;
```

### 10.3 变更原则

| 类型 | 原则 | 说明 |
|------|------|------|
| 新增字段 | 加在最后 | 新增字段始终追加在表末尾 |
| 新增字段 | 必须有默认值 | 避免历史数据出现 NULL |
| 修改字段 | 宽进严出 | 扩大类型可，缩小类型需验证数据 |
| 删除字段 | 先标记废弃 | 先标记 `_deprecated`，两版本后再删 |
| 重命名 | 不支持 | 新增 + 废弃旧字段 |
| 删除表 | 先迁数据再删 | 确保无下游依赖 |

---

## 十一、安全规范

### 11.1 SQL 注入防护

```sql
-- ❌ 绝对禁止：字符串拼接 SQL（应用层）
-- String sql = "SELECT * FROM user WHERE name = '" + userName + "'";

-- ✅ 参数化查询（应用层）
-- PreparedStatement ps = conn.prepareStatement("SELECT * FROM user WHERE name = ?");
-- ps.setString(1, userName);

-- ✅ 存储过程内使用参数化
CREATE PROCEDURE proc_get_user(IN p_username VARCHAR(64))
BEGIN
    SELECT * FROM dim_customer WHERE customer_name = p_username;
END;
```

### 11.2 权限管理

```sql
-- 最小权限原则
-- 只读用户
GRANT SELECT ON dwd_trade_order_detail TO 'readonly_user'@'%';

-- ETL 用户（需写入）
GRANT SELECT, INSERT, UPDATE, DELETE ON dwd_trade_order_detail TO 'etl_user'@'%';

-- 分析师用户（只能查聚合层，不能碰明细）
GRANT SELECT ON dws_trade_user_1d TO 'analyst_user'@'%';

-- ❌ 禁止 GRANT ALL ON *.* — 禁止全局权限
```

### 11.3 敏感数据处理

```sql
-- 手机号脱敏视图
CREATE VIEW v_customer_safe AS
SELECT
    customer_id
    , customer_name
    , CONCAT(LEFT(mobile, 3), '****', RIGHT(mobile, 4)) AS mobile_masked  -- 手机脱敏
    , city
FROM dim_customer
WHERE is_deleted_flag = 0;

-- 身份证、银行卡号等敏感字段在 ODS 层存储后，DWD 层应脱敏处理
-- 密码字段必须加密存储（bcrypt / SHA-256 + salt）
```

---

## 附录：反模式清单

### A1. 绝对禁止的 SQL 写法

| 反模式 | 问题 | 正确做法 |
|--------|------|----------|
| `SELECT *` | 表结构变更时炸，浪费 IO | 显式列出字段 |
| 隐式 JOIN (`FROM a, b`) | 易产生笛卡尔积，可读性差 | 显式 `JOIN ... ON` |
| 函数包裹索引列 | 索引失效 | 改写为范围条件 |
| `WHERE 1=1` | 无意义条件，暴露拼接漏洞 | 去掉或改用动态条件框架 |
| `INSERT` 不写字段名 | 表结构变更时炸 | 显式列出字段 |
| `DELETE` 不加 `WHERE` | 删全表 | 必须加 `WHERE`，或明确 `TRUNCATE` |
| `TRUNCATE` 生产表 | 不可恢复 | 先备份，再操作 |
| `BIGINT` 与 `VARCHAR` 隐式比较 | 索引可能失效 | 显式类型转换，或统一类型 |
| `ORDER BY RAND()` | 全表扫描 + 排序，性能灾难 | 用 `TABLESAMPLE` 或应用层随机 |
| `LIMIT 超大数 OFFSET` | 大偏移量扫描大量无用行 | 游标分页 |

### A2. 常见设计错误

| 错误 | 后果 | 纠正 |
|------|------|------|
| 用 `VARCHAR` 存一切 | 无法校验，索引效率低 | 选择精确的数据类型 |
| 用 `FLOAT` 存金额 | 精度丢失，对账不平 | 用 `DECIMAL` 或 `BIGINT(分)` |
| 用 `ENUM` 存状态 | 扩展要改表结构 | 用 `TINYINT` + 注释 |
| 不用外键也不加索引 | JOIN 性能灾难 | 对外键字段建索引 |
| 单表字段超过 50 个 | 行过大，缓存效率低 | 垂直拆分 |
| 不设主键 | 无法唯一定位记录 | 每表必须有主键 |
| 主键用业务字段 | 业务变更主键要改，牵连所有关联表 | 用无意义自增 ID 或雪花 ID |
| 无脑建索引 | 写入性能下降 | 按需建索引，定期清理 |
| NULL 值无注释 | 不知道 NULL 的含义 | NULL 必须在 COMMENT 中说明含义 |

---

## 版本记录

| 版本 | 日期 | 作者 | 变更内容 |
|------|------|------|---------|
| V1.0 | 2026-07-05 | WorkBuddy | 初始版本，基于文件系统设计思想构建 |

---

*本文档的设计思想源自：文件系统形态的接口哲学——渐进式披露、路径即句柄、搜索限定范围、下推操作、行号追溯、两层架构、降低认知负担。*
*底层数据存储的可靠性由数据库保证，而上层 workspace 视图的可浏览、可搜索、可引用、可审计性——由本规范体系来保障。*
