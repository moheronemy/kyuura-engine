"""v0.501（docs/eerie-howl-dead-end-v0.501.md）: わるいヘルガー（neo4-229）の「ぶきみなとおぼえ」で、相手の手札から選べるカードが、選ぶと止まるカード（HB1）だけのとき。
v0.500 までは、答えのない決定を出して内部エラーになった。使う前の状態で対戦を止める。"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, ResolveDecision, UseAttack, apply_command, check_invariants, observe
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine.adapter import submit
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, UNOWN, ENTEI = H.WATER, "neo4-053", "neo3-010"
HOUNDOOM = {"card": "neo4-229", "evolved_from": "neo4-081", "energy": [H.FIRE]}
HB1 = "UNRESOLVED_ATTACK_HAND_BENCH_REACTION"


def board(hand, key=C.DEFAULT_SET):
    return under(H.build_test_state([{"active": dict(HOUNDOOM), "bench": [H.CHANSEY], "deck": [W] * 5},
                                     {"active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [*hand, W], "deck": [W] * 5}], turn_number=7), key)


class EerieHowlDeadEndTest(unittest.TestCase):
    def test_the_game_halts(self):
        for key in (C.DEFAULT_SET, tr(149)):
            for hand in ([UNOWN], [ENTEI, UNOWN]):
                with self.subTest(key=key[0], hand=hand):
                    state = board(hand, key)
                    done = apply_command(state, UseAttack(0, 0))
                    self.assertEqual((done.phase, done.halt.code, done.decision), (Phase.HALTED, HB1, None))
                    self.assertEqual((check_invariants(done), observation_problems(done), s2a_problems(done)), ([], [], []))
                    self.assertEqual([e["kind"] for e in done.log[len(state.log):]], ["halted"])

    def test_the_hand_is_not_shown(self):
        """止めた理由・観測は、手札のカードによらない。"""
        halted = [apply_command(board([card]), UseAttack(0, 0)) for card in (UNOWN, ENTEI)]
        self.assertEqual(halted[0].halt, halted[1].halt)
        for viewer in (0, None):
            self.assertEqual(*(observe(state, viewer) for state in halted))
        result = submit(board([UNOWN]), UseAttack(0, 0), submitter=0)
        self.assertEqual((result.outcome, result.status, result.verifier.mapped), (D.ACCEPTED, D.HALTED, True))

    def test_a_free_card(self):
        """止まらないカードがあれば、今までどおり選んで入れ替える。"""
        asked = apply_command(board([UNOWN, H.PONYTA]), UseAttack(0, 0))
        free = [o for o in asked.decision.options if o not in asked.decision.context_value("unresolved_choices")]
        done = apply_command(asked, ResolveDecision(0, asked.decision.id, tuple(free)))
        self.assertEqual(done.card_def(done.players[1].active.card).id, H.PONYTA)
        self.assertEqual(check_invariants(done), [])

    def test_no_basic_pokemon(self):
        """手札にたねポケモンがなければ、今までどおり何も起こらずに番が終わる。"""
        done = apply_command(board([]), UseAttack(0, 0))
        self.assertEqual((done.decision, done.turn_number), (None, 8))


if __name__ == "__main__":
    unittest.main()
