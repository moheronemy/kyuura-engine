"""v0.504（docs/baton-pass-face-down-v0.504.md）: レディアン（neo1-010）の「バトンタッチ」を、控えに「草」ポケモンとうらのカード（マチスの秘策）がいるときに使う。
v0.503 までは、先読みが、選ぶと止まるうらのカードも試して、内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, G, PLAN, ODDISH = H.WATER, "PMCG1-097", "PMCG5-093", "PMCG4-003"
LEDIAN = {"card": "neo1-010", "evolved_from": "SI-001", "energy": [G] * 3}
FD1 = "UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY"


def board(hidden, bench, key=C.DEFAULT_SET):
    state = under(H.build_test_state([{"active": dict(LEDIAN), "bench": list(bench), "hand": [PLAN, hidden], "deck": [W] * 5},
                                      {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)
    uid = H.uids(state, 0, "hand", hidden)[0]
    state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", PLAN)[0]))
    return apply_command(state, ResolveDecision(0, state.decision.id, (uid,)))


class BatonPassFaceDownTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_the_grass_pokemon_can_be_chosen(self):
        for key in (C.DEFAULT_SET, tr(149)):
            for hidden in (ODDISH, H.CHANSEY, H.SWITCH):
                with self.subTest(key=key[0], hidden=hidden):
                    state = board(hidden, [ODDISH], key)
                    grass, face_down = (p.pokemon_id for p in state.players[0].bench)
                    asked = apply_command(state, UseAttack(0, 0))
                    self.assertEqual((asked.decision.options, asked.decision.context_value("unresolved_choices")), ((grass, face_down), (face_down,)))
                    self.clean(asked)
                    with self.assertRaises(UnsupportedError) as caught:
                        apply_command(asked, ResolveDecision(0, asked.decision.id, (face_down,)))
                    self.assertEqual(caught.exception.code, FD1)
                    done = apply_command(asked, ResolveDecision(0, asked.decision.id, (grass,)))
                    self.assertEqual((done.players[0].active.pokemon_id, len(done.players[0].active.energy)), (grass, 3))
                    self.clean(done)

    def test_only_the_face_down_card(self):
        """選べる控えがうらのカードだけなら、今までどおり FD1 で、使う前に止める。"""
        state = board(ODDISH, [H.CHANSEY])
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, UseAttack(0, 0))
        self.assertEqual(caught.exception.code, FD1)


if __name__ == "__main__":
    unittest.main()
