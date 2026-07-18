#!/usr/bin/env python3
"""
[INPUT]: 依赖调研输出目录中的 research-report.md 与 research-handoff.json
[OUTPUT]: 对外提供报告结构、官方/外部来源配额、链接、引用关系与必需字段校验结果
[POS]: ai-product-deep-research 的完成门禁，被 SKILL.md 在扩展调研包交付前调用
[PROTOCOL]: 变更时更新此头部，然后检查 CLAUDE.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


REQUIRED_REPORT_MARKERS = (
    "## 1. 产品基本信息",
    "## 2. 三分钟认识产品",
    "## 3. 市场、赛道与产品位置",
    "## 4. 核心功能与第一次使用流程",
    "## 5. 用户、痛点与实践场景",
    "## 6. 竞品与核心差异",
    "## 7. 推荐测试方向",
    "## 8. 资料总结表格",
    "### A. 官方来源",
    "### B. 外部文章",
    "### C. 外部视频",
    "## 9. 建议优先顺序",
    "## 10. 当前资料缺口",
    "| 资料标题（链接） | 发布时间 | 它如何介绍这个产品 | 对测评的参考价值 |",
)

ECOSYSTEMS = {"domestic-led", "overseas-led", "global-mixed"}
SOURCE_TYPES = {"official", "video", "article", "community"}
CONTENT_ACCESS = {"full", "partial", "transcript", "metadata_only"}
FINDING_STATUS = {"verified", "official_claim", "user_signal", "hypothesis"}
DATE_RE = re.compile(r"^\d{4}(?:-\d{2}(?:-\d{2})?)?$")


def is_http_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def require_keys(obj: Any, keys: tuple[str, ...], path: str, errors: list[str]) -> None:
    if not isinstance(obj, dict):
        errors.append(f"{path} 必须是对象")
        return
    for key in keys:
        if key not in obj:
            errors.append(f"{path}.{key} 缺失")


def validate_report(path: Path, errors: list[str]) -> None:
    if not path.is_file():
        errors.append(f"缺少文件: {path.name}")
        return
    text = path.read_text(encoding="utf-8")
    for marker in REQUIRED_REPORT_MARKERS:
        if marker not in text:
            errors.append(f"research-report.md 缺少: {marker}")


def validate_source_identity(source: dict[str, Any], path: str, errors: list[str]) -> tuple[str | None, str | None]:
    source_id = source.get("id")
    url = source.get("url")
    if not nonempty_string(source_id):
        errors.append(f"{path}.id 必须是非空字符串")
        source_id = None
    if not is_http_url(url):
        errors.append(f"{path}.url 不是有效 HTTP(S) URL")
        url = None
    for field in ("title", "summary", "editorial_value"):
        if not nonempty_string(source.get(field)):
            errors.append(f"{path}.{field} 必须是非空字符串")
    return source_id, url


def validate_source_fields(source: dict[str, Any], path: str, errors: list[str]) -> None:
    if source.get("source_type") not in SOURCE_TYPES:
        errors.append(f"{path}.source_type 非法")
    if source.get("content_access") not in CONTENT_ACCESS:
        errors.append(f"{path}.content_access 非法")
    for field in ("core_functions", "use_cases", "timestamps"):
        if not isinstance(source.get(field), list):
            errors.append(f"{path}.{field} 必须是数组")
    if not isinstance(source.get("engagement"), dict):
        errors.append(f"{path}.engagement 必须是对象")


def validate_source_dates(source: dict[str, Any], path: str, errors: list[str]) -> None:
    published_at = source.get("published_at")
    if published_at is not None and (
        not isinstance(published_at, str) or not DATE_RE.fullmatch(published_at)
    ):
        errors.append(f"{path}.published_at 格式应为 YYYY、YYYY-MM、YYYY-MM-DD 或 null")
    accessed_at = source.get("accessed_at")
    if not isinstance(accessed_at, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", accessed_at):
        errors.append(f"{path}.accessed_at 格式应为 YYYY-MM-DD")


def register_unique(value: str | None, seen: set[str], label: str, errors: list[str]) -> None:
    if not value:
        return
    if value in seen:
        errors.append(f"{label} 重复: {value}")
    else:
        seen.add(value)


def validate_source_item(
    source: Any, index: int, ids: set[str], urls: set[str], errors: list[str]
) -> None:
    path = f"sources[{index}]"
    required = (
        "id", "title", "url", "source_type", "platform", "published_at",
        "accessed_at", "content_access", "engagement", "summary",
        "core_functions", "use_cases", "editorial_value", "timestamps",
    )
    require_keys(source, required, path, errors)
    if not isinstance(source, dict):
        return
    source_id, url = validate_source_identity(source, path, errors)
    register_unique(source_id, ids, "来源 id", errors)
    register_unique(url, urls, "来源 URL", errors)
    validate_source_fields(source, path, errors)
    validate_source_dates(source, path, errors)


def validate_sources(data: dict[str, Any], errors: list[str], warnings: list[str]) -> set[str]:
    sources = data.get("sources")
    if not isinstance(sources, list):
        errors.append("sources 必须是数组")
        return set()

    ids: set[str] = set()
    urls: set[str] = set()
    for index, source in enumerate(sources):
        validate_source_item(source, index, ids, urls, errors)

    return ids


def validate_external_coverage(
    data: dict[str, Any], errors: list[str], warnings: list[str]
) -> None:
    sources = data.get("sources") if isinstance(data.get("sources"), list) else []
    gaps = data.get("coverage_gaps") if isinstance(data.get("coverage_gaps"), list) else []
    gap_areas = {
        item.get("area") for item in gaps
        if isinstance(item, dict) and nonempty_string(item.get("area"))
    }
    requirements = (
        ("article", "external_article", "外部文章"),
        ("video", "external_video", "外部视频"),
    )
    for source_type, gap_area, label in requirements:
        count = sum(
            1 for source in sources
            if isinstance(source, dict) and source.get("source_type") == source_type
        )
        if count >= 5:
            continue
        message = f"{label}仅有 {count} 个，默认最低要求为 5 个"
        if gap_area in gap_areas:
            warnings.append(f"{message}；已在 coverage_gaps 记录缺口")
        else:
            errors.append(f"{message}；请补充来源或记录 coverage_gaps.area={gap_area}")


def validate_refs(items: Any, label: str, source_ids: set[str], errors: list[str]) -> None:
    if not isinstance(items, list):
        errors.append(f"{label} 必须是数组")
        return
    for index, item in enumerate(items):
        path = f"{label}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} 必须是对象")
            continue
        refs = item.get("source_ids")
        if not isinstance(refs, list):
            errors.append(f"{path}.source_ids 必须是数组")
            continue
        missing = sorted(set(refs) - source_ids)
        if missing:
            errors.append(f"{path}.source_ids 引用不存在来源: {', '.join(missing)}")


def load_handoff(path: Path, errors: list[str]) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"research-handoff.json 无法解析: {exc}")
        return None
    if not isinstance(data, dict):
        errors.append("research-handoff.json 顶层必须是对象")
        return None
    return data


def validate_meta_product(data: dict[str, Any], errors: list[str]) -> None:
    meta = data.get("meta")
    product = data.get("product")
    require_keys(meta, ("researched_at", "content_ecosystem", "ecosystem_rationale", "source_count"), "meta", errors)
    require_keys(product, ("name", "official_url", "company", "category", "one_line_positioning"), "product", errors)
    if isinstance(meta, dict):
        if meta.get("content_ecosystem") not in ECOSYSTEMS:
            errors.append("meta.content_ecosystem 非法")
        if not nonempty_string(meta.get("ecosystem_rationale")):
            errors.append("meta.ecosystem_rationale 必须是非空字符串")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(meta.get("researched_at", ""))):
            errors.append("meta.researched_at 格式应为 YYYY-MM-DD")
    if isinstance(product, dict):
        if not nonempty_string(product.get("name")):
            errors.append("product.name 必须是非空字符串")
        if not is_http_url(product.get("official_url")):
            errors.append("product.official_url 不是有效 HTTP(S) URL")
        if not nonempty_string(product.get("one_line_positioning")):
            errors.append("product.one_line_positioning 必须是非空字符串")


def validate_finding_item(
    finding: Any, index: int, metadata_only: set[str], errors: list[str]
) -> None:
    if not isinstance(finding, dict):
        return
    label = f"key_findings[{index}]"
    require_keys(finding, ("id", "dimension", "text", "status", "source_ids"), label, errors)
    status = finding.get("status")
    refs = finding.get("source_ids")
    if status not in FINDING_STATUS:
        errors.append(f"{label}.status 非法")
    if status != "hypothesis" and isinstance(refs, list) and not refs:
        errors.append(f"{label} 非 hypothesis 发现必须引用来源")
    if status != "hypothesis" and isinstance(refs, list) and refs and set(refs).issubset(metadata_only):
        errors.append(f"{label} 不能只由 metadata_only 来源支撑")


def validate_findings(data: dict[str, Any], source_ids: set[str], errors: list[str]) -> None:
    findings = data.get("key_findings")
    sources = data.get("sources") if isinstance(data.get("sources"), list) else []
    metadata_only = {
        source.get("id") for source in sources
        if isinstance(source, dict) and source.get("content_access") == "metadata_only"
    }
    validate_refs(findings, "key_findings", source_ids, errors)
    if isinstance(findings, list):
        for index, finding in enumerate(findings):
            validate_finding_item(finding, index, metadata_only, errors)


def validate_tests(data: dict[str, Any], source_ids: set[str], errors: list[str], warnings: list[str]) -> None:
    tests = data.get("recommended_tests")
    validate_refs(tests, "recommended_tests", source_ids, errors)
    if not isinstance(tests, list):
        return
    for index, test in enumerate(tests):
        require_keys(
            test,
            ("id", "title", "rationale", "suggested_input", "observe", "source_ids"),
            f"recommended_tests[{index}]",
            errors,
        )
    if not (2 <= len(tests) <= 5):
        warnings.append("recommended_tests 建议保持 2–5 项")


def validate_root(data: dict[str, Any], errors: list[str]) -> None:
    require_keys(
        data,
        (
            "meta", "product", "market_context", "key_findings", "sources",
            "recommended_tests", "unverified_claims", "coverage_gaps",
        ),
        "root",
        errors,
    )


def validate_supporting_lists(data: dict[str, Any], source_ids: set[str], errors: list[str]) -> None:
    validate_refs(data.get("market_context"), "market_context", source_ids, errors)
    validate_refs(data.get("unverified_claims"), "unverified_claims", source_ids, errors)
    gaps = data.get("coverage_gaps")
    if not isinstance(gaps, list):
        errors.append("coverage_gaps 必须是数组")
        return
    for index, gap in enumerate(gaps):
        require_keys(gap, ("area", "detail"), f"coverage_gaps[{index}]", errors)
        if isinstance(gap, dict):
            for field in ("area", "detail"):
                if not nonempty_string(gap.get(field)):
                    errors.append(f"coverage_gaps[{index}].{field} 必须是非空字符串")


def validate_handoff(path: Path, errors: list[str], warnings: list[str]) -> None:
    if not path.is_file():
        errors.append(f"缺少文件: {path.name}")
        return
    data = load_handoff(path, errors)
    if data is None:
        return
    validate_root(data, errors)
    validate_meta_product(data, errors)
    source_ids = validate_sources(data, errors, warnings)
    sources = data.get("sources") if isinstance(data.get("sources"), list) else []
    meta = data.get("meta")
    if isinstance(meta, dict) and meta.get("source_count") != len(sources):
        errors.append("meta.source_count 与 sources 实际数量不一致")
    validate_findings(data, source_ids, errors)
    validate_tests(data, source_ids, errors, warnings)
    validate_supporting_lists(data, source_ids, errors)
    validate_external_coverage(data, errors, warnings)


def run_validation(bundle_dir: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    if not bundle_dir.is_dir():
        errors.append(f"输出目录不存在: {bundle_dir}")
    else:
        validate_report(bundle_dir / "research-report.md", errors)
        validate_handoff(bundle_dir / "research-handoff.json", errors, warnings)
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 ai-product-deep-research 调研包")
    parser.add_argument("bundle_dir", type=Path, help="包含 report 与 handoff 的输出目录")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = parser.parse_args()

    result = run_validation(args.bundle_dir.expanduser().resolve())
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("PASS" if result["ok"] else "FAIL")
        for warning in result["warnings"]:
            print(f"WARN: {warning}")
        for error in result["errors"]:
            print(f"ERROR: {error}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
