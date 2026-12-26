"""v0.497（docs/reduced-swift-v0.497.md）: 「お上品攻撃」をつけて、相手の弱点・抵抗力・特殊能力・その他の効果の影響を受けない「スピードスター」を使う。
v0.496 までは、減らす量の決定の先読みと状態の確かめが、弱点・抵抗力などを計算に入れて、内部エラーになった。"""

from __future__ import annotations

import unittest

import dataclasses

from kyuura_engine import PlayTrainer, ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

W, F, POLITE = H.WATER, "PMCG1-102", ("PMCG5-074", "GD4-019")
HO_OH = "neo3-011"  # 「闘」に抵抗力
SWIFTS = (({"card": "ES2-020", "energy": [F]}, 1), ({"card": "PMCG5-050", "evolved_from": "PMCG5-043", "energy": [F, F]}, 0))
RECEIVERS = {"弱点（ラッキー）": H.CHANSEY, "抵抗力（ホウオウ）": HO_OH, "鋼エネルギー": {"card": H.CHANSEY, "energy": ["neo1-095"]}}


def board(attacker, receiver, card, key):
    return under(H.build_test_state([{"active": dict(attacker), "bench": [H.CHANSEY], "hand": [card], "deck": [W] * 5},
                                     {"active": receiver, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)


class ReducedSwiftTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision, report.state.log), ("restored", state.decision, state.log))

    def test_choices_and_damage(self):
        """減らす前のダメージは、受けるポケモンによらず 20。選んだ量だけ小さくなる。"""
        for card in POLITE:
            for key in (C.DEFAULT_SET, tr(149)):
                for attacker, index in SWIFTS:
                    for name in ("弱点（ラッキー）", "抵抗力（ホウオウ）", "鋼エネルギー"):
                        with self.subTest(card=card, key=key[0], attacker=attacker["card"], receiver=name):
                            state = board(attacker, RECEIVERS[name], card, key)
                            state = apply_command(state, PlayTrainer(0, state.players[0].hand[0]))
                            asked = apply_command(state, UseAttack(0, index))
                            d = asked.decision
                            self.assertEqual((d.kind, d.options), ("damage_reduction", (0, 10, 20)))
                            self.assertEqual((d.context_value("weakness_resistance"), d.context_value("defender_effects")), (False, False))
                            self.clean(asked)
                            for reduction in d.options:
                                done = apply_command(asked, ResolveDecision(0, d.id, (reduction,)))
                                self.assertEqual(done.players[1].active.damage, 20 - reduction)
                                self.clean(done)

    def test_other_attacks_keep_the_same_form(self):
        """弱点・抵抗力を計算するワザの決定の形は変わらない。"""
        state = board({"card": "PMCG5-050", "evolved_from": "PMCG5-043", "energy": [F] * 3}, H.CHANSEY, POLITE[0], C.DEFAULT_SET)
        asked = apply_command(apply_command(state, PlayTrainer(0, state.players[0].hand[0])), UseAttack(0, 1))
        self.assertEqual((asked.decision.options[-1], asked.decision.context_value("weakness_resistance")), (60, True))
        self.assertNotIn("defender_effects", dict(asked.decision.context))
        self.clean(asked)

    def test_the_state_check_still_finds_wrong_choices(self):
        state = board(SWIFTS[0][0], H.CHANSEY, POLITE[0], C.DEFAULT_SET)
        asked = apply_command(apply_command(state, PlayTrainer(0, state.players[0].hand[0])), UseAttack(0, 1))
        bad = asked.clone()
        bad.decision = dataclasses.replace(bad.decision, options=(0, 10, 20, 30, 40))
        self.assertTrue([p for p in check_invariants(bad) if "減らす量の決定の選べるもの" in p])


if __name__ == "__main__":
    unittest.main()
