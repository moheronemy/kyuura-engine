"""v0.529（docs/miracle-energy-after-knockout-v0.529.md）: 効果のあとの、サイドを取る決定・バトル場に出す決定を待つあいだでも、「ひかる」「やさしい」でないポケモンについているミラクルエネルギーを、
操作の終わりにトラッシュする（v0.355 の読み方。v0.528 までは、エンジンの未対応で止まっていた）。"""

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems, serialization_problems

AZUMARILL, MARILL, MIRACLE = "neo4-040", "SI-017", "neo4-113"
DRAGONITE, FERALIGATR = "neo4-094", "PF1-009"


def start(players, key="CS-KYUURA-PLAY-TR150"):
    side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, **p} for p in players], turn_number=7, seed=1)
    state.conventions = C.registered_identity((key, 1))
    return state


class MiracleAfterKnockoutTest(unittest.TestCase):
    def sound(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))

    def jump(self, damage):
        """「バブルジャンプ」（30 ダメージ・「おもて」）で、水とミラクルエネルギーを控えのラッキーにつけ替える。"""
        state = start(({"active": {"card": AZUMARILL, "evolved_from": [MARILL], "energy": [H.WATER, MIRACLE]}, "bench": [H.CHANSEY, H.CHANSEY]},
                       {"active": {"card": H.CHANSEY, "damage": damage}, "bench": [H.CHANSEY]}))
        state = apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UseAttack(0, 1))
        return state, apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))

    def test_bubble_jump(self):
        for damage, kinds in ((0, ["promote_active"]), (90, ["take_prize", "promote_active", "promote_active"])):
            with self.subTest(damage=damage):
                before, state = self.jump(damage)
                miracle = next(u for u in before.players[0].active.energy if before.cards[u].card_id == MIRACLE)
                self.assertIn(miracle, state.players[0].discard)
                self.assertEqual([e["reason"] for e in state.log if e["kind"] == "miracle_energy_discarded"], ["not_shining_or_light"])
                asked = []
                while state.decision is not None:
                    self.sound(state)
                    asked.append(state.decision.kind)
                    state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
                    d = state.decision
                    state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:1]))
                self.assertEqual((asked, state.current_player, s2a_problems(state)), (kinds, 1, []))

    def test_wind_stops_with_the_knock_out(self):
        """［きせきのかぜ］のやさしいカイリューがきぜつすると、サイドを取る前に、控えのオーダイルのミラクルエネルギーをトラッシュする。"""
        from kyuura_engine.cards import load_card_pool

        hp = load_card_pool().definitions[DRAGONITE].hp
        state = start(({"active": {"card": "QSG-019", "energy": [H.WATER, H.WATER]}, "bench": [H.CHANSEY]},
                       {"active": {"card": DRAGONITE, "evolved_from": ["PMCG1-065", "neo4-093"], "damage": hp - 10},
                        "bench": [{"card": FERALIGATR, "evolved_from": ["PF1-007", "PF1-008"], "energy": [MIRACLE, H.WATER]}]}))
        done = apply_command(state, UseAttack(0, 1))  # ラプラスの「なみのり」
        self.assertEqual((done.decision.kind, [done.cards[u].card_id for u in done.players[1].bench[0].energy]), ("take_prize", [H.WATER]))
        self.sound(done)


if __name__ == "__main__":
    unittest.main()
