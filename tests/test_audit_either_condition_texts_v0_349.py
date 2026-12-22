"""v0.349（docs/audit-either-condition-texts-v0.349.md）: 規約の記録の監査で、「おもて」と「うら」で別の特殊状態にするワザの、書き方の違う文面を読む。"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests import test_entry_energy_evolution_reactions_v0_86 as T86
from tests.audit_games import position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import _EITHER_CONDITION, _prevented_side_matches, s2a_problems


WIGGLYTUFF, JIGGLYPUFF, W = "neo4-091", "PMCG2-035", H.WATER  # わるいプクリン（0: わるいうた）
OLDER = ("PMCG6-001#1", "PMCG5-003#0")  # きけんなはり・へんなこな（v0.315 から読める文面）


def sing(side):
    """［クリスタルボディ］（相手のワザの効果を受けない）のポケモンに、わるいプクリンが「わるいうた」を使う（v0.315 のテストと同じ相手）。"""
    state = under(T86.board(T86.mon(WIGGLYTUFF, [W, W], evolved_from=JIGGLYPUFF), opponent=T86.mon("neo3-021")), tr(59))
    return apply_command(H.with_coin_results(state, side), UseAttack(0, 0))


class EitherConditionTest(unittest.TestCase):
    def test_dark_song_is_accepted_on_both_sides(self):
        for side, element in ((H.CoinSide.HEADS, "sleep"), (H.CoinSide.TAILS, "confusion")):
            with self.subTest(side=side):
                done = sing(side)
                self.assertEqual([e["element"] for e in done.log if e["kind"] == "effect_prevented"], [element])
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in done.log), 1)
                self.assertEqual(s2a_problems(done), [])
                wrong = rewritten(done, lambda log: log[position(log, kind="effect_prevented")].update(element="poison"))
                self.assertTrue(s2a_problems(wrong))

    def test_texts(self):
        """「おもて」「うら」のそれぞれで相手を別の特殊状態にする印刷の文面を、書き方によらず読む。「うら」で自分をその状態にするワザは読まない。"""
        read = {}
        for card, definition in load_card_pool().definitions.items():
            for index, attack in enumerate(getattr(definition, "attacks", ())):
                matched = _EITHER_CONDITION.search(attack.text_ja or "")
                if matched:
                    read[f"{card}#{index}"] = matched.groups()
        for key in OLDER:
            self.assertIn(key, read)
        self.assertEqual((read["neo4-091#0"], read["neo4-033#0"], read["neo1-008#0"]), (("ねむり", "こんらん"), ("マヒ", "ねむり"), ("こんらん", "ねむり")))
        self.assertNotIn("neo4-026#1", read)  # へんずつう: 「うら」なら自分をこんらんにする
        self.assertNotIn("PMCG6-036#1", read)  # こまったねんりき: 「うら」なら相手にはダメージを与えず、自分をこんらんにする
        self.assertTrue(all(heads != tails for heads, tails in read.values()))

    def test_side(self):
        state = sing(H.CoinSide.HEADS)
        self.assertTrue(_prevented_side_matches(state, f"{WIGGLYTUFF}#0", "tails", "confusion"))
        self.assertFalse(_prevented_side_matches(state, f"{WIGGLYTUFF}#0", "tails", "sleep"))


if __name__ == "__main__":
    unittest.main()
