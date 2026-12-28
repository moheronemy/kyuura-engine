"""v0.555（docs/miracle-energy-before-entry-power-v0.555.md）: 場に出たときの特殊能力を使うかを聞くあいだでも、「ひかる」「やさしい」でないポケモンについているミラクルエネルギーを、
操作の終わりにトラッシュする（v0.554 までは、出すポケモンを選べず、対戦が進まなくなることがあった）。"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, PlayTrainer, ResolveDecision, UnsupportedError, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.test_play_convention_tr11_v0_258 import audited
from dataclasses import replace
from unittest import mock

from kyuura_engine import engine
from kyuura_engine.effects import miracle_settles_in_decision

SURGE, UNOWN, UNOWN_V, MIRACLE = "GD3-021", "PRN-035", "neo4-053", "neo4-113"
DRAGONITE = {"card": "neo4-094", "evolved_from": ["PMCG1-065", "neo4-093"]}  # ［きせきのかぜ］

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


class MiracleBeforeEntryPowerTest(unittest.TestCase):
    def given(self, player, unown=UNOWN, *, front=DRAGONITE):
        return board(player, {"active": front, "bench": [H.CHANSEY], "hand": [SURGE, unown]}, {"active": {"card": H.HITMONCHAN, "energy": [MIRACLE, H.WATER]}, "bench": [H.CHANSEY]})

    def played(self, player, unown=UNOWN, **options):
        state = self.given(player, unown, **options)
        state = apply_command(state, PlayTrainer(player, H.uids(state, player, "hand", SURGE)[0]))
        return answer(self, state, *state.decision.options)

    def test_discarded_before_asking(self):
        for player in (0, 1):
            for unown in (UNOWN, UNOWN_V):
                with self.subTest(player=player, unown=unown):
                    state = self.played(player, unown)
                    self.assertEqual((state.decision.kind, kinds(state)[-1], state.log[-1]["reason"]), ("entry_power", "miracle_energy_discarded", "not_shining_or_light"))
                    self.assertEqual([state.cards[u].card_id for u in state.players[1 - player].active.energy], [H.WATER])
                    state = answer(self, state)
                    self.assertEqual((state.phase, state.decision, state.trainer_in_use), (Phase.MAIN, None, None))

    def test_during_an_attack_it_is_not_moved(self):
        """ワザの途中の機会（続きにワザの段がある）は、そのあとの処理がエネルギーカードを使うかもしれないので、当たらない。"""
        state = self.played(0)
        self.assertTrue(miracle_settles_in_decision(state))
        state.decision = replace(state.decision, context=tuple(c for c in state.decision.context if c[0] != "followup") + (("followup", (("attack", ()),)),))
        self.assertFalse(miracle_settles_in_decision(state))

    def test_dead_end_is_refused_before_playing(self):
        """トラッシュできない決定に進むしかないトレーナーは、使う前に断る（使ったあとで、選べる答えがなくならない）。"""
        state = self.given(0)
        with mock.patch("kyuura_engine.effects.miracle_settles_in_decision", return_value=False), mock.patch.object(engine, "miracle_settles_in_decision", return_value=False):
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", SURGE)[0]))
        self.assertEqual(caught.exception.code, "UNSUPPORTED_MIRACLE_ENERGY_DURING_EFFECT")


if __name__ == "__main__":
    unittest.main()
