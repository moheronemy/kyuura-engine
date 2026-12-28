"""v0.553（docs/copied-guts-v0.553.md）: いちばん上のカードでないカードの［こんじょう］（［へんしん］で写した・「ばける」でのせた）を使うと答えたとき、特殊能力の定義を、
印刷したカードから引く（v0.552 までは、いちばん上のカードから引いて、内部エラーになっていた）。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, ResolveDecision, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.test_play_convention_tr11_v0_258 import audited

DITTO, MACHAMP, NINETALES = "PMCG3-042", "PMCG6-061", "PMCG5-019"
FIGHTING = "PMCG1-102"
MACHAMP_IN_PLAY = {"card": MACHAMP, "evolved_from": ["PMCG6-057", "PMCG6-059"]}
HEADS, TAILS = H.CoinSide.HEADS, H.CoinSide.TAILS

KEY = "CS-KYUURA-PLAY-TR159"
SIDE = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 4}


def board(player, mine, theirs, key=KEY):
    """番のプレイヤー ``player`` の場が ``mine``、相手の場が ``theirs`` の盤面。"""
    sides = [{**SIDE, **mine}, {**SIDE, **theirs}]
    state = H.build_test_state(sides if player == 0 else sides[::-1], turn_number=7 + player, current_player=player, seed=1)
    state.conventions = C.identity_of(C.SETS[C.DEFAULT_SET] if key is None else C.SETS[(key, 1)])
    return state


def answer(test, state, *choices):
    """今の決定に答える。前後の状態・観測・記録の確かめと、保存と読み直しもする。"""
    audited(test, state)
    state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
    d = state.decision
    done = apply_command(state, ResolveDecision(d.player, d.id, choices))
    audited(test, done)
    return done


def kinds(state):
    return [e["kind"] for e in state.log]


class CopiedGutsTest(unittest.TestCase):
    def offered(self, player=0, key=KEY):
        """サカキのカイリキーの「ハリケーンパンチ」（「おもて」1 つで 30）で、その姿のメタモン（ダメージ 80・HP 100）がきぜつするところ。"""
        state = board(player, {"active": {**MACHAMP_IN_PLAY, "energy": [FIGHTING] * 4}, "bench": [H.CHANSEY]}, {"active": {"card": DITTO, "damage": 80}, "bench": [H.CHANSEY]}, key)
        state = apply_command(H.with_coin_results(state, HEADS, TAILS, TAILS, TAILS), UseAttack(player, 0))
        self.assertEqual((state.decision.kind, state.decision.player, state.decision.context_value("power")), ("ko_prevention", 1 - player, (MACHAMP, 0)))
        return state

    def test_heads_keeps_ten(self):
        for player in (0, 1):
            for key in (KEY, None):
                with self.subTest(player=player, key=key):
                    state = self.offered(player, key)
                    state = answer(self, H.with_coin_results(state, HEADS), *state.decision.options)
                    ditto = state.players[1 - player].active
                    self.assertEqual((state.cards[ditto.card].card_id, ditto.damage, state.phase, state.current_player), (DITTO, 90, Phase.MAIN, 1 - player))
                    self.assertEqual([e["power"] for e in state.log if e["kind"] == "ko_prevented"], [f"{MACHAMP}@power0"])

    def test_tails_and_declined_are_knocked_out(self):
        for name, coins in (("tails", (TAILS,)), ("declined", ())):
            with self.subTest(name=name):
                state = self.offered()
                state = answer(self, H.with_coin_results(state, *coins) if coins else state, *(state.decision.options if coins else ()))
                self.assertEqual((state.decision.kind, state.decision.player, kinds(state)[-1]), ("take_prize", 0, "knock_out"))

    def test_shapeshifted(self):
        """「ばける」でサカキのカイリキーをのせたタケシのキュウコンも同じ。"""
        state = board(1, {"active": {"card": NINETALES, "evolved_from": ["PMCG5-017"], "damage": 60}, "bench": [H.CHANSEY], "hand": [MACHAMP]},
                      {"active": {**MACHAMP_IN_PLAY, "energy": [FIGHTING] * 4}, "bench": [H.CHANSEY]})
        state = apply_command(state, UsePokemonPower(1, state.players[1].active.pokemon_id, 0))
        state = answer(self, state, H.uids(state, 1, "hand", MACHAMP)[0])
        state = apply_command(state, EndTurn(1))
        state = apply_command(H.with_coin_results(state, HEADS, HEADS, TAILS, TAILS), UseAttack(0, 0))
        self.assertEqual((state.decision.kind, state.decision.player), ("ko_prevention", 1))
        state = answer(self, H.with_coin_results(state, HEADS), *state.decision.options)
        self.assertEqual((state.players[1].active.damage, state.current_player), (90, 1))


if __name__ == "__main__":
    unittest.main()
