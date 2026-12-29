"""v0.558（docs/miracle-energy-knockout-record-v0.558.md）: ミラクルエネルギーをつけた、ひかるポケモンの姿のメタモンが、変身のもとをワザできぜつさせると、サイドを取る前にミラクルエネルギーを
トラッシュする。その記録を、直前のきぜつの確かめが読み飛ばす（0.557.0 までは内部のエラーで、ワザを使えなかった）。"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import engine
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.log_audit import log_problems, s2a_problems
from tests.test_play_convention_tr11_v0_258 import audited

DITTO, SUPER, CELEBI, KABUTOPS, MIRACLE, MOLTRES = "PMCG3-042", "ES2-032", "neo4-013", "neo4-080", "neo4-113", "PMCG5-020"
SIDE = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 4}


def kinds(state):
    return [e["kind"] for e in state.log]


class MiracleKnockoutRecordTest(unittest.TestCase):
    def answer(self, state, *choices):
        audited(self, state)
        state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
        done = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))
        audited(self, done)
        self.assertEqual(s2a_problems(done), [])
        return done

    def played(self, key, ditto=DITTO):
        """正式な対戦開始からの局。セレビィの姿のメタモンが「ミラクルリーフ」（10）を 5 回使い、最後の番にミラクルエネルギーをつけて、セレビィをきぜつさせる。"""
        g = Game((deck({ditto: 4, MIRACLE: 1, H.FIRE: 40}), deck({CELEBI: 1, H.CHANSEY: 4})), ((ditto, H.FIRE, H.FIRE, MIRACLE), (CELEBI, H.CHANSEY)), conventions=key)
        g.place(0, ditto).place(1, CELEBI, bench=(H.CHANSEY,)).start().attach(0, H.FIRE).end(2).attach(0, H.FIRE)
        if ditto == SUPER:
            g.state = H.with_coin_results(g.state, H.CoinSide.HEADS)
            g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((g.active(1).pokemon_id,))
        for turn in range(5):
            if turn == 4:
                g.attach(0, MIRACLE)
            g.do(UseAttack(0, 1))
            while g.state.decision is not None and g.state.decision.kind != "take_prize":
                g.answer()
            if turn < 4:
                g.end()
        return g

    def test_from_the_start(self):
        for key in ("CS-KYUURA-PLAY-TR161@1", "@".join(map(str, C.DEFAULT_SET))):
            for ditto in (DITTO, SUPER):
                with self.subTest(key=key, ditto=ditto):
                    g = self.played(key, ditto)
                    log = kinds(g.state)
                    self.assertEqual((g.state.decision.kind, log[-2:]), ("take_prize", ["knock_out", "miracle_energy_discarded"]))
                    self.assertEqual((log_problems(g.state), s2a_problems(g.state)), ([], []))
                    g.answer_all()
                    self.assertEqual((log_problems(g.state), s2a_problems(g.state), len(g.state.players[0].prizes)), ([], [], 5))

    def knocked_with_moltres(self, player=0):
        """［ひかるカブトプス］の姿の「いなずまぎり」（おもて）で、カブトプスと、控えのファイヤーをいっしょにきぜつさせる。"""
        mine = {**SIDE, "active": {"card": DITTO, "energy": [MIRACLE, H.WATER, H.WATER]}, "bench": [H.CHANSEY]}
        theirs = {**SIDE, "active": {"card": KABUTOPS, "damage": 70}, "bench": [{"card": MOLTRES, "damage": 50}, H.CHANSEY]}
        state = H.build_test_state([mine, theirs] if player == 0 else [theirs, mine], turn_number=7 + player, current_player=player)
        state.conventions = C.identity_of(C.SETS[("CS-KYUURA-PLAY-TR161", 1)])
        return apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UseAttack(player, 0))

    def test_with_the_power_used_when_knocked_out(self):
        for player in (0, 1):
            for use in (True, False):
                with self.subTest(player=player, use=use):
                    state = self.knocked_with_moltres(player)
                    self.assertEqual(kinds(state)[-3:], ["knock_out", "knock_out", "miracle_energy_discarded"])
                    while state.decision.kind == "take_prize":
                        state = self.answer(state, state.decision.options[0])
                    (moltres,) = state.decision.options
                    self.assertEqual((state.decision.kind, state.decision.player, state.cards[moltres].card_id), ("post_knockout_power", 1 - player, MOLTRES))
                    done = self.answer(state, *((moltres,) if use else ()))
                    self.assertEqual((moltres in done.players[1 - player].hand, done.decision.kind), (use, "promote_active"))

    def test_only_this_reason_is_skipped(self):
        self.assertTrue(engine._knockout_bookkeeping({"kind": "miracle_energy_discarded", "reason": "not_shining_or_light"}))
        self.assertFalse(engine._knockout_bookkeeping({"kind": "miracle_energy_discarded", "reason": "end_of_turn"}))


if __name__ == "__main__":
    unittest.main()
