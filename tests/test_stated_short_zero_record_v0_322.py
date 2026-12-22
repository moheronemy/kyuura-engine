"""v0.322（docs/stated-short-zero-record-v0.322.md）: 続行規約 PC-STATED-CARDS-SHORT@1（v0.257。TR10 からの集合）で、山札から選び出す効果の選べるカードが 0 枚のとき、規約の記録を
書くかの確かめ。エンジンの動作は変えない（v0.257 の文書 1.2 節の訂正と、今の動作のテスト）。

- ワザ（てじな・ゆうでん・はらだいこ）: 規約のない集合でも、選ぶ対象がないとして進む（p.309）。規約で続けたのではないので、記録を書かない
- エネルギーアーク（トレーナー）: 規約のない集合では使う前に止まる。規約で続けたので、記録（選べる数 0）を書く

盤面は v0.257 のテストの道具を使う。
"""

from __future__ import annotations

import pathlib
import unittest

from kyuura_engine import UseAttack
from tests import helpers as H
from tests import test_play_convention_tr10_v0_257 as T10
from tests.helpers import apply_kernel

ROOT = pathlib.Path(__file__).resolve().parent.parent
EMPTY = [H.RATTATA] * 4  # 基本エネルギーカードのない山札
STRICT = T10.STRICT_SETS[0]


def attacked(build, key):
    """0 枚の山札でワザを使い、終わるまで答えたあとの、増えたログ（てじなは、山札が 0 枚になるように、もどすカードにエネルギーカードを選ばない）。"""
    state = build(EMPTY, key)
    done = apply_kernel(state, UseAttack(0, 0))
    while done.decision is not None and done.turn_number == state.turn_number:
        d = done.decision
        plain = [uid for uid in d.options if uid in done.cards and not done.printed_def(uid).is_basic_energy] or list(d.options)
        done = T10.answer(done, tuple(plain[:max(d.min_choices, min(1, d.max_choices))]))
    return [dict(e) for e in done.log[len(state.log):]]


class StatedShortZeroRecordTest(unittest.TestCase):
    ATTACKS = {"attract": (T10.attract, "attach_energy_from_deck_none"), "belly": (T10.belly, "attach_energy_from_deck_none"), "trick": (T10.trick, "reveal_from_deck_none")}

    def test_attacks_write_no_record(self):
        """規約のある集合とない集合で、ログは同じ。どちらにも規約の記録はなく、選ばなかったログのあとに山札を切る。"""
        for label, (build, none) in self.ATTACKS.items():
            with self.subTest(label=label):
                log = attacked(build, T10.TR10)
                self.assertEqual(log, attacked(build, STRICT))
                kinds = [e["kind"] for e in log]
                self.assertNotIn("convention_applied", kinds)
                self.assertEqual(kinds[kinds.index(none) + 1], "shuffle")

    def test_energy_ark_writes_the_record(self):
        T10.rejects(self, T10.ark(EMPTY, STRICT), T10.play_first(T10.ark(EMPTY, STRICT)))
        state = T10.ark(EMPTY)
        done = T10.finish(T10.play(state))
        (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
        self.assertEqual((record["required"], record["available"], record["processed"]), (2, 0, 0))

    def test_documents(self):
        doc = (ROOT / "docs" / "stated-short-zero-record-v0.322.md").read_text(encoding="utf-8")
        for word in ("PC-STATED-CARDS-SHORT", "てじな", "ゆうでん", "はらだいこ", "エネルギーアーク"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md", "docs/play-convention-tr10-v0.257.md", "docs/attract-current-zero-v0.310.md"):
            self.assertIn("stated-short-zero-record-v0.322.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
