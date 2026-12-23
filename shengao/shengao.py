#!/usr/bin/env python3
# Copyright (C) 2026 刘俊彦（字镇朴）
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# 本文件是 注意到.中国 的一部分。
#
# 本程序是自由软件：你可以再分发之和/或依照自由软件基金会发布的
# GNU Affero 通用公共许可证修改之，无论是版本 3 许可证，还是（按你的决定）
# 任何以后版本。
#
# 发布本程序是希望它能有用，但是并无保障；甚至连可销售和符合某个
# 特定目的都不保证。请参看 GNU Affero 通用公共许可证，了解详情。
#
# 你应该随程序获得一份 GNU Affero 通用公共许可证的复本。如果没有，请看
# 本目录的 LICENSE.txt 或 <https://www.gnu.org/licenses/>。

"""神镐批注工具：列出、检查、撤走 Logseq Markdown 里的可撤销审稿批注。"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

ANNOTATION_RE = re.compile(r"[ \t]*==【神镐·(?:事实|语义)】(?:(?!==).)*==")
CHILD_RE = re.compile(r"^[ \t]*-[ \t]+==【神镐·(?:事实|语义)】(?:(?!==).)*==[ \t]*$")
FIND_RE = re.compile(r"==【神镐·(事实|语义)】(.*?)==")


def markdown_files(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(p for p in path.glob("*.md") if p.is_file()))
        elif path.is_file():
            files.append(path)
        else:
            raise SystemExit(f"找不到文件：{raw}")
    return files


def annotation_rows(path: Path) -> list[tuple[int, str, str]]:
    rows: list[tuple[int, str, str]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        for match in FIND_RE.finditer(line):
            rows.append((number, match.group(1), match.group(2).strip()))
    return rows


def read_text(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    return text, "bom" if bom else "utf-8"


def write_text(path: Path, text: str, encoding: str) -> None:
    mode = stat.S_IMODE(path.stat().st_mode)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def clean_file(path: Path, backup: bool, dry_run: bool) -> int:
    text, encoding = read_text(path)
    lines = text.splitlines()
    kept: list[str] = []
    removed = 0
    for line in lines:
        if CHILD_RE.match(line):
            removed += 1
            continue
        stripped, count = ANNOTATION_RE.subn("", line)
        if count:
            removed += count
            line = stripped.rstrip()
        kept.append(line)
    if removed and not dry_run:
        if backup:
            shutil.copy2(path, path.with_name(path.name + ".bak"))
        trailing = "\n" if text.endswith("\n") else ""
        write_text(path, "\n".join(kept) + trailing, encoding)
    return removed


def cmd_list(args: argparse.Namespace) -> int:
    found = 0
    for path in markdown_files(args.paths):
        rows = annotation_rows(path)
        found += len(rows)
        for number, mode, message in rows:
            print(f"{path}:{number}: [{mode}] {message}")
    if not found:
        print("没有神镐批注。")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    found = 0
    for path in markdown_files(args.paths):
        rows = annotation_rows(path)
        found += len(rows)
        for number, mode, message in rows:
            print(f"{path}:{number}: [{mode}] {message}")
    if found:
        print(f"神镐还有 {found} 条批注没修；先处理并用 clean 撤走，别让审稿耐久爆掉，再同步/发布。")
        return 1
    print("神镐耐久满格：没有批注，可以同步/发布。")
    return 0


def cmd_clean(args: argparse.Namespace) -> int:
    total = 0
    for path in markdown_files(args.paths):
        removed = clean_file(path, args.backup, args.dry_run)
        total += removed
        action = "将撤走" if args.dry_run else "已撤走"
        print(f"{path}: {action} {removed} 条神镐批注")
    if args.dry_run:
        print(f"共将撤走 {total} 条（未写入）。")
    else:
        print(f"共撤走 {total} 条。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="列出、检查、撤走神镐审稿批注")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="列出批注和行号")
    list_parser.add_argument("paths", nargs="+", help="md 文件或包含 md 的目录")
    list_parser.set_defaults(func=cmd_list)

    check_parser = sub.add_parser("check", help="发前耐久检查；还有批注时返回非 0")
    check_parser.add_argument("paths", nargs="+", help="md 文件或包含 md 的目录")
    check_parser.set_defaults(func=cmd_check)

    clean_parser = sub.add_parser("clean", help="撤走全部神镐批注")
    clean_parser.add_argument("paths", nargs="+", help="md 文件或包含 md 的目录")
    clean_parser.add_argument("--backup", action="store_true", help="写入前并存一份 .bak")
    clean_parser.add_argument("--dry-run", action="store_true", help="只统计，不写文件")
    clean_parser.set_defaults(func=cmd_clean)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
