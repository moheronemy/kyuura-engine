"""v0.490（docs/energy-absorption-miracle-v0.490.md）: トラッシュにミラクルエネルギー（neo4-113）があるときの、ミュウツー（PR1-007・PR1-008）の「エネルギーきゅうしゅう」。
v0.489 までは、選べるものからミラクルエネルギーを除いた決定を、状態の確かめが不具合とみなし、内部エラーで断っていた。"""

from __future__ import annotations

import unittest

import dataclasses

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

MIRACLE, PSY, DCE, W = "neo4-113", "PMCG1-101", "PMCG1-096", H.WATER


def board(mewtwo, discard, key=C.DEFAULT_SET):
    return under(H.build_test_state([{"active": {"card": mewtwo, "energy": [PSY] * 2}, "bench": [H.CHANSEY], "deck": [W] * 5, "discard": list(discard)},
                                     {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)


class EnergyAbsorptionTest(unittest.TestCase):
    def test_miracle_energy_is_not_offered(self):
        """ミュウツーは「ひかる」「やさしい」ポケモンではないので、ミラクルエネルギーは選べない。ほかのエネルギーカードはつく。"""
        for mewtwo in ("PR1-007", "PR1-008"):
            for key in (C.DEFAULT_SET, tr(149)):
                for others in ([W], [W, DCE], [W, DCE, PSY]):
                    with self.subTest(mewtwo=mewtwo, key=key[0], others=others):
                        asked = apply_command(board(mewtwo, [MIRACLE, *others], key), UseAttack(0, 0))
                        d = asked.decision
                        self.assertEqual(([asked.cards[u].card_id for u in d.options], d.max_choices), (others, min(2, len(others))))
                        self.assertEqual((check_invariants(asked), observation_problems(asked), s2a_problems(asked)), ([], [], []))
                        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(asked)))
                        self.assertEqual((report.status, report.state.decision), ("restored", d))
                        done = apply_command(asked, ResolveDecision(0, d.id, d.options[:d.max_choices]))
                        self.assertEqual(len(done.players[0].active.energy), 2 + d.max_choices)
                        self.assertEqual([done.cards[u].card_id for u in done.players[0].discard][:1], [MIRACLE])
                        self.assertEqual((check_invariants(done), s2a_problems(done)), ([], []))

    def test_only_miracle_energy(self):
        """ミラクルエネルギーだけなら、選べるカードがなく、決定を出さずに終わる。"""
        done = apply_command(board("PR1-007", [MIRACLE]), UseAttack(0, 0))
        self.assertIsNone(done.decision)
        self.assertEqual((done.turn_number, len(done.players[0].active.energy)), (8, 2))

    def test_the_state_check_still_finds_wrong_options(self):
        """ミラクルエネルギーを選べるものに入れた決定・足りない決定は見つける。"""
        asked = apply_command(board("PR1-007", [MIRACLE, W, W]), UseAttack(0, 0))
        for options in (tuple(asked.players[0].discard), asked.decision.options[:1]):
            bad = asked.clone()
            bad.decision = dataclasses.replace(bad.decision, options=options)
            self.assertTrue([p for p in check_invariants(bad) if "「エネルギーきゅうしゅう」の決定の選べるもの" in p], options)


if __name__ == "__main__":
    unittest.main()
