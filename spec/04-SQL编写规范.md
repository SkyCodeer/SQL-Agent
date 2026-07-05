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

