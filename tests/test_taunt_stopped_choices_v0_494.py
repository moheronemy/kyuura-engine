"""v0.494（docs/taunt-stopped-choices-v0.494.md）: わるいリングマ（neo4-096）の「ちょうはつ」で、相手の手札から出せるカードが、選ぶと止まるカード（HB1）だけのとき。
v0.493 までは、「のぞむなら」の「出さない」（0 枚）で答えられる決定を、答えられない決定とみなして内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, UNOWN, ENTEI = H.WATER, "neo4-053", "neo3-010"
URSARING = {"card": "neo4-096", "evolved_from": "NIP1-008", "energy": ["neo1-094"] * 3}


def board(mine, theirs, key=C.DEFAULT_SET):
    return under(H.build_test_state([{"active": dict(URSARING), "bench": [H.CHANSEY], "hand": [*mine, W], "deck": [W] * 5},
                                     {"active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [*theirs, W], "deck": [W] * 5}], turn_number=7), key)


class TauntStoppedChoicesTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_declining_both(self):
        """どちらの手札も選ぶと止まるカードだけでも、それぞれ「出さない」と答えて進む。"""
        for key in (C.DEFAULT_SET, tr(149)):
            for card in (UNOWN, ENTEI):
                with self.subTest(key=key[0], card=card):
                    state = apply_command(board([card], [card], key), UseAttack(0, 0))
                    for chooser in (0, 1):
                        d = state.decision
                        self.assertEqual((d.kind, d.player, d.min_choices, len(d.options)), ("opponent_hand_to_bench", chooser, 0, 1))
                        self.clean(state)
                        with self.assertRaises(UnsupportedError) as caught:
                            apply_command(state, ResolveDecision(chooser, d.id, d.options))
                        self.assertEqual(caught.exception.code, "UNRESOLVED_ATTACK_HAND_BENCH_REACTION")
                        state = apply_command(state, ResolveDecision(chooser, d.id, ()))
                    self.assertEqual((state.decision, state.turn_number), (None, 8))
                    self.assertEqual(sum(e["kind"] == "attack_bench_from_hand_declined" for e in state.log), 2)
                    self.clean(state)

    def test_a_free_card_can_still_be_placed(self):
        state = apply_command(board([], [UNOWN, H.PONYTA]), UseAttack(0, 0))
        free = [o for o in state.decision.options if o not in state.decision.context_value("unresolved_choices")]
        done = apply_command(state, ResolveDecision(0, state.decision.id, tuple(free)))
        self.assertEqual(done.cards[done.players[1].bench[-1].card].card_id, H.PONYTA)
        self.clean(done)


if __name__ == "__main__":
    unittest.main()
