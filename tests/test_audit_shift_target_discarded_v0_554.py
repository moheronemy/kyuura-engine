"""v0.554（docs/audit-shift-target-discarded-v0.554.md）: 監査の直し。「ダメージシフト」などで、うらの対戦ポケモンが効果を受けるときにおもてになってトラッシュしたとき、自分の側だけ
処理した規約の記録を、誤って指摘していた。対戦の処理は変えていない。"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, PlayTrainer, ResolveDecision, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.test_play_convention_tr11_v0_258 import audited
from tests.test_play_convention_tr158_v0_548 import board as face_down_active
from tests.audit_games import rewritten
from tests.convention_checks import tr
from tests.log_audit import s2a_problems

PSYCHIC = "PMCG1-101"
GOLDUCK = {"card": "PMCG6-038", "evolved_from": ["PMCG6-036"], "energy": [PSYCHIC] * 2, "damage": 30}
MEWTWO = {"card": "PMCG6-055", "energy": [PSYCHIC], "damage": 30}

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


class ShiftTargetDiscardedTest(unittest.TestCase):
    def used(self, attacker, placed):
        """相手がうらのカード ``placed`` をバトル場に出して番を終え、``attacker`` が 1 つめのワザを使う。"""
        state, pid = face_down_active(tr(159), placed, dark=False, other=attacker, retreat=True)
        state = apply_command(state, EndTurn(0))
        state = apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UseAttack(1, 0))
        return state, pid

    def test_shift_and_swap(self):
        for name, attacker, own in (("shift", GOLDUCK, 20), ("swap", MEWTWO, 30)):
            with self.subTest(name=name):
                state, pid = self.used(attacker, H.WATER)
                (record,) = [e for e in state.log if e["kind"] == "convention_applied"]
                self.assertEqual((record["convention"], record["pokemon_id"]), ("PC-COUNTER-SWAP-NOT-DONE", pid))
                self.assertEqual((state.players[1].active.damage, state.find_pokemon(pid)), (own, None))
                self.assertEqual((state.decision.kind, state.decision.player), ("promote_active", 0))
                audited(self, state)
                done = answer(self, state, state.decision.options[0])
                self.assertEqual((done.phase, done.current_player), (Phase.MAIN, 0))

    def test_basic_receives_the_counters(self):
        state, pid = self.used(GOLDUCK, H.RATTATA)
        audited(self, state)
        self.assertEqual((state.find_pokemon(pid)[1].damage, state.players[1].active.damage), (10, 20))

    def test_record_without_the_reason_is_still_reported(self):
        state, pid = self.used(GOLDUCK, H.WATER)
        broken = rewritten(state, lambda log: log.__setitem__(slice(None), [e for e in log if e["kind"] != "secret_plan_discarded"]))
        self.assertTrue([p for p in s2a_problems(broken) if "自分の側だけ" in p])


if __name__ == "__main__":
    unittest.main()
