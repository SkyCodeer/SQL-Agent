"""
SQL DDL 解析器 — 从原始 SQL 建表语句中提取结构化信息。

输入: 一个或多个 CREATE TABLE 语句
输出: JSON 格式的表结构摘要，用于自动填充 catalog.md

用法:
    python3 analyze_sql.py <input_dir_or_file> [--output catalog.json]
"""

import re
import json
import sys
import os


def parse_create_table(sql_text: str) -> list[dict]:
    """解析 CREATE TABLE 语句，返回表信息列表"""
    tables = []

    # 匹配 CREATE TABLE ... ( ... ) 的结构
    pattern = re.compile(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
        r"(?:`?(\w+)`?\.)?(?:`?(\w+)`?)\s*"
        r"\(",
        re.IGNORECASE | re.DOTALL,
    )

    # 更宽松的匹配：找到所有 CREATE TABLE
    for m in pattern.finditer(sql_text):
        schema_name = m.group(1)
        table_name = m.group(2)
        start_pos = m.end()

        # 找到匹配的右括号（处理嵌套括号）
        depth = 1
        end_pos = start_pos
        while end_pos < len(sql_text) and depth > 0:
            if sql_text[end_pos] == "(":
                depth += 1
            elif sql_text[end_pos] == ")":
                depth -= 1
            end_pos += 1

        body = sql_text[start_pos : end_pos - 1]

        # 提取 COMMENT
        comment_match = re.search(
            r"COMMENT\s*=\s*'([^']*)'",
            sql_text[end_pos:],
            re.IGNORECASE,
        )
        table_comment = comment_match.group(1) if comment_match else ""

        # 提取字段
        columns = _parse_columns(body)

        # 提取主键
        pk_match = re.search(
            r"PRIMARY\s+KEY\s*\(([^)]+)\)",
            body,
            re.IGNORECASE,
        )
        primary_keys = (
            [c.strip().strip("`") for c in pk_match.group(1).split(",")]
            if pk_match
            else []
        )

        # 提取索引
        indexes = _parse_indexes(body)

        # 提取分区
        partition_match = re.search(
            r"PARTITION\s+BY\s+\S+\s*\([^)]*(\w+)\s*\)",
            sql_text[end_pos:],
            re.IGNORECASE,
        )
        partition_key = partition_match.group(1) if partition_match else ""

        tables.append(
            {
                "schema": schema_name or "",
                "name": table_name,
                "comment": table_comment or "",
                "columns": columns,
                "primary_keys": primary_keys,
                "indexes": indexes,
                "partition_key": partition_key or "",
            }
        )

    return tables


def _parse_columns(body: str) -> list[dict]:
    """解析字段定义"""
    columns = []

    lines = body.split("\n")
    for line in lines:
        line = line.strip()
        if not line or line.startswith("PRIMARY") or line.startswith("KEY") or line.startswith("INDEX") or line.startswith("UNIQUE") or line.startswith("CONSTRAINT") or line.startswith("CHECK") or line.startswith("FOREIGN"):
            continue

        # 提取字段名
        col_match = re.match(r"(?:`?(\w+)`?)\s+(.+)", line)
        if not col_match:
            continue

        col_name = col_match.group(1)
        rest = col_match.group(2).strip().rstrip(",")

        # 提取类型
        type_match = re.match(r"(\w+(?:\(\d+(?:,\d+)?\))?)\s*(.*)", rest)
        col_type = type_match.group(1) if type_match else "UNKNOWN"
        rest_after_type = type_match.group(2) if type_match else rest

        # 提取 COMMENT
        comment_match = re.search(r"COMMENT\s+'([^']*)'", rest_after_type, re.IGNORECASE)
        comment = comment_match.group(1) if comment_match else ""

        # 判断是否 NOT NULL
        nullable = "NOT NULL" not in rest_after_type.upper() or "DEFAULT NULL" in rest_after_type.upper()

        # 提取 DEFAULT
        default_match = re.search(r"DEFAULT\s+([^\s,]+)", rest_after_type, re.IGNORECASE)
        default_val = default_match.group(1) if default_match else ""

        columns.append(
            {
                "name": col_name,
                "type": col_type,
                "nullable": nullable,
                "default": default_val or "",
                "comment": comment or "",
            }
        )

    return columns


def _parse_indexes(body: str) -> list[dict]:
    """解析索引定义"""
    indexes = []

    for m in re.finditer(
        r"(?:UNIQUE\s+)?KEY\s+`?(\w+)`?\s*\(([^)]+)\)",
        body,
        re.IGNORECASE,
    ):
        name = m.group(1)
        cols = [c.strip().strip("`") for c in m.group(2).split(",")]
        idx_type = "UNIQUE" if "UNIQUE" in m.group(0).upper() else "NORMAL"
        indexes.append({"name": name, "columns": cols, "type": idx_type})

    return indexes


def process_directory(path: str) -> list[dict]:
    """递归处理目录下所有 SQL 文件"""
    all_tables = []

    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        tables = parse_create_table(content)
        for t in tables:
            t["_source_file"] = os.path.basename(path)
        all_tables.extend(tables)
    elif os.path.isdir(path):
        for root, _, files in os.walk(path):
            for fname in sorted(files):
                if fname.endswith(".sql"):
                    fpath = os.path.join(root, fname)
                    with open(fpath, "r", encoding="utf-8") as f:
                        content = f.read()
                    tables = parse_create_table(content)
                    rel_path = os.path.relpath(fpath, path)
                    for t in tables:
                        t["_source_file"] = rel_path
                    all_tables.extend(tables)

    return all_tables


def infer_naming_conventions(tables: list[dict]) -> dict:
    """从现有表推断命名约定"""
    if not tables:
        return {}

    prefixes = {"ods_": 0, "dwd_": 0, "dws_": 0, "dim_": 0, "tdm_": 0, "tmp_": 0}
    singular = 0
    plural = 0
    snake_case = 0
    has_audit_fields = 0

    for t in tables:
        name = t["name"]
        for prefix in prefixes:
            if name.startswith(prefix):
                prefixes[prefix] += 1
                break

        if "_" in name:
            snake_case += 1

        cols = [c["name"] for c in t.get("columns", [])]
        if all(f in cols for f in ["create_time", "update_time"]):
            has_audit_fields += 1

    return {
        "layer_prefixes": {k: v for k, v in prefixes.items() if v > 0},
        "snake_case_ratio": f"{snake_case}/{len(tables)}",
        "has_audit_fields_ratio": f"{has_audit_fields}/{len(tables)}",
    }


def generate_catalog_md(tables: list[dict]) -> str:
    """从解析结果生成 catalog.md 内容"""
    lines = [
        "# 数据目录 (自动分析生成)",
        "",
        "> 以下内容由 sql-workspace-bootstrap 从原始 SQL 中自动提取。",
        "> 标注 ⚠️ 的字段需要人工确认。",
        "",
        "## 表清单",
        "",
        "| 表名 | 层次 | 字段数 | 说明 | 主键 | 分区键 | 来源文件 |",
        "|------|------|--------|------|------|--------|---------|",
    ]

    for t in tables:
        name = t["name"]
        # 推断层次
        layer = "❓"
        for prefix in ["ods_", "dwd_", "dws_", "dim_", "tdm_"]:
            if name.startswith(prefix):
                layer = prefix.rstrip("_").upper()
                break

        pk = ", ".join(t.get("primary_keys", [])) or "⚠️ 未检测到"
        pk_str = t.get("partition_key", "") or "—"
        src = t.get("_source_file", "—")

        lines.append(
            f"| {name} | {layer} | {len(t['columns'])} | "
            f"⚠️ {t['comment'][:40] if t['comment'] else '需补充说明'} | "
            f"{pk} | {pk_str} | {src} |"
        )

    lines.extend(
        [
            "",
            "## 关键字段速查",
            "",
            "| 表名 | 字段名 | 类型 | 说明 |",
            "|------|--------|------|------|",
        ]
    )

    # 只列出前 30 个非 id 字段
    count = 0
    for t in tables:
        for c in t.get("columns", []):
            if c["name"] in ("id", "is_deleted_flag", "create_time", "update_time", "create_by", "update_by", "etl_time"):
                continue
            if c.get("comment"):
                lines.append(f"| {t['name']} | {c['name']} | {c['type']} | {c['comment']} |")
                count += 1
                if count >= 30:
                    break
        if count >= 30:
            break

    lines.extend(
        [
            "",
            "## 待确认",
            "",
            "- [ ] 补充每张表的业务含义（COMMENT 列标记 ⚠️ 的行）",
            "- [ ] 确认表之间的血缘关系",
            "- [ ] 确认分层归属是否正确",
            "- [ ] 检查是否有缺失的主键",
        ]
    )

    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 analyze_sql.py <dir_or_file> [--output catalog.json]")
        sys.exit(1)

    path = sys.argv[1]

    if not os.path.exists(path):
        print(f"❌ 路径不存在: {path}")
        sys.exit(1)

    tables = process_directory(path)

    if not tables:
        print("⚠️ 未检测到 CREATE TABLE 语句")
        sys.exit(0)

    print(f"✅ 解析完成: {len(tables)} 张表")
    for t in tables:
        cols = len(t.get("columns", []))
        idxs = len(t.get("indexes", []))
        print(f"   📊 {t['name']}: {cols} 字段, {idxs} 索引, {len(t.get('primary_keys', []))} 主键")

    # 输出 JSON
    if "--output" in sys.argv:
        output_idx = sys.argv.index("--output") + 1
        output_path = sys.argv[output_idx] if output_idx < len(sys.argv) else None
        if output_path:
            result = {
                "tables": tables,
                "conventions": infer_naming_conventions(tables),
            }
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"\n✅ 结构化输出已写入: {output_path}")

    # 生成 catalog.md
    catalog_content = generate_catalog_md(tables)
    print("\n" + "=" * 60)
    print(catalog_content)


if __name__ == "__main__":
    main()
