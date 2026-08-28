#!/usr/bin/env python3

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "build_prompt.py"
SPEC = importlib.util.spec_from_file_location("build_prompt", SCRIPT)
BP = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(BP)


class ArchiveContractTest(unittest.TestCase):
    def test_archive_has_all_blocks(self):
        archive = BP.load_archive(ROOT / "styles" / "warm-ink-poster.md")
        self.assertEqual(set(archive), {"anchor-cn", "text-cn", "negative"})

    def test_archive_preserves_core_invariants(self):
        archive = BP.load_archive(ROOT / "styles" / "warm-ink-poster.md")
        anchor = archive["anchor-cn"]
        self.assertIn("严格上图下字", anchor)
        self.assertIn("百分之八十保持纸白", anchor)
        self.assertIn("百分之六以内", anchor)
        self.assertNotIn("小林", anchor)
        self.assertNotIn("漫画风，", archive["negative"])

    def test_missing_blocks_fail(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8") as handle:
            handle.write("```anchor-cn\n只有锚定段\n```\n")
            handle.flush()
            with self.assertRaises(SystemExit):
                BP.load_archive(Path(handle.name))


class PromptContractTest(unittest.TestCase):
    def setUp(self):
        self.archive = BP.load_archive(ROOT / "styles" / "warm-ink-poster.md")

    def test_copy_lines_are_preserved_exactly(self):
        prompt, negative = BP.build_prompt(
            self.archive,
            "minimal",
            "一个人捧着热茶坐在台阶上",
            ["累的时候就坐一会儿", "路不会因为你歇脚而消失"],
        )
        self.assertIn("第1行“累的时候就坐一会儿”", prompt)
        self.assertIn("第2行“路不会因为你歇脚而消失”", prompt)
        self.assertIn(self.archive["anchor-cn"], prompt)
        self.assertEqual(negative, self.archive["negative"])

    def test_mode_changes_only_scene_guidance(self):
        prompts = {
            mode: BP.build_prompt(self.archive, mode, "一株新芽", ["慢一点也会发芽"])[0]
            for mode in BP.MODE_GUIDANCE
        }
        for mode, guidance in BP.MODE_GUIDANCE.items():
            self.assertIn(guidance, prompts[mode])
            self.assertIn(self.archive["anchor-cn"], prompts[mode])

    def test_rejects_too_many_lines(self):
        with self.assertRaises(SystemExit):
            BP.build_prompt(self.archive, "minimal", "一朵花", ["一", "二", "三", "四"])

    def test_rejects_overlong_copy(self):
        with self.assertRaises(SystemExit):
            BP.build_prompt(self.archive, "minimal", "一朵花", ["字" * 35])

    def test_cli_emits_both_prompts(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--mode",
                "object",
                "--scene",
                "一株从旧茶杯里长出的新芽",
                "--copy-line",
                "慢一点",
                "--copy-line",
                "也会长出新的自己",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("即梦主提示词", result.stdout)
        self.assertIn("负面提示词", result.stdout)
        self.assertIn("物件隐喻", result.stdout)


if __name__ == "__main__":
    unittest.main()

