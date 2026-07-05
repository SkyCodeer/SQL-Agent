# SQL 工程开发规范

> 核心设计思想：给 SQL 工程一个「文件系统形态」的工作空间。
>
> —— 渐进式披露 · 路径即句柄 · 搜索可限定范围 · 下推操作 · 行号追溯 · 两层架构 · 降低认知负担

---

## 这是什么

一套开箱即用的 SQL 工程开发规范体系，覆盖命名、建表、写 SQL、建索引、数据分层、审计追溯、变更管理、安全等完整生命周期。

**你可以直接克隆这个仓库作为任何 SQL 项目的起点**——框架已经搭好，往里填 DDL 和 DML 即可。

---

## 5 分钟上手

```bash
# 1. 克隆即用
git clone <this-repo> my-sql-project
cd my-sql-project

# 2. 分析你的 SQL 文件
python3 scripts/analyze_sql.py /path/to/your/sql/files

# 3. 按输出把 DDL 分拣到 ddl/ 对应子目录

# 4. 编辑 catalog.md、docs/glossary.md、docs/data-lineage.md
```

---

## 快速导航

| 我要… | 去看 |
|-------|------|
| 了解设计思想 | [spec/01-设计总纲.md](spec/01-设计总纲.md) |
| 定命名规则 | [spec/02-命名规范.md](spec/02-命名规范.md) |
| 设计表结构 | [spec/03-表设计规范.md](spec/03-表设计规范.md) |
| 写规范的 SQL | [spec/04-SQL编写规范.md](spec/04-SQL编写规范.md) |
| 优化查询性能 | [spec/05-查询优化规范.md](spec/05-查询优化规范.md) |
| 设计索引 | [spec/06-索引规范.md](spec/06-索引规范.md) |
| 写注释和数据字典 | [spec/07-元数据与注释规范.md](spec/07-元数据与注释规范.md) |
| 做数据分层 | [spec/08-数据分层规范.md](spec/08-数据分层规范.md) |
| 设计审计追溯 | [spec/09-审计追溯规范.md](spec/09-审计追溯规范.md) |
| 管理 Schema 变更 | [spec/10-变更与版本管理.md](spec/10-变更与版本管理.md) |
| 安全规范 | [spec/11-安全规范.md](spec/11-安全规范.md) |
| 排雷避坑 | [spec/12-附录-反模式清单.md](spec/12-附录-反模式清单.md) |
| 找表和字段 | [catalog.md](catalog.md) |
| 查业务术语 | [docs/glossary.md](docs/glossary.md) |
| 看完整规范（单文件） | [SQL工程开发规范.md](SQL工程开发规范.md) |

---

## 项目结构

```
├── README.md                    ← 入口
├── AGENTS.md                    ← AI 工具入口（Cursor / Copilot / Claude 等）
├── .gitignore
│
│  ═══════════ 框架层（不随项目变化） ═══════════
│
├── spec/                        ← 规范文件（按章拆分，按需读取）
│   ├── 01-设计总纲.md
│   ├── ...
│   └── 12-附录-反模式清单.md
├── SQL工程开发规范.md            ← 完整规范（编译版，方便全文搜索）
│
│  ═══════════ 工程层（随项目填充） ═══════════
│
├── catalog.md                   ← 数据目录（表清单 + 字段 + 血缘）
├── ddl/                         ← 建表语句
│   ├── 01_ods/  ← 原始数据层
│   ├── 02_dwd/  ← 明细数据层
│   ├── 03_dim/  ← 维度表
│   ├── 04_dws/  ← 汇总数据层
│   └── 05_tdm/  ← 数据应用层
├── dml/                         ← SQL 逻辑
│   ├── etl/     ← 数据加工
│   ├── report/  ← 报表查询
│   └── adhoc/   ← 临时分析
├── docs/
│   ├── glossary.md              ← 业务术语表
│   └── data-lineage.md          ← 数据血缘
│
│  ═══════════ 工具 ═══════════
│
├── scripts/
│   └── analyze_sql.py           ← DDL 解析 → catalog.md 自动生成
│
│  ═══════════ 管理 ═══════════
│
└── versions/                    ← 版本快照
```

---

## 框架层 vs 工程层

| 层级 | 目录 | 规则 |
|------|------|------|
| **框架层** | `spec/`、`SQL工程开发规范.md`、`README.md`、`AGENTS.md`、`scripts/` | 不往里加业务文件 |
| **工程层** | `ddl/`、`dml/`、`docs/`、`catalog.md` | 每个项目自由填充 |

> `spec/` 是宪法，`ddl/` `dml/` 是城市建筑。

---

## 移植指南

### 给人类用

`git clone` 即可。目录结构和文件命名自解释，README.md 就是导航。

### 给 AI Agent / Coding Assistant 用

项目提供了两个 AI 入口文件，支持主流工具自动识别：

- **`AGENTS.md`** — Cursor、Copilot、Claude Code、Aider 等工具会自动读取
- **`README.md`** — 任何能读 Markdown 的工具
- **`catalog.md`** — 表结构速查，Agent 用于"stat"发现阶段
- **`.workbuddy/memory/`** — WorkBuddy 专有项目记忆，其他工具自动忽略

Agent 理解本项目的标准工作流：

```
README.md → catalog.md → 精准搜索相关 spec/ 或 ddl/ → 只读必要文件 → 产出结果
```
