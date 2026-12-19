"""v0.280: リポジトリの外の検証の証跡の場所（docs/external-paths-v0.280.md）。

- スクリプト・テスト・道具は、証跡を環境変数 ``KYUURA_EXTERNAL_ROOT`` の下で探す。なければリポジトリの親のフォルダの下
- 動く場所に、ドライブ名つきの固定のパス（``Path("C:/...")`` など）が残っていない
- 停止の方針の台帳は、証跡の場所を場所によらない書き方で記録する
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
DOC = REPO / "docs" / "external-paths-v0.280.md"
DATA = REPO / "docs" / "external-paths-v0.280.json"
ENV = "KYUURA_EXTERNAL_ROOT"

# パスを作る式の中の、ドライブ名で始まる文字列（記録の文の中の C:/dev/... は対象にしない）
FIXED_PATH_RE = re.compile(r"""Path\(\s*r?["'][A-Za-z]:[\\/]""")


def load(relative: str, name: str, env: dict):
    """``relative`` のモジュールを、環境変数 ``env`` のもとで新しく読み込む（ほかのテストの読み込みとは別のモジュール）。"""
    spec = importlib.util.spec_from_file_location(name, REPO / relative)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ, env, clear=False):
        if ENV not in env:
            os.environ.pop(ENV, None)
        saved = list(sys.path)
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path[:] = saved
    return module


TARGETS = [
    ("scripts/build_play_policy_family_plan.py", "OBSERVATION_PATH", ("kyuura-engine-play-policy-evidence", "census_summary.json")),
    ("scripts/build_stop_policy_classification.py", "TOOL_EVIDENCE_ROOT", ("kyuura-engine-verification",)),
    ("tests/test_verification_ai_er9_evidence.py", "EVIDENCE", ("kyuura-engine-verification-vai", "verifier", "runs")),
]


class LocationTest(unittest.TestCase):
    def test_environment_variable_decides_the_root(self):
        root = Path("/somewhere/else") if os.name != "nt" else Path("D:/somewhere/else")
        for index, (relative, attr, parts) in enumerate(TARGETS):
            with self.subTest(relative):
                module = load(relative, f"_v0280_env_{index}", {ENV: str(root)})
                self.assertEqual(getattr(module, attr), root.joinpath(*parts))

    def test_default_root_is_the_parent_of_the_repository(self):
        for index, (relative, attr, parts) in enumerate(TARGETS):
            with self.subTest(relative):
                module = load(relative, f"_v0280_default_{index}", {})
                self.assertEqual(getattr(module, attr), REPO.parent.joinpath(*parts))

    def test_empty_variable_means_default(self):
        relative, attr, parts = TARGETS[0]
        module = load(relative, "_v0280_empty", {ENV: ""})
        self.assertEqual(getattr(module, attr), REPO.parent.joinpath(*parts))

    def test_no_fixed_drive_paths_in_running_code(self):
        found = []
        for folder in ("kyuura_engine", "scripts", "tools", "tests"):
            for path in sorted((REPO / folder).rglob("*.py")):
                if "__pycache__" in path.parts:
                    continue
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if FIXED_PATH_RE.search(line) and path.name != Path(__file__).name:
                        found.append(f"{path.relative_to(REPO).as_posix()}:{number}")
        self.assertEqual(found, [])

    def test_usage_example_is_relative(self):
        text = (REPO / "tools" / "verification_ai" / "run_v0.py").read_text(encoding="utf-8")
        self.assertNotIn("C:/dev", text)
        self.assertIn("--out ../kyuura-engine-verification-vai", text)


class LedgerTest(unittest.TestCase):
    def test_ledger_records_location_independent_root(self):
        ledger = json.loads((REPO / "docs" / "stop-policy-classification.json").read_text(encoding="utf-8"))
        self.assertEqual(ledger["evidence"]["tool_evidence_root"], "$KYUURA_EXTERNAL_ROOT/kyuura-engine-verification")
        update = next(u for u in ledger["updates"] if u["version"] == "0.280.0")
        self.assertEqual(update["document"], "docs/external-paths-v0.280.md")


class DocumentTest(unittest.TestCase):
    def test_json_matches_targets(self):
        data = json.loads(DATA.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], "0.280.0")
        self.assertEqual(data["environment_variable"], ENV)
        self.assertFalse(data["engine_behavior_changed"])
        self.assertFalse(data["conventions_changed"])
        self.assertFalse(data["export_format_changed"])
        changed = {(c["file"], c["name"]): c["relative"] for c in data["changed"]}
        for relative, attr, parts in TARGETS:
            self.assertEqual(changed[(relative, attr)], "/".join(parts))

    def test_document_and_links(self):
        text = DOC.read_text(encoding="utf-8")
        for word in (ENV, "リポジトリの親のフォルダ", "エンジンの動作", "tool_evidence_root"):
            self.assertIn(word, text)
        for linking in ("README.md", "docs/implementation-status.md", "docs/testing.md"):
            self.assertIn("external-paths-v0.280.md", (REPO / linking).read_text(encoding="utf-8"), linking)


if __name__ == "__main__":
    unittest.main()
