"""v0.540（docs/readme-current-version-v0.540.md）: README の入口（「現在の状態」より前）に、版を上げるたびに古くなる記述（今の版の番号・今の開発用の集合の番号）を書かない。"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from kyuura_engine import __version__
from kyuura_engine import conventions as C

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
ENTRY, STATUS = README.split('<a id="現在の状態"></a>')


class ReadmeCurrentVersionTest(unittest.TestCase):
    def test_entry_has_no_version_that_becomes_stale(self):
        self.assertIsNone(re.search(r"今の版は[^。]*\d+\.\d+\.\d+", ENTRY))
        self.assertIsNone(re.search(r"今の開発用の集合[^。|]*TR\d", ENTRY))

    def test_the_status_section_has_the_current_version(self):
        """見出しと最初の項が同じ版で、エンジンの版より古くない（公開の手順では、README を先に、エンジンの版をあとで上げる）。"""
        heading = re.search(r"^### 現在の状態（(\d+\.\d+\.\d+)。", STATUS, re.M).group(1)
        self.assertEqual(re.search(r"^- \*\*エンジン (\d+\.\d+\.\d+):\*\*", STATUS, re.M).group(1), heading)
        number = lambda version: tuple(int(part) for part in version.split("."))
        self.assertGreaterEqual(number(heading), number(__version__))

    def test_the_named_default_set(self):
        self.assertIn("`{}@{}`".format(*C.DEFAULT_SET), ENTRY)


if __name__ == "__main__":
    unittest.main()
