"""v0.493（docs/legend-body-only-targets-v0.493.md）: 選べるポケモン・エネルギーカードが、［でんせつのからだ］で効果を受けないポケモンのものだけのトレーナー。
v0.492 までは、選ぶと止める選択だけの決定を出して、内部エラーになった。LB1 で、使う前の状態のまま止める。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, apply_command, check_invariants
from kyuura_engine import conventions as C
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

RAIKOU, COUPLE, CIRCULATE, W = "PF3-004", "neo3-056", "PMCG5-067", H.WATER
LEGEND = {"card": RAIKOU, "energy": [H.LIGHTNING] * 2}
LB1 = "UNRESOLVED_LEGEND_BODY_TRAINER_TARGET"


def board(card, key=C.DEFAULT_SET, bench=()):
    return under(H.build_test_state([{"active": dict(LEGEND), "bench": list(bench), "hand": [card, W], "deck": [W] * 5},
                                     {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)


def play(state, card):
    return apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", card)[0]))


class LegendBodyOnlyTargetsTest(unittest.TestCase):
    CARDS = (COUPLE, CIRCULATE, "GD3-015")

    def test_only_the_legend_stops(self):
        for card in self.CARDS:
            for key in (C.DEFAULT_SET, tr(149)):
                for bench in ((), (H.PONYTA,) if card != COUPLE else ()):  # エネルギーのついていない控えは、エネルギーサーキュレートの対象にならない
                    with self.subTest(card=card, key=key[0], bench=bench):
                        state = board(card, key, bench)
                        log, rng = state.log, state.rng.getstate()
                        with self.assertRaises(UnsupportedError) as caught:
                            play(state, card)
                        self.assertEqual(caught.exception.code, LB1)
                        self.assertEqual((state.log, state.rng.getstate(), check_invariants(state)), (log, rng, []))

    def test_other_targets_are_still_offered(self):
        """ほかに選べるものがあれば、今までどおり使える。［でんせつのからだ］のポケモンのものだけ、選ぶと LB1 で止まる。"""
        for card in self.CARDS:
            with self.subTest(card=card):
                asked = play(board(card, tr(149), ({"card": H.CHANSEY, "energy": [W]},)), card)
                d = asked.decision
                legend = [o for o in d.options if o in d.context_value("legend_body_choices")]
                free = [o for o in d.options if o not in legend]
                self.assertTrue(legend and free)
                self.assertEqual((check_invariants(asked), observation_problems(asked), s2a_problems(asked)), ([], [], []))
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(asked, ResolveDecision(0, d.id, (legend[0],)))
                self.assertEqual(caught.exception.code, LB1)
                self.assertEqual(check_invariants(apply_command(asked, ResolveDecision(0, d.id, (free[0],)))), [])


if __name__ == "__main__":
    unittest.main()
