"""v0.480（docs/audit-gaps-v0.480.md）: 「スターブーメラン」などで自分がもどり、残りHPがなくなった相手が「きぜつ」せずに残る（きあいのハチマキ・［こんじょう］・「こらえる」）とき、監査が
きぜつの順番の規約（PC-LEAVE-KNOCKOUT-ORDER）の記録を誤って指摘しない（エンジンの処理は正しい）。残らなかったポケモンがいれば、今までどおり順番を確かめる。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TR = "CS-KYUURA-PLAY-TR148@1"
RULE = "PC-LEAVE-KNOCKOUT-ORDER"
HD, TL, W, F = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIGHTING
STARYU, BAND, PHANPY = "PMCG5-027", "neo1-088", "neo1-053"  # カスミのヒトデマン・きあいのハチマキ・ゴマゾウ（「こらえる」）
G_MACHOP, G_MACHOKE, G_MACHAMP = "PMCG6-057", "PMCG6-059", "PMCG6-061"  # サカキのカイリキー（［こんじょう］）


class ReturnAndSurviveTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def coins(self, g, *sides):
        g.state = H.with_coin_results(g.state, *sides)
        return g

    def order(self, state, *kinds):
        """規約の記録のあとの、``kinds`` の出来事の並び。"""
        return [e["kind"] for e in state.log[position(state.log, kind="convention_applied", convention=RULE):] if e["kind"] in kinds]

    def refused(self, state, move):
        """ログを ``move`` で書きかえると、この規約の記録の指摘が出る。"""
        self.assertTrue([p for p in s2a_problems(rewritten(state, move)) if "きぜつの順番の規約の記録" in p])

    @staticmethod
    def promote_first(log):
        """バトル場に出す記録を、もどす記録のすぐあとに動かす。"""
        promoted = log.pop(position(log, kind="promote_active"))
        log.insert(position(log, kind="return_in_play_to_hand") + 1, promoted)

    def band_game(self, band):
        g = Game((deck({STARYU: 4}), deck({H.RATTATA: 4, BAND: 4})), ((STARYU, STARYU, W), (H.RATTATA, H.RATTATA, BAND)), conventions=TR)
        g.place(0, STARYU, (STARYU,)).place(1, H.RATTATA, (H.RATTATA,)).start().attach(0).end().trainer(1, BAND).answer_all().end()
        self.coins(g, TL).do(UseAttack(0, 0)).end()
        return self.coins(g, HD, band).do(UseAttack(0, 0)).answer_all().state

    def test_the_focus_band_saves_the_defender(self):
        done = self.band_game(HD)
        self.assertEqual(self.order(done, "return_in_play_to_hand", "focus_band", "knock_out", "promote_active"), ["return_in_play_to_hand", "focus_band", "promote_active"])
        self.assertEqual(done.players[1].active.damage, 20)
        self.clean(done)
        self.refused(done, self.promote_first)
        self.refused(done, lambda log: log[position(log, kind="focus_band")].update(survived=False))
        self.refused(done, lambda log: log[position(log, kind="focus_band")].update(pokemon_id=99))

    def test_the_focus_band_fails(self):
        done = self.band_game(TL)
        self.assertEqual(self.order(done, "return_in_play_to_hand", "focus_band", "knock_out", "promote_active"),
                         ["return_in_play_to_hand", "focus_band", "knock_out", "promote_active", "promote_active"])
        self.clean(done)
        self.refused(done, self.promote_first)

    def test_endure_saves_the_defender(self):
        g = Game((deck({STARYU: 4}), deck({PHANPY: 4, F: 20})), ((STARYU, STARYU, W), (PHANPY, F)), conventions=TR)
        g.place(0, STARYU, (STARYU,)).place(1, PHANPY).start().attach(0)
        self.coins(g, TL).do(UseAttack(0, 0)).attach(1, F)
        self.coins(g, HD).do(UseAttack(1, 1))
        done = self.coins(g, HD).do(UseAttack(0, 0)).answer_all().state
        self.assertEqual(self.order(done, "return_in_play_to_hand", "knockout_survived", "knock_out", "promote_active"), ["return_in_play_to_hand", "knockout_survived", "promote_active"])
        self.clean(done)
        self.refused(done, self.promote_first)
        self.refused(done, lambda log: log.pop(position(log, kind="knockout_survived")))

    def test_guts_saves_the_defender(self):
        for coin, kinds in ((HD, ["ko_prevented", "promote_active"]), (TL, ["knock_out", "promote_active", "promote_active"])):
            with self.subTest(coin=coin):
                state = H.build_test_state([{"active": {"card": STARYU, "energy": [W]}, "bench": [H.CHANSEY], "deck": [W] * 9},
                                            {"active": {"card": G_MACHAMP, "evolved_from": [G_MACHOP, G_MACHOKE], "damage": 80}, "bench": [H.CHANSEY], "deck": [W] * 9}], turn_number=7)
                done = apply_command(under(H.with_coin_results(state, HD, coin), tr(148)), UseAttack(0, 0))
                while done.decision is not None:
                    d = done.decision
                    done = apply_command(done, ResolveDecision(d.player, d.id, tuple(d.options[:max(1, d.min_choices)])))
                self.assertEqual(self.order(done, "ko_prevented", "knock_out", "promote_active"), kinds)
                self.assertEqual(s2a_problems(done), [])
                self.refused(done, self.promote_first)


if __name__ == "__main__":
    unittest.main()
