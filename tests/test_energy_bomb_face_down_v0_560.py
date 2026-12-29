"""v0.560（docs/energy-bomb-face-down-v0.560.md）: 「エナジーボム」でエネルギーをつけるうらのカード（マチスの秘策）が、「たねポケモン」でなくトラッシュする場面。"""

from __future__ import annotations

import itertools
import unittest

from kyuura_engine import Phase, PlayTrainer, ResolveDecision, UseAttack, apply_command
from tests import helpers as H
from tests.test_energy_bomb_preflight_v0_424 import GHOST, tried
from tests.test_face_down_replacement_discarded_v0_552 import PLAN, answer, board, placed_face_down

L, F, DCE = H.LIGHTNING, H.FIGHTING, H.DOUBLE_COLORLESS_ENERGY
SETS = (None, "CS-KYUURA-PLAY-TR161")


def bomb(player, energy, bench, placed=H.WATER, key=None):
    """``player`` のわるいマルマインが ``energy`` をつけ、控えに ``bench`` とうらの ``placed`` がいるところと、うらのカード・その場の番号。"""
    state = board(player, {"active": {"card": H.DARK_ELECTRODE, "evolved_from": [H.ROCKET_VOLTORB], "energy": list(energy)}, "bench": list(bench), "hand": [PLAN, placed]},
                  {"active": H.CHANSEY, "bench": [H.CHANSEY]}, key)
    return placed_face_down(state, player, placed)


def moves(state, start):
    """ワザの処理で、エネルギーカードをつけた・トラッシュした記録（つけた先か、トラッシュの理由）。"""
    return [e["to_pokemon_id"] if e["kind"] == "attack_attach_energy" else e["reason"] for e in state.log[start:] if e["kind"] in ("attack_attach_energy", "discard_energy")]


class EnergyBombFaceDownTest(unittest.TestCase):
    def test_every_order_of_choices(self):
        """3 枚とも、うらのカードと控えのどちらにもつけられる。うらのカードを選ぶとトラッシュし、そのエネルギーカードもトラッシュ。残りは控えにつける。"""
        for key, player, energy in itertools.product(SETS, (0, 1), ((L, L, L), (L, F, L))):
            start, card, pid = bomb(player, energy, (H.CHANSEY,), key=key)
            other = next(p.pokemon_id for p in start.players[player].bench if p.pokemon_id != pid)
            for at in (0, 1, 2, None):  # うらのカードを選ぶ番目
                with self.subTest(key=key, player=player, energy=energy, at=at):
                    state = apply_command(start, UseAttack(player, 1))
                    for i in range(3):
                        self.assertEqual(state.decision.options, (other,) if at is not None and i > at else (other, pid))
                        state = answer(self, state, pid if i == at else other)
                    self.assertEqual(moves(state, len(start.log)), ["evaded" if i == at else other for i in range(3)])
                    me = state.players[player]
                    self.assertEqual((state.phase, state.current_player, me.active.energy, len(me.bench[0].energy)), (Phase.MAIN, 1 - player, [], 3 if at is None else 2))
                    self.assertEqual((card in me.discard, state.face_down_cards), (at is not None, (card,) if at is None else ()))

    def test_the_only_bench_card_is_discarded(self):
        """控えがうらのカードだけなら、トラッシュして控えがいなくなり、残りのエネルギーカードはすべてトラッシュする。"""
        for key, player, energy in itertools.product(SETS, (0, 1), ((L, L), (L, L, L), (L, F, L), (L, L, DCE))):
            with self.subTest(key=key, player=player, energy=energy):
                start, card, pid = bomb(player, energy, (), key=key)
                held = list(start.players[player].active.energy)
                state = answer(self, apply_command(start, UseAttack(player, 1)), pid)
                me = state.players[player]
                self.assertEqual(moves(state, len(start.log)), ["evaded"] + ["no_bench"] * (len(energy) - 1))
                self.assertEqual((state.decision, state.phase, state.current_player, me.active.energy, me.bench), (None, Phase.MAIN, 1 - player, [], []))
                self.assertTrue(set(held) | {card} <= set(me.discard))

    def test_a_basic_pokemon_stays(self):
        start, _, pid = bomb(0, (L, L, L), (), placed=H.RATTATA)
        state = apply_command(start, UseAttack(0, 1))
        for _ in range(3):
            state = answer(self, state, pid)
        self.assertEqual((moves(state, len(start.log)), len(state.players[0].bench[0].energy)), ([pid] * 3, 3))

    def test_grouped_and_ungrouped_agree(self):
        """v0.424 のまとめた先読みは、うらのカードがトラッシュする盤面でも、まとめない先読みと同じ終わりの盤面をすべて試す。"""
        for energy, bench in itertools.product(((L, L), (L, L, L), (L, F, L), (L, F, L, F), (L, L, DCE)), ((), (H.CHANSEY,), (H.CHANSEY, H.RATTATA), (GHOST, H.CHANSEY))):
            for first in (False, True):  # うらのカードがベンチの始めにいるか、終わりにいるか
                with self.subTest(energy=energy, bench=bench, first=first):
                    state, _, _ = bomb(0, energy, bench)
                    if first:
                        state.players[0].bench.insert(0, state.players[0].bench.pop())
                    (result, count, ends), (full, full_count, full_ends) = (tried(state, g) for g in (True, False))
                    self.assertEqual((result, full, ends), ("accepted", "accepted", full_ends))
                    self.assertLessEqual(count, full_count)

    def test_two_face_down_cards(self):
        """うらのカード 2 枚だけの控え: 2 枚とも選ぶとどちらもトラッシュし、3 枚目のエネルギーカードもトラッシュする。"""
        state = board(0, {"active": {"card": H.DARK_ELECTRODE, "evolved_from": [H.ROCKET_VOLTORB], "energy": [L] * 3}, "bench": [], "hand": [PLAN, PLAN, H.WATER, H.FIRE]},
                      {"active": H.CHANSEY, "bench": [H.CHANSEY]}, None)
        state, _, first = placed_face_down(state, 0, H.WATER)
        card = H.uids(state, 0, "hand", H.FIRE)[0]
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", PLAN)[0]))
        state = apply_command(state, ResolveDecision(0, state.decision.id, (card,)))
        second = next(p for p in state.players[0].bench if p.card == card).pokemon_id
        done = answer(self, answer(self, apply_command(state, UseAttack(0, 1)), first), second)
        self.assertEqual((moves(done, len(state.log)), done.players[0].bench, done.current_player), (["evaded", "evaded", "no_bench"], [], 1))


if __name__ == "__main__":
    unittest.main()
