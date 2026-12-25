#!/usr/bin/env python3
# Copyright (C) 2026 刘俊彦（字镇朴）
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# 本文件是 神镐（shengao）技能的一部分；源项目为 注意到.中国。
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

"""神镐原声的原型播放器/触发短语匹配器。"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIO = HERE / "shengao-shout.mp3"
TRIGGERS = (
    "发前审一下",
    "审稿",
    "神镐",
    "哎呀，我的神镐",
    "哎呀我的神镐",
    "AI，我的神镐",
    "AI我的神镐",
    "AI，我的审稿",
    "AI我的审稿",
    "哇！哇！我的神镐",
    "哇哇我的神镐",
    "我的神镐",
    "我镐爆了",
    "你们懂我镐爆了的痛吗",
    "别让神镐爆了",
    "钛镐了",
)
NORMALIZE_RE = re.compile(r"[\s，。！？、；：,.!?;:\"'“”‘’（）()\[\]【】《》<>—…\-]+")
TRIGGERS_NORMALIZED = tuple(
    sorted(((p, NORMALIZE_RE.sub("", p).lower()) for p in TRIGGERS), key=lambda item: len(item[1]), reverse=True)
)


def normalize(text: str) -> str:
    return NORMALIZE_RE.sub("", text).lower()


def match(text: str) -> str | None:
    normalized = normalize(text)
    for raw, needle in TRIGGERS_NORMALIZED:
        if needle and needle in normalized:
            return raw
    return None


def choose_player() -> list[str] | None:
    candidates = [
        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"],
        ["mpv", "--no-video", "--really-quiet"],
        ["mpg123", "-q"],
        ["paplay"],
        ["afplay"],
    ]
    for cmd in candidates:
        if shutil.which(cmd[0]):
            return cmd
    return None


def play() -> int:
    if not AUDIO.is_file():
        print(f"找不到原声文件：{AUDIO}", file=sys.stderr)
        return 1
    player = choose_player()
    if player is None:
        print(f"找不到本机播放器；音频在：{AUDIO}")
        return 2
    try:
        subprocess.Popen(
            [*player, str(AUDIO)],
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError as exc:
        print(f"播放失败：{exc}", file=sys.stderr)
        return 2
    print(f"神镐原声：{AUDIO}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="播放/匹配神镐原声。")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("play", help="播放原声")
    match_parser = sub.add_parser("match", help="检查一句文字是否命中触发短语；命中则播放")
    match_parser.add_argument("text", nargs="*", help="要匹配的文字；省略则从标准输入读取")
    match_parser.add_argument("--no-play", action="store_true", help="只匹配，不播放")
    sub.add_parser("phrases", help="列出触发短语")
    args = parser.parse_args()
    if args.command in (None, "play"):
        return play()
    if args.command == "phrases":
        print("\n".join(TRIGGERS))
        return 0
    text = " ".join(args.text) if args.text else sys.stdin.read()
    hit = match(text)
    if hit is None:
        print("没有匹配到神镐触发短语。")
        return 1
    print(f"匹配：{hit}")
    return 0 if args.no_play else play()


if __name__ == "__main__":
    raise SystemExit(main())
