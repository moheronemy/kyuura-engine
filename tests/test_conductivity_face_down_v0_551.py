"""v0.551（docs/conductivity-face-down-v0.551.md）: うらのカード（マチスの秘策）に手札からエネルギーをつけ、相手の［かんでん］のダメージを受けるとき、のせる前におもてにする
（v0.550 までは、うらのままダメージをのせて、状態の確かめのエラーになっていた）。"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, Phase, PlayTrainer, ResolveDecision, Retreat, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.test_play_convention_tr11_v0_258 import audited

PLAN = "PMCG5-093"
AMPHAROS = {"card": "neo4-046", "evolved_from": ["neo1-038", "neo4-044"]}
RHYDON = {"card": "PMCG5-055", "evolved_from": ["PMCG5-049"]}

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


def placed_face_down(state, player, card_id):
    """``player`` が「マチスの秘策」で、手札の ``card_id`` をうらにしてベンチに出した状態と、そのカード・場の番号。"""
    card = H.uids(state, player, "hand", card_id)[0]
    state = apply_command(state, PlayTrainer(player, H.uids(state, player, "hand", PLAN)[0]))
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, (card,) if card in d.options else d.options[:1]))
    assert state.face_down_cards == (card,)
    return state, card, next(p for p in state.players[player].in_play() if p.card == card).pokemon_id


class ConductivityFaceDownTest(unittest.TestCase):
    def attached(self, player, placed, *, active=False, bench=(H.CHANSEY,), key=KEY):
        """``placed`` をうらにして出し（``active`` なら、にげてバトル場に出し）、水エネルギーをつけた状態と、そのポケモンの場の番号。"""
        front = {"card": H.CHANSEY, "energy": [H.WATER]}
        state = board(player, {"active": front, "bench": list(bench), "hand": [PLAN, placed, H.FIRE]}, {"active": H.CHANSEY, "bench": [AMPHAROS]}, key)
        state, card, pid = placed_face_down(state, player, placed)
        if active:
            state = apply_command(state, Retreat(player, tuple(state.players[player].active.energy), card))
        self.assertEqual(state.face_down_cards, (card,))
        done = apply_command(state, AttachEnergy(player, H.uids(state, player, "hand", H.FIRE)[0], card))
        audited(self, done)
        return done, pid

    def test_basic_is_revealed_and_damaged(self):
        for player in (0, 1):
            for active in (False, True):
                for key in (KEY, None):
                    with self.subTest(player=player, active=active, key=key):
                        done, pid = self.attached(player, H.RATTATA, active=active, key=key)
                        self.assertEqual(kinds(done)[-3:], ["attach_energy", "secret_plan_revealed", "conductivity"])
                        pokemon = done.find_pokemon(pid)[1]
                        self.assertEqual((pokemon.damage, len(pokemon.energy), done.face_down_cards, done.phase), (10, 1, (), Phase.MAIN))
                        self.assertEqual((done.log[-2]["cause"], done.log[-2]["by_player"]), ("damage", 1 - player))

    def test_not_a_basic_is_discarded_without_damage(self):
        for player in (0, 1):
            with self.subTest(player=player):
                done, pid = self.attached(player, H.WATER)
                self.assertEqual(kinds(done)[-3:], ["attach_energy", "secret_plan_revealed", "secret_plan_discarded"])
                self.assertEqual((done.find_pokemon(pid), done.phase, done.decision, [len(p.prizes) for p in done.players]), (None, Phase.MAIN, None, [4, 4]))
                self.assertIn(H.FIRE, [done.cards[u].card_id for u in done.players[player].discard])

    def test_discarded_active_is_replaced(self):
        done, pid = self.attached(0, H.WATER, active=True)
        self.assertEqual((done.decision.kind, done.decision.player, done.players[0].active), ("promote_active", 0, None))
        done = answer(self, done, done.decision.options[0])
        self.assertEqual((done.phase, done.current_player, done.decision, [len(p.prizes) for p in done.players]), (Phase.MAIN, 0, None, [4, 4]))

    def test_bench_guard_is_asked_after_revealing(self):
        done, pid = self.attached(0, H.RATTATA, bench=(RHYDON,))
        self.assertEqual((done.decision.kind, kinds(done)[-1]), ("bench_guard", "secret_plan_revealed"))
        for used, damage in ((True, 0), (False, 10)):
            with self.subTest(used=used):
                after = answer(self, done, *(done.decision.options[:1] if used else ()))
                self.assertEqual((after.find_pokemon(pid)[1].damage, after.phase), (damage, Phase.MAIN))
        gone, _ = self.attached(0, H.WATER, bench=(RHYDON,))
        self.assertIsNone(gone.decision)


if __name__ == "__main__":
    unittest.main()
