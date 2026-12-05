"""Run cleaning rules over a CSV and build a data-quality report."""
from __future__ import annotations

import csv
import re
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .rules import RULES, collapse_spaces


@dataclass
class Result:
    clean_rows: list[dict] = field(default_factory=list)
    review_rows: list[dict] = field(default_factory=list)
    columns: list[str] = field(default_factory=list)
    rows_in: int = 0
    exact_duplicates: int = 0
    key_duplicates: int = 0
    changed_cells: Counter = field(default_factory=Counter)
    issues: Counter = field(default_factory=Counter)
    blank_before: Counter = field(default_factory=Counter)
    blank_after: Counter = field(default_factory=Counter)


def _issue_kind(issue: str) -> str:
    """Group issues by kind: drop the quoted value so 'invalid email 'x'' -> 'invalid email'."""
    return re.sub(r"\s+", " ", re.sub(r"'[^']*'", "", issue)).strip()


def normalize_header(name: str) -> str:
    return collapse_spaces(name).lower().replace(" ", "_").replace("-", "_")


def load_schema(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        schema = json.load(f)
    unknown = {t for t in schema["columns"].values() if t not in RULES}
    if unknown:
        raise ValueError(f"Unknown rule type(s) in schema: {sorted(unknown)}")
    return schema


def clean_rows(rows: list[dict], schema: dict) -> Result:
    res = Result(rows_in=len(rows))
    col_types: dict = schema["columns"]
    key = schema.get("key")
    keep = schema.get("keep_latest_by")
    res.columns = list(col_types.keys())

    # 1. Remove exact duplicate rows (same raw values after trimming).
    seen_raw = set()
    unique = []
    for row in rows:
        sig = tuple(collapse_spaces(row.get(c, "")).lower() for c in res.columns)
        if sig in seen_raw:
            res.exact_duplicates += 1
            continue
        seen_raw.add(sig)
        unique.append(row)

    # 2. Clean each field and collect issues.
    cleaned = []
    for row in unique:
        out, row_issues = {}, []
        for col, rule_name in col_types.items():
            raw = row.get(col, "") or ""
            if not collapse_spaces(raw):
                res.blank_before[col] += 1
            value, issue = RULES[rule_name](raw)
            if value != raw:
                res.changed_cells[col] += 1
            if not value:
                res.blank_after[col] += 1
            if issue:
                row_issues.append(f"{col}: {issue}")
                res.issues[f"{col}: {_issue_kind(issue)}"] += 1
            out[col] = value
        cleaned.append((out, row_issues))

    # 3. Resolve duplicates on the business key, keeping the most recent row.
    if key:
        best: dict = {}
        order = []
        for out, issues in cleaned:
            k = out.get(key, "").upper()
            out[key] = k
            if k not in best:
                best[k] = (out, issues)
                order.append(k)
                continue
            res.key_duplicates += 1
            if keep and out.get(keep, "") > best[k][0].get(keep, ""):
                best[k] = (out, issues)
        cleaned = [best[k] for k in order]

    for out, issues in cleaned:
        if issues:
            res.review_rows.append({**out, "issues": "; ".join(issues)})
        else:
            res.clean_rows.append(out)
    return res


def read_csv(path: str | Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        reader.fieldnames = [normalize_header(h) for h in reader.fieldnames or []]
        return list(reader)


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def report_markdown(res: Result, source_name: str) -> str:
    rows_out = len(res.clean_rows) + len(res.review_rows)
    lines = [
        f"# Data quality report: {source_name}",
        "",
        "## Summary",
        "",
        "| Measure | Count |",
        "| --- | ---: |",
        f"| Rows read | {res.rows_in} |",
        f"| Exact duplicate rows removed | {res.exact_duplicates} |",
        f"| Duplicate keys merged (kept latest) | {res.key_duplicates} |",
        f"| Rows out | {rows_out} |",
        f"| Clean rows | {len(res.clean_rows)} |",
        f"| Rows flagged for review | {len(res.review_rows)} |",
        "",
        "## Changes by column",
        "",
        "| Column | Cells standardized | Blank before | Blank after |",
        "| --- | ---: | ---: | ---: |",
    ]
    for col in res.columns:
        lines.append(f"| {col} | {res.changed_cells[col]} | {res.blank_before[col]} | {res.blank_after[col]} |")
    lines += ["", "## Issues needing review", ""]
    if res.issues:
        lines += ["| Issue | Rows |", "| --- | ---: |"]
        for issue, n in res.issues.most_common():
            lines.append(f"| {issue} | {n} |")
    else:
        lines.append("None. Every row passed.")
    lines += [
        "",
        "Rows with issues are kept, not deleted: see `needs_review.csv`, where the `issues` column says what to fix.",
        "",
    ]
    return "\n".join(lines)


def run(input_path: str | Path, schema_path: str | Path, out_dir: str | Path) -> Result:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    schema = load_schema(schema_path)
    res = clean_rows(read_csv(input_path), schema)
    write_csv(out / "clean.csv", res.clean_rows, res.columns)
    write_csv(out / "needs_review.csv", res.review_rows, res.columns + ["issues"])
    (out / "quality_report.md").write_text(report_markdown(res, Path(input_path).name), encoding="utf-8")
    return res
