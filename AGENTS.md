# AGENTS.md — AI Agent 使用指南

> 任何 AI 编码助手（Cursor、Copilot、Claude Code、Aider 等）打开本项目后都会自动读取此文件。

---

## 项目性质

这是一个 **SQL 数仓工程规范骨架**。分为两层：

| 层级 | 位置 | 含义 | 操作策略 |
|------|------|------|---------|
| 框架层 | `spec/` `scripts/` `AGENTS.md` `README.md` | 通用规范，不随项目变 | 原则上只读 |
| 工程层 | `ddl/` `dml/` `docs/` `catalog.md` | 具体项目的表和 SQL | 可任意修改 |

---

## 理解项目的标准流程

每次对话开始或接收新任务时，按以下顺序逐步理解项目：

### Step 1 — ls（全局概览）
读 `README.md`，理解项目整体结构和规范体系。

### Step 2 — stat（表级发现）
读 `catalog.md`，了解有哪些表、每张表的业务含义和层次归属。

### Step 3 — grep（精准定位）
根据任务涉及的表面，搜索 `spec/` 中相关规范章节和 `ddl/` 中的表结构。

### Step 4 — read（按需深入）
只打开当前任务真正需要的文件，不全文加载无关节、不 SELECT *。

### Step 5 — 产出
基于前四步建立的心智地图，编写 SQL、修改 DDL、或给出建议。

---

## 工具脚本

```bash
# 从原始 SQL 文件自动提取表结构并生成 catalog.md 草稿
python3 scripts/analyze_sql.py <目录或文件路径>

# 同时输出 JSON 供程序化处理
python3 scripts/analyze_sql.py <路径> --output catalog.json
```

---

## 关键约定

1. **所有表名全小写、下划线分隔**（`dwd_trade_order_detail`）
2. **层次前缀**：ods_ / dwd_ / dim_ / dws_ / tdm_
3. **每张表必须有 COMMENT 和审计字段**（create_time, update_time）
4. **金额用 DECIMAL(18,2) 或 BIGINT(分)，禁止 FLOAT**
5. **禁止 SELECT ***，必须显式列出字段
6. **禁止软删除外的物理删除**
7. **复杂查询用 CTE 分步表达**，降低认知负担
8. **一次查询做完一件事**，下推到数据库层，不拉回应用层再处理

---

## 用户偏好

- 用户没有时间回答细节问题。主动推断，只确认关键决策。
- 收到原始 SQL 代码时，先用 `scripts/analyze_sql.py` 分析，生成结构化摘要，再提问。
- 框架层文件（spec/）默认不动，除非用户明确说"修改规范"。
