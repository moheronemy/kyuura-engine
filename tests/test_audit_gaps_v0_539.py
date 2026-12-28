"""v0.539（docs/audit-gaps-v0.539.md）: 2 匹以上が続けて「きぜつ」するとき、1 匹ごとのきぜつの記録のあいだに、消えた持続する効果や、手札にもどるリサイクルエネルギーの記録が入っても、監査が
続いたきぜつとして読む（エンジンの処理は正しい）。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, Retreat, UseAttack, UsePokemonPower, apply_command
from tests import helpers as H
from tests import test_play_convention_tr101_v0_402 as T101
from tests import test_play_convention_tr106_v0_407 as T106
from tests import test_play_convention_tr136_v0_453 as T136
from tests import test_play_convention_tr46_v0_323 as T46
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import _knockouts_from, log_problems, observation_problems, s2a_problems

HD, DITTO, SUPER, R = H.CoinSide.HEADS, T46.DITTO, T101.SUPER, "neo1-096"  # リサイクルエネルギー
PINECO = "neo2-005"  # クヌギダマ（HP 40。「とつぜんじばく」）
S124 = T46.S124


def pairs(state):
    """はじめのきぜつからの記録の種類。"""
    kinds = [e["kind"] for e in state.log]
    return kinds[kinds.index("knock_out"):][:4]


SPLIT = ["knock_out", "energy_returned_to_hand", "knock_out", "energy_returned_to_hand"]


class KnockoutsWithRecordsBetweenTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((s2a_problems(state), observation_problems(state)), ([], []))

    def flagged(self, state, change):
        self.assertTrue(s2a_problems(rewritten(state, change)))

    def check_board(self, current):
        return under(H.build_test_state([{"active": {"card": H.HITMONCHAN, "damage": 60, "poison": 10, "energy": [R]}, "bench": [H.RATTATA]},
                                         {"active": {"card": DITTO, "damage": 40, "poison": 10, "energy": [R]}, "bench": [H.RATTATA]}], current_player=current, turn_number=5 + current), tr(151))

    def test_pokemon_check(self):
        for current in (0, 1):
            with self.subTest(current=current):
                done = apply_command(self.check_board(current), EndTurn(current))
                self.assertEqual(pairs(done), SPLIT)
                self.clean(done)
                self.flagged(done, lambda log: log.pop(position(log, kind="knock_out", player=1)))
                self.flagged(done, lambda log: log[position(log, element="check_source_knocked_out")].update(element="source_knocked_out"))

    def test_attack(self):
        state = under(S124.board(S124.mon(DITTO, (S124.W,) * 3 + (R,), damage=60), S124.mon(H.HITMONCHAN, (H.FIGHTING, R), damage=60), bench=(H.RATTATA,), opponent_bench=(H.RATTATA,)), tr(151))
        done = apply_command(state, UseAttack(0, 0))
        self.assertEqual(pairs(done), SPLIT)
        self.clean(done)
        self.flagged(done, lambda log: log.pop(position(log, kind="knock_out", player=0)))

    def test_stadium(self):
        dark = {**T106.DARK, "energy": [R]}
        original, T106.DARK = T106.DARK, dark
        try:
            state = T106.ready(tr(151), theirs=50)
        finally:
            T106.DARK = original
        done = apply_command(state, T106.play(state))
        self.assertEqual(pairs(done), SPLIT)
        self.clean(done)
        self.flagged(done, lambda log: log.pop(position(log, kind="knock_out", player=0)))
        self.flagged(done, lambda log: log.pop(position(log, kind="convention_applied")))

    def test_retreat(self):
        """2 種類のメタモンが向かい合って「にげる」場面（v0.403 と同じ）。"""
        state = under(H.build_test_state([{"active": {"card": SUPER, "energy": [H.WATER, R]}, "bench": [H.RATTATA, H.CHANSEY]},
                                          {"active": H.RATTATA, "bench": [T101.RAICHU, {"card": DITTO, "energy": [R]}, H.CHANSEY]}], turn_number=7), tr(151))
        state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
        state = apply_command(state, ResolveDecision(0, state.decision.id, (state.players[1].bench[0].pokemon_id,)))
        state = apply_command(state, EndTurn(0))
        state = apply_command(state, Retreat(1, (), next(p.card for p in state.players[1].bench if state.cards[p.card].card_id == DITTO)))
        state = apply_command(state, EndTurn(1))
        for player in state.players:
            player.active.damage = 60
        me = state.players[0]
        done = apply_command(state, Retreat(0, tuple(u for u in me.active.energy if state.cards[u].card_id == H.WATER), me.bench[0].card))
        self.assertEqual(pairs(done)[:3], SPLIT[:3])
        self.clean(done)
        self.flagged(done, lambda log: log.pop(position(log, kind="knock_out", player=1)))

    def test_attack_end(self):
        """使い手がもどるワザ（きぜつは 1 匹）。規約の記録ときぜつのあいだに、ほかの記録があれば見つける。"""
        done = apply_command(T136.board(tr(151)), T136.BOOMERANG)
        self.clean(done)
        self.flagged(done, lambda log: log.insert(position(log, kind="knock_out"), {**log[0], "kind": "turn_end", "turn": 7, "player": 0}))

    def test_from_the_start_with_the_copied_hp(self):
        """正式な対戦開始からの局: HP 40 のクヌギダマの姿のメタモンが「とつぜんじばく」で同時に「きぜつ」。写したポケモンが先に記録に出ても、メタモンの HP は 40 と読む。"""
        for energy, kinds in ((H.GRASS, 0), (R, 1)):
            with self.subTest(energy=energy):
                g = Game((deck({DITTO: 4, H.RATTATA: 4, H.GRASS: 20}), deck({PINECO: 4, H.RATTATA: 4, H.GRASS: 16, R: 4})), ((DITTO, H.RATTATA, H.GRASS), (PINECO, H.RATTATA, energy)),
                         conventions="CS-KYUURA-PLAY-TR151@1")
                g.place(0, DITTO, (H.RATTATA,)).place(1, PINECO, (H.RATTATA,)).start().end().attach(1, energy).end().attach(0, H.GRASS)
                g.state = H.with_coin_results(g.state, HD)
                done = g.do(UseAttack(0, 0)).answer_all().state
                self.assertEqual(pairs(done)[1] == "energy_returned_to_hand", bool(kinds))
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
                hit = lambda log: next(e for e in log if e["kind"] == "damage" and e["player"] == 0 and e["amount"] == 40)
                self.assertTrue(log_problems(rewritten(done, lambda log: hit(log).update(amount=30, total_damage=30))))

    def test_helper(self):
        ko, other = {"kind": "knock_out"}, {"kind": "take_prize"}
        removed = lambda reason: {"kind": "persistent_effect_removed", "reason": reason}
        back = lambda cause: {"kind": "energy_returned_to_hand", "cause": cause}
        for between, count in ((removed("knock_out"), 2), (removed("source_left_active"), 2), (removed("target_left_active"), 2), ({"kind": "persistent_effect_source_left"}, 2), (back("knock_out"), 2),
                               (removed("expired"), 1), (removed("retreat"), 1), (back("retreat"), 1), (other, 1)):
            with self.subTest(between=between):
                self.assertEqual(len(_knockouts_from([ko, between, ko])), count)
        self.assertEqual(_knockouts_from([removed("knock_out"), ko]), [])


if __name__ == "__main__":
    unittest.main()
