"""v0.315（docs/audit-prevented-tails-v0.315.md）: 規約の記録の監査（``tests/log_audit.s2a_problems`` の 22）で、キョウのビードル（PMCG6-001）の「きけんなはり」（コインを投げて「おもて」なら、相手を「どく」状態に、
「うら」なら「マヒ」状態にする）の「うら」のマヒが防がれた場面を受け入れる。

0.308.0 の全デッキの対戦（2,144 局）の監査で、続行規約 PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED@1（v0.268。TR21 からの集合）の記録の指摘が 2 件・1 局出た。どちらも「うら」。
エンジンの動作は変えない（テストの側の直し）。
"""

from __future__ import annotations

import functools
import pathlib
import unittest

from kyuura_engine import UseAttack
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_entry_energy_evolution_reactions_v0_86 as T86
from tests import test_play_convention_tr21_v0_268 as T21
from tests.audit_games import position, rewritten
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEEDLE = "PMCG6-001"
PROTECTED = "neo3-021"  # ［クリスタルボディ］
TR45 = ("CS-KYUURA-PLAY-TR45", 1)
NEEDLE = "効果を受けない相手へのコインを説明どおり投げる規約の記録"

@functools.lru_cache(maxsize=None)
def stung(coin):
    """［クリスタルボディ］（相手のワザの効果を受けない）のポケモンに「きけんなはり」を使ったあと（v0.86 のテストの盤面）。"""
    state = T86.board(T86.mon(WEEDLE, [T21.G, T21.G]), opponent=T86.mon(PROTECTED))
    return T21.apply_kernel(H.with_coin_results(T21.under(state, TR45), coin), UseAttack(0, 1))


def found(state):
    return [p for p in s2a_problems(state) if NEEDLE in p]


class PreventedTailsAuditTest(unittest.TestCase):
    SIDES = {CoinSide.HEADS: ("heads", "poison"), CoinSide.TAILS: ("tails", "paralysis")}

    def test_both_sides_are_prevented_and_accepted(self):
        for coin, (result, element) in self.SIDES.items():
            with self.subTest(result=result):
                log = stung(coin).log
                i = position(log, kind="convention_applied")
                self.assertEqual((log[i + 1]["result"], log[i + 2]["kind"], log[i + 2]["element"]), (result, "effect_prevented", element))
                self.assertEqual(s2a_problems(stung(coin)), [])

    def test_audit_detects_the_other_side(self):
        """コインの面・防がれた効果のどちらかだけを書きかえると見つける。"""
        for coin, (result, element) in self.SIDES.items():
            for change in (lambda log: log[position(log, kind="coin_flip")].update(result="tails" if result == "heads" else "heads"),
                           lambda log: log[position(log, kind="effect_prevented")].update(element="paralysis" if element == "poison" else "poison")):
                with self.subTest(result=result):
                    self.assertTrue(found(rewritten(stung(coin), change)))

    def test_attacks_with_one_side_are_unchanged(self):
        """「おもて」だけのワザ（どくのこな）は、「うら」なのに防がれたログを今までどおり見つける。"""
        done = T21.use("damage_then_status", T21.board("damage_then_status", TR45))
        self.assertEqual(s2a_problems(done), [])
        self.assertTrue(found(rewritten(done, lambda log: log[position(log, kind="coin_flip")].update(result="tails"))))


    def test_document(self):
        doc = (ROOT / "docs" / "audit-prevented-tails-v0.315.md").read_text(encoding="utf-8")
        for word in (WEEDLE, "PC-PREVENTED-EFFECT-ELEMENT-COIN-FLIPPED", "2 件", "2,144 局", "play-convention-tr21-v0.268.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-prevented-tails-v0.315.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
