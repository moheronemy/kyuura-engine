"""v0.507（docs/transformed-energy-discard-v0.507.md）: 変身したメタモンが、わるいバクフーン（neo4-022）の「ファイヤーラッシュ」・ゴローニャ（PR1-054）の「ロックブラスト」を使う。
続行規約（TE1）では、メタモンについているどのエネルギーカードも選べる。v0.506 までは、状態の確かめが規約を見ず、色の違うエネルギーがついていると内部エラーになった。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.effects import current_form
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, F, L, G = H.WATER, H.FIRE, H.LIGHTNING, "PMCG1-097"
TYPHLOSION = {"card": "neo4-022", "evolved_from": ["neo1-018", "neo4-020"]}
GOLEM = {"card": "PR1-054", "evolved_from": ["PMCG3-034", "PMCG3-037"]}


def board(opponent, energy, key):
    state = under(H.build_test_state([{"active": {"card": H.DITTO, "energy": energy}, "bench": [H.CHANSEY], "deck": [W] * 5},
                                      {"active": dict(opponent), "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)
    index = next(a.index for a in state.card_def(current_form(state, state.players[0].active).card).attacks if a.name_ja in ("ファイヤーラッシュ", "ロックブラスト"))
    return state, UseAttack(0, index, current_form(state, state.players[0].active).card)


class TransformedEnergyDiscardTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    CASES = ((TYPHLOSION, [F, L, W]), (GOLEM, ["PMCG1-102", L, W, G, F]))

    def test_every_attached_card(self):
        for opponent, energy in self.CASES:
            with self.subTest(opponent=opponent["card"]):
                state, command = board(opponent, energy, tr(149))
                attached = tuple(state.players[0].active.energy)
                asked = apply_command(state, command)
                self.assertEqual((asked.decision.kind, asked.decision.options), ("discard_energy", attached))
                self.clean(asked)
                done = apply_command(asked, ResolveDecision(0, asked.decision.id, attached[1:3]))
                self.assertEqual(set(attached[1:3]) - set(done.players[0].discard), set())
                while done.decision is not None:
                    d = done.decision
                    done = apply_command(done, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
                self.clean(done)

    def test_without_the_convention(self):
        """規約のない集合では、今までどおり TE1 で止まる。"""
        for opponent, energy in self.CASES:
            with self.subTest(opponent=opponent["card"]):
                state, command = board(opponent, energy, C.DEFAULT_SET)
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, command)
                self.assertEqual(caught.exception.code, "UNRESOLVED_TRANSFORM_ENERGY_COUNT")


if __name__ == "__main__":
    unittest.main()
