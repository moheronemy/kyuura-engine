"""v0.310（docs/attract-current-zero-v0.310.md）: デンリュウ（neo3-028）の「ゆうでん」（コインを 3 枚投げ、「おもて」の数ぶんの「雷」エネルギーカードを自分の山札から選び出し、
自分の場の「雷」ポケモンにつける。その後、その山札をよく切る）で、続行規約 PC-STATED-CARDS-SHORT@1（v0.257。TR10 からの集合）のある対戦で山札の「雷」エネルギーカードが 0 枚のとき。

決定を出す側（``programs.AttachFromDeckByHeads``）は 0〜0 枚の決定を出すが、確かめる側（``effects.DamageThenCoinsAttachTypedEnergyFromDeck.decision_problems``）は規約を
「0 < 選べる数」のときだけに当て、0〜「おもて」の数の形を求めていたので、ワザを使うと ``STATE_INTEGRITY`` で止めた。0.308.0 の全デッキの対戦（2,144 局）の 2 局（L113 対 M87）で
見つかった。確かめる側を、選べる数が「おもて」の数より少なければ 0 枚もふくめて「あるだけ」とする（同じ規約のニョロゾの「はらだいこ」と同じ形）。

盤面は v0.257 のテスト（tests/test_play_convention_tr10_v0_257.py）の道具を使う。
"""

from __future__ import annotations

import pathlib
import unittest

from kyuura_engine import ResolveDecision, UseAttack
from kyuura_engine.engine import check_invariants
from tests import test_play_convention_tr10_v0_257 as T10
from tests.helpers import apply_kernel

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, LT = T10.W, T10.LT
NEEDLE = "「ゆうでん」のカードの決定"


def shape(state):
    d = state.decision
    return d.kind, d.min_choices, d.max_choices, d.options


def answered(asked):
    return apply_kernel(asked, ResolveDecision(asked.decision.player, asked.decision.id, ()))


class AttractCurrentZeroTest(unittest.TestCase):
    def test_zero_cards_under_the_convention(self):
        state = T10.attract([W, W, W, W])
        asked = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(shape(asked), ("attach_from_deck", 0, 0, ()))
        self.assertEqual(check_invariants(asked), [])
        done = answered(asked)
        self.assertEqual([(e["kind"], e.get("reason")) for e in done.log[len(asked.log):]][:2], [("attach_energy_from_deck_none", "no_candidates"), ("shuffle", None)])
        self.assertFalse([e for e in done.log if e["kind"] == "convention_applied"])  # 0 枚では規約の記録を書かない（はらだいこと同じ。今までどおり）
        T10.audited(self, done)

    def test_the_same_shape_as_belly_drum(self):
        asked = apply_kernel(T10.belly([T10.H.RATTATA] * 4), UseAttack(0, 0))
        self.assertEqual(shape(asked)[1:], (0, 0, ()))

    def test_unchanged_cases(self):
        """既定の集合の 0 枚（0〜「おもて」の数）・規約のある集合の 1 枚（あるだけ。v0.257）・足りる山札は今までどおり。"""
        strict = apply_kernel(T10.attract([W, W, W, W], key=T10.STRICT_SETS[0]), UseAttack(0, 0))
        self.assertEqual(shape(strict), ("attach_from_deck", 0, 3, ()))
        T10.audited(self, answered(strict))
        short = apply_kernel(T10.attract([LT, W, W, W]), UseAttack(0, 0))
        self.assertEqual(shape(short)[:3], ("attach_from_deck", 1, 1))
        enough = apply_kernel(T10.attract([LT, LT, LT, W]), UseAttack(0, 0))
        self.assertEqual(shape(enough)[:3], ("attach_from_deck", 3, 3))

    def test_the_check_still_detects_a_wrong_shape(self):
        """0 枚の場面で、規約がなければ 0〜0 枚の決定は誤り（今までどおり）。規約のある集合でも、0〜1 枚にした決定は誤り。"""
        asked = apply_kernel(T10.attract([W, W, W, W]), UseAttack(0, 0))
        wrong = asked.clone()
        wrong.decision = type(asked.decision)(**{**asked.decision.__dict__, "max_choices": 1})
        self.assertTrue([p for p in check_invariants(wrong) if NEEDLE in p])
        strict = apply_kernel(T10.attract([W, W, W, W], key=T10.STRICT_SETS[0]), UseAttack(0, 0))
        zero = strict.clone()
        zero.decision = type(strict.decision)(**{**strict.decision.__dict__, "max_choices": 0})
        self.assertTrue([p for p in check_invariants(zero) if NEEDLE in p])

    def test_document(self):
        doc = (ROOT / "docs" / "attract-current-zero-v0.310.md").read_text(encoding="utf-8")
        for word in ("neo3-028", "PC-STATED-CARDS-SHORT", "STATE_INTEGRITY", "2,144 局", "L113", "M87", "はらだいこ"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("attract-current-zero-v0.310.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
