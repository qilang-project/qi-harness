#!/usr/bin/env python3
"""Verify documentation, version parity, facade exports, example paths, and repo hygiene for qi-harness."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def check_version_parity(errors: list[str]) -> None:
    qi_toml = (ROOT / "qi.toml").read_text(encoding="utf-8")
    m = re.search(r'^版本\s*=\s*"([^"]+)"', qi_toml, re.MULTILINE)
    if not m:
        errors.append("qi.toml: missing 版本 field")
        return
    version = m.group(1)

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    if version not in readme:
        errors.append(f"README.md: missing current version {version}")

    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    if f'version: "{version}"' not in skill:
        errors.append(f'SKILL.md: frontmatter version does not match "{version}"')


def check_no_deprecated_model(errors: list[str]) -> None:
    scan_files = [
        ROOT / "README.md",
        ROOT / "SKILL.md",
        *sorted((ROOT / "src").rglob("*.qi")),
        *sorted((ROOT / "examples").rglob("*.qi")),
        *sorted((ROOT / "docs").rglob("*.md")),
    ]
    for path in scan_files:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if "deepseek-chat" in text:
            errors.append(
                f"{path.relative_to(ROOT)}: contains deprecated model name 'deepseek-chat' (use 'deepseek-flash')"
            )


def check_exports_resolve(errors: list[str]) -> None:
    all_modules = {p.stem for p in (ROOT / "src").rglob("*.qi")}
    export_files = [ROOT / "Harness.qi", *sorted((ROOT / "src" / "facades").glob("*.qi"))]
    for path in export_files:
        text = path.read_text(encoding="utf-8")
        for mod in re.findall(r"公开\s+导入\s+Harness\.([^\s;:{]+)", text):
            if mod not in all_modules:
                errors.append(
                    f"{path.relative_to(ROOT)}: re-exports missing module 'Harness.{mod}'"
                )


def check_api_matrix_parity(errors: list[str]) -> None:
    matrix = (ROOT / "docs" / "api-matrix.md").read_text(encoding="utf-8")
    for facade_file in sorted((ROOT / "src" / "facades").glob("*.qi")):
        facade_name = facade_file.stem
        actual = set(
            re.findall(
                r"公开\s+导入\s+Harness\.([^\s;:{]+)",
                facade_file.read_text(encoding="utf-8"),
            )
        )
        m = re.search(
            rf"^\|\s*`Harness\.{re.escape(facade_name)}`\s*\|[^|]*\|([^|]*)\|",
            matrix,
            re.MULTILINE,
        )
        if not m:
            errors.append(f"docs/api-matrix.md: missing table row for Harness.{facade_name}")
            continue
        documented = set(re.findall(r"`([^`]+)`", m.group(1)))
        if documented != actual:
            errors.append(
                f"docs/api-matrix.md: Harness.{facade_name} mismatch: documented={sorted(documented)} vs actual={sorted(actual)}"
            )


def check_markdown_links(errors: list[str]) -> None:
    md_files = [
        ROOT / "README.md",
        ROOT / "SKILL.md",
        ROOT / "docs" / "api-matrix.md",
        ROOT / "examples" / "README.md",
    ]
    link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for md in md_files:
        if not md.exists():
            continue
        text = md.read_text(encoding="utf-8")
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean = target.split("#", 1)[0]
            if not clean:
                continue
            resolved = (md.parent / clean).resolve()
            if not resolved.exists():
                errors.append(f"{md.relative_to(ROOT)}: broken link '{target}'")


def check_example_path_references(errors: list[str]) -> None:
    md_files = [
        ROOT / "README.md",
        ROOT / "SKILL.md",
        *sorted((ROOT / "docs").rglob("*.md")),
    ]
    path_re = re.compile(r"examples/[A-Za-z0-9_\u4e00-\u9fff./-]+")
    for md in md_files:
        if not md.exists():
            continue
        text = md.read_text(encoding="utf-8")
        for ref in path_re.findall(text):
            cleaned = ref.rstrip(".,;:)")
            if not cleaned or cleaned == "examples/":
                continue
            if not (ROOT / cleaned).exists():
                errors.append(f"{md.relative_to(ROOT)}: broken example path '{cleaned}'")


def check_no_build_artifacts(errors: list[str]) -> None:
    for folder in ("src", "examples"):
        artifacts = sorted((ROOT / folder).rglob("*.o"))
        if artifacts:
            errors.append(
                f"{folder}/: found {len(artifacts)} stale .o build artifact(s) (e.g. {artifacts[0].relative_to(ROOT)})"
            )


def main() -> int:
    errors: list[str] = []
    check_version_parity(errors)
    check_no_deprecated_model(errors)
    check_exports_resolve(errors)
    check_api_matrix_parity(errors)
    check_markdown_links(errors)
    check_example_path_references(errors)
    check_no_build_artifacts(errors)

    if errors:
        print("check_docs FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print(
        "check_docs PASSED: version parity, model names, facade exports, api-matrix parity, links, example paths, and artifact hygiene OK."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
