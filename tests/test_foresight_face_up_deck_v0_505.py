"""v0.505（docs/foresight-face-up-deck-v0.505.md）: 片方の山札におもてのカード（フラッシュ）があるときの、ネイティオ（neo1-048）の「みらいよち」。
v0.504 までは、おもてのカードのある山札を選ぶと止める決定を、状態の確かめが不具合とみなして、内部エラーになった。"""

from __future__ import annotations

import unittest

import dataclasses

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, PSY, FLASH = H.WATER, "PMCG1-101", "ES2-035"
XATU = {"card": "neo1-048", "evolved_from": "neo1-046", "energy": [PSY]}
FU5 = "UNRESOLVED_FACE_UP_DECK_LOOK_RETURN"


def flashed(mine, theirs, side, key=C.DEFAULT_SET):
    """``side`` の山札だけにおもてのカードがある盤面（フラッシュは相手が使って、そのあと片方の山札を切ったのと同じ状態）。"""
    state = under(H.build_test_state([{"active": dict(XATU), "bench": [H.CHANSEY], "hand": [FLASH], "deck": [W] * mine},
                                      {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * theirs}], turn_number=7), key)
    state = apply_command(state, PlayTrainer(0, state.players[0].hand[0]))
    while state.decision is not None:
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:state.decision.max_choices]))
    assert state.face_up_deck
    state.face_up_deck = tuple(uid for uid in state.face_up_deck if uid in state.players[side].deck)
    return state


class ForesightFaceUpDeckTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_the_other_deck_can_be_chosen(self):
        for key in (C.DEFAULT_SET, tr(149)):
            for side in (0, 1):
                with self.subTest(key=key[0], side=side):
                    asked = apply_command(flashed(12, 12, side, key), UseAttack(0, 0))
                    d = asked.decision
                    self.assertEqual((d.kind, d.options, d.context_value("unresolved_choices")), ("select_deck_owner", (0, 1), (side,)))
                    self.assertFalse([p for p in check_invariants(asked) if "みらいよち" in p])
                    with self.assertRaises(UnsupportedError) as caught:
                        apply_command(asked, ResolveDecision(0, d.id, (side,)))
                    self.assertEqual(caught.exception.code, FU5)
                    looked = apply_command(asked, ResolveDecision(0, d.id, (1 - side,)))
                    self.assertEqual((looked.decision.kind, len(looked.decision.options)), ("arrange_deck_top", 3))
                    done = apply_command(looked, ResolveDecision(0, looked.decision.id, tuple(reversed(looked.decision.options))))
                    self.assertEqual(done.turn_number, 8)

    def test_the_state_check_still_finds_wrong_choices(self):
        asked = apply_command(flashed(12, 12, 1), UseAttack(0, 0))
        for blocked in ((), (0,), (0, 1)):
            bad = asked.clone()
            context = tuple((k, blocked if k == "unresolved_choices" else v) for k, v in asked.decision.context)
            bad.decision = dataclasses.replace(bad.decision, context=context)
            self.assertTrue([p for p in check_invariants(bad) if "選ぶと止める山札の持ち主" in p], blocked)

    def test_short_and_face_up(self):
        """同じ山札が 3 枚より少なく、おもてのカードもあるときも、もう一方の山札を選べる。"""
        state = flashed(12, 12, 0)
        me = state.players[0]
        me.discard, me.deck = me.discard + me.deck[2:], me.deck[:2]
        state.face_up_deck = tuple(me.deck)
        asked = apply_command(state, UseAttack(0, 0))
        self.assertEqual(asked.decision.context_value("unresolved_choices"), (0,))
        self.assertFalse([p for p in check_invariants(asked) if "みらいよち" in p])
        self.assertEqual(apply_command(asked, ResolveDecision(0, asked.decision.id, (1,))).decision.kind, "arrange_deck_top")


if __name__ == "__main__":
    unittest.main()
