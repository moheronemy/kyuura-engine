"""v0.487（docs/audit-hidden-counts-v0.487.md）: 選べるものの数も相手に見せない決定の、監査の一覧から漏れていた 2 種類（カイリューの［トランスポート］・「しんかのうた」）を足す。
観測は正しく隠していた。監査の一覧が、観測の一覧と同じことも確かめる。"""

from __future__ import annotations

import unittest
from unittest import mock

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import observation as O
from kyuura_engine.cards import load_card_pool
from kyuura_engine.observation import observe
from tests import helpers as H
from tests import log_audit

W = H.WATER
DRAGONITE, DRATINI, DRAGONAIR = "PR1-043", H.DRATINI, H.DRAGONAIR
WIGGLYTUFF = "neo4-090"
JIGGLYPUFF = next(i for i, d in sorted(load_card_pool().definitions.items()) if d.name_ja == "プリン")


class HiddenCountTest(unittest.TestCase):
    def test_the_audit_list_covers_the_observation(self):
        self.assertEqual(len(set(log_audit.HIDDEN_COUNT_DECISIONS)), len(log_audit.HIDDEN_COUNT_DECISIONS))
        self.assertEqual(set(log_audit.HIDDEN_COUNT_DECISIONS), set(O.HIDDEN_COUNT_KINDS))

    def check(self, state, kind):
        d = state.decision
        self.assertEqual((d.kind, d.player), (kind, 0))
        self.assertEqual(log_audit.observation_problems(state), [])
        for viewer in (1, None):
            self.assertEqual(observe(state, viewer)["decision"], {"kind": kind, "player": 0})
        # 観測がこの種類の数を見せるようになったら、監査が見つける
        with mock.patch.object(O, "HIDDEN_COUNT_KINDS", O.HIDDEN_COUNT_KINDS - {kind}):
            self.assertTrue([p for p in log_audit.observation_problems(state) if "決定の選べるもの（の数）がある" in p])

    def test_transport(self):
        state = H.build_test_state([{"active": {"card": DRAGONITE, "evolved_from": [DRATINI, DRAGONAIR]}, "bench": [H.CHANSEY], "hand": [W, H.RATTATA], "deck": [W] * 5},
                                    {"active": H.CHANSEY, "deck": [W] * 5}], turn_number=7)
        asked = apply_command(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
        self.check(asked, "deck_top_from_hand")
        done = apply_command(asked, ResolveDecision(0, asked.decision.id, asked.decision.options[:1]))
        self.assertEqual((log_audit.observation_problems(done), log_audit.observation_problems(apply_command(done, EndTurn(0)))), ([], []))

    def test_evolution_song(self):
        """やさしいプクリンの「しんかのうた」の、進化させるポケモンを選ぶ決定。"""
        state = H.build_test_state([{"active": {"card": WIGGLYTUFF, "evolved_from": JIGGLYPUFF, "energy": [W]}, "bench": [H.SQUIRTLE], "deck": [H.WARTORTLE] + [W] * 5},
                                    {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7)
        self.check(apply_command(state, UseAttack(0, 0)), "evolution_song_pokemon")


if __name__ == "__main__":
    unittest.main()
