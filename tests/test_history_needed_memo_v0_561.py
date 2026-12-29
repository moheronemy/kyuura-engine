"""v0.561（docs/history-needed-memo-v0.561.md）: 履歴の記録が要るかの答えを、カードの定義と効果の登録表の組ごとに覚えて使い回す。答えと対戦の結果は変わらない。"""

from __future__ import annotations

import unittest
from types import MappingProxyType
from unittest import mock

from kyuura_engine import EndTurn, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine import history
from kyuura_engine.cards import load_card_pool
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests import helpers as H
from tests.test_energy_bomb_face_down_v0_560 import PLAN, board, placed_face_down

SMEARGLE = next(key.card_id for key, entry in sorted(E.DEFAULT_EFFECTS._attacks.items()) if entry.effect.reads_turn_history)
LATEST = max(FORMAT_VERSIONS)
QUESTIONS = ((history.history_needed, "_scan_history"), (history.turn_history_needed, "_scan_turn_history"))


def plain(card=H.CHANSEY):
    return board(0, {"active": card}, {"active": H.CHANSEY}, None)


def directly(scan, state):
    """0.560.0 までと同じ、覚えずに毎回調べる動作。"""
    return scan(state)


class RememberedAnswerTest(unittest.TestCase):
    def same(self, state, expected=None):
        got = tuple(ask(state) for ask, _ in QUESTIONS)
        self.assertEqual(got, tuple(getattr(history, scan)(state) for _, scan in QUESTIONS))
        self.assertEqual(got, tuple(ask(state) for ask, _ in QUESTIONS))  # 2 回目は覚えた答え
        if expected is not None:
            self.assertEqual(got, expected)

    def test_answers(self):
        self.same(plain(), (False, False))
        self.same(plain(H.SPEAROW), (True, False))
        self.assertTrue(history.turn_history_needed(plain(SMEARGLE)))
        self.same(plain(SMEARGLE))

    def test_new_definitions_or_effects_are_asked_again(self):
        """同じ状態でも、カードの定義か効果の登録表を入れかえたら、調べ直す。"""
        state = plain()
        self.same(state, (False, False))
        old = state.definitions
        state.definitions = MappingProxyType({**old, H.SPEAROW: load_card_pool().get(H.SPEAROW)})
        self.same(state, (True, False))
        effects = state.effects
        state.effects = E.EffectRegistry("empty", {})
        self.same(state, (False, False))
        state.effects = effects
        self.same(state, (True, False))
        state.definitions = old
        self.same(state, (False, False))

    def test_the_number_kept_is_limited_and_ids_are_not_confused(self):
        """定義を作っては捨てることを、上限より多くくり返しても、答えを取り違えない。"""
        state, base, pool = plain(), plain().definitions, load_card_pool()
        for i in range(3 * history._ANSWERS_LIMIT):
            extra = {H.SPEAROW: pool.get(H.SPEAROW)} if i % 3 == 0 else {}
            state.definitions = MappingProxyType({**base, **extra})
            self.assertEqual((history.history_needed(state), history.turn_history_needed(state)), (bool(extra), False))
            self.assertLessEqual(len(history._ANSWERS), history._ANSWERS_LIMIT)


class FaceDownCheckTest(unittest.TestCase):
    """相手の控えにうらのカードがいるときの確かめ（ありうるカードを 1 枚ずつ当てはめる）。"""

    def attacked(self, player):
        """``player`` の相手がうらのカードをベンチに出して番を終え、``player`` がベンチにもダメージのあるワザを使うところ。"""
        other = 1 - player
        state = board(other, {"active": H.CHANSEY, "bench": [H.SPEAROW], "hand": [PLAN, H.RATTATA]}, {"active": {"card": "neo4-084", "energy": [H.METAL_ENERGY_NEO1] * 2 + [H.FIGHTING] * 2}, "bench": [H.CHANSEY]}, None)
        state, card, _ = placed_face_down(state, other, H.RATTATA)
        state = H.with_coin_results(apply_command(state, EndTurn(other)), H.CoinSide.HEADS)
        self.assertEqual((state.current_player, state.face_down_cards), (player, (card,)))
        names = [a.name_ja for a in load_card_pool().get("neo4-084").attacks]
        return state, UseAttack(player, names.index("アースクラッシュ"))

    def test_scans_do_not_grow_with_the_trials(self):
        """カードの定義をすべて見るのは、本当の状態と確かめの状態の 2 組で、問いごとに 1 回ずつまで（0.560.0 では、試すたびに何度も見ていた）。"""
        state, command = self.attacked(0)
        counts, patches = {}, []
        for _, name in QUESTIONS:
            def counting(s, real=getattr(history, name), name=name):
                counts[name] = counts.get(name, 0) + 1
                return real(s)
            patches.append(mock.patch.object(history, name, counting))
        with patches[0], patches[1]:
            apply_command(state, command)
        self.assertEqual(set(counts), {name for _, name in QUESTIONS})
        self.assertLessEqual(max(counts.values()), 2)

    def test_the_result_is_the_same_as_without_remembering(self):
        for player in (0, 1):
            with self.subTest(player=player):
                state, command = self.attacked(player)
                got = apply_command(state, command)
                with mock.patch.object(history, "_remembered", directly):
                    want = apply_command(state, command)
                self.assertTrue(any(p.damage for p in got.players[1 - player].bench))
                self.assertEqual(state_to_dict(got, format_version=LATEST), state_to_dict(want, format_version=LATEST))
                self.assertTrue(got.players[1 - player].active.history)  # 受けた記録もある（オニスズメがいる対戦）


if __name__ == "__main__":
    unittest.main()
