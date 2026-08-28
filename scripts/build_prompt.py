#!/usr/bin/env python3
"""组装即梦高调留白水彩图文海报提示词，零第三方依赖。"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ARCHIVE = SKILL_DIR / "styles" / "warm-ink-poster.md"
BLOCKS = {
    name: re.compile(rf"```{re.escape(name)}\s*\n(.*?)```", re.DOTALL)
    for name in ("anchor-cn", "text-cn", "negative")
}
MODE_GUIDANCE = {
    "minimal": "上半部采用极简小品：一个主体、一个核心动作、一至两件道具，不画完整环境。",
    "scene": "上半部采用淡彩小场景：只交代与动作有关的局部环境，场景边缘自然消散回白纸，不做满版背景。",
    "object": "上半部采用物件隐喻：以一个物件、植物或一个小组合作为主体，不出现复杂环境。",
}


def load_archive(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise SystemExit(f"风格档案不存在：{path}")
    content = path.read_text(encoding="utf-8")
    result: dict[str, str] = {}
    missing: list[str] = []
    for name, pattern in BLOCKS.items():
        match = pattern.search(content)
        if match:
            result[name] = match.group(1).strip()
        else:
            missing.append(name)
    if missing:
        raise SystemExit(f"风格档案缺少代码块：{', '.join(missing)}")
    return result


def validate_copy(lines: list[str]) -> list[str]:
    cleaned = [line.strip() for line in lines]
    if not 1 <= len(cleaned) <= 3:
        raise SystemExit("正文必须为 1—3 行")
    if any(not line for line in cleaned):
        raise SystemExit("正文不能包含空行")
    if sum(len(line) for line in cleaned) > 34:
        raise SystemExit("正文建议不超过 34 个字符；请先压缩文案")
    return cleaned


def build_prompt(
    archive: dict[str, str], mode: str, scene: str, copy_lines: list[str]
) -> tuple[str, str]:
    scene = scene.strip()
    if not scene:
        raise SystemExit("上半部场景不能为空")
    lines = validate_copy(copy_lines)
    quoted_lines = "；".join(f"第{i + 1}行“{line}”" for i, line in enumerate(lines))
    main = " ".join(
        (
            archive["anchor-cn"],
            MODE_GUIDANCE[mode],
            f"上半部具体画面：{scene}。",
            archive["text-cn"],
            f"正文严格分为{len(lines)}行：{quoted_lines}。",
            "除以上正文外，画面中不得出现任何其他可读文字、签名、日期、二维码、水印或logo。",
        )
    )
    return main, archive["negative"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="组装即梦治愈水墨图文海报提示词")
    parser.add_argument("--scene", required=True, help="上半部具体画面：主体、动作、道具和情绪")
    parser.add_argument("--copy-line", action="append", required=True, help="正文一行，可重复 1—3 次")
    parser.add_argument("--mode", choices=tuple(MODE_GUIDANCE), default="minimal")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    main_prompt, negative = build_prompt(
        load_archive(args.archive), args.mode, args.scene, args.copy_line
    )
    print("即梦主提示词\n")
    print(main_prompt)
    print("\n负面提示词\n")
    print(negative)


if __name__ == "__main__":
    main()

