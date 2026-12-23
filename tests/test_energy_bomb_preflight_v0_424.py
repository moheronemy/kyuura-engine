"""v0.424（docs/energy-bomb-preflight-v0.424.md）: わるいマルマインの「エナジーボム」の宣言の前の先読みで、同じ基本エネルギーカードの写しを入れかえただけの答えをまとめる。"""

from __future__ import annotations

import itertools
import math
import pathlib
import unittest
from unittest import mock

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack
from kyuura_engine.engine import apply_command_traced
from kyuura_engine.errors import EngineError
from kyuura_engine.resolution import events, preflight
from kyuura_engine.resolution.kernel import DryRunComplete
from tests import helpers as H
from tests import test_held_cards_v0_31_mechanisms as T31

L, P, R, W, G, DCE = H.LIGHTNING, H.PSYCHIC, H.FIRE, H.WATER, H.GRASS, H.DOUBLE_COLORLESS_ENERGY
USE, LIMIT = UseAttack(0, 1), "UNSUPPORTED_PREFLIGHT_LIMIT"
GHOST = T31.mon(H.HAUNTER, (), evolved_from=H.GASTLY)
NINETALES = T31.mon(H.BLAINES_NINETALES, (), damage=30)
BENCHES = {"plain": (H.RATTATA, H.CHANSEY), "transparent": (H.RATTATA, GHOST), "heal": (NINETALES, H.CHANSEY), "both": (GHOST, NINETALES, H.CHANSEY)}


def bomb(energy, bench):
    return T31.board(T31.mon(H.DARK_ELECTRODE, energy), bench=bench)


def tried(state, grouped=True, mode="derived_full"):
    """(受け付けたか・拒否のコードと理由の文, 試した結果の数, 先読みの終わりの盤面（つけた控え・ダメージ・トラッシュ。同じカードは区別しない）の集まり)。"""
    ends = set()
    real = preflight.explore

    def explore(state, body, catalog, **options):
        def seen(res):
            stop = None
            try:
                body(res)
            except DryRunComplete as done:
                stop = done
            p = res.state.players[0]
            cards = lambda uids: tuple(sorted(res.state.cards[u].card_id for u in uids))
            ends.add((tuple((b.damage, cards(b.energy)) for b in p.bench), cards(p.discard)))
            if stop is not None:
                raise stop
        return real(state, seen, catalog, **{**options, "group": grouped})

    with mock.patch.object(preflight, "explore", explore):
        try:
            _, trace = apply_command_traced(state, USE, preflight=mode)
        except EngineError as error:
            return (error.code, str(error)), None, ends
    return "accepted", trace.of(events.PreflightResult)[0].branches, ends


class EnergyBombPreflightTest(unittest.TestCase):
    def test_grouped_and_ungrouped_agree(self):
        """まとめた先読みは、まとめない先読みと同じ答えで、同じ終わりの盤面をすべて試す。数は多くならない。"""
        for (name, bench), energy in itertools.product(BENCHES.items(), ((L, L), (L, L, R), (R, L, R, L), (R, R, L, L), (L, P, L, P), (L, DCE, L, DCE))):
            with self.subTest(bench=name, energy=energy):
                (answer, count, ends), (full_answer, full_count, full_ends) = (tried(bomb(energy, bench), g) for g in (True, False))
                self.assertEqual((answer, ends), (full_answer, full_ends))
                self.assertEqual(answer, "accepted")
                self.assertTrue(ends)
                self.assertLessEqual(count, full_count)

    def test_counts(self):
        """雷 4 枚・超 2 枚（対戦で止まった順）と控え 5 匹: 15,625 通りから 70 × 15 = 1,050 通りになり、上限の中で受け付ける。上限の数は変えていない。"""
        five = (H.RATTATA, H.CHANSEY, H.PIKACHU, H.CHARMANDER, H.BULBASAUR)
        self.assertEqual(preflight.MAX_BRANCHES, 4096)
        answer, count, ends = tried(bomb((L, L, L, P, L, P), five))
        self.assertEqual((answer, count, len(ends)), ("accepted", math.comb(8, 4) * math.comb(6, 4), 1050))
        self.assertEqual(tried(bomb((L, L, L, P, L, P), five), grouped=False)[0][0], LIMIT)
        for mode in ("derived", "legacy"):
            self.assertEqual(tried(bomb((L, L, L, P, L, P), five), mode=mode)[0], "accepted")

    def test_special_energy_is_not_grouped(self):
        self.assertEqual(tried(bomb((L, L, DCE, DCE), (H.RATTATA, H.CHANSEY)))[1], 3 * 4)

    def test_the_player_still_chooses_every_pokemon(self):
        """まとめるのは先読みだけ。実際の決定では、どのカードも、どの控えにもつけられる（あとのカードを、前の控えにも）。"""
        state = H.apply_kernel(bomb((L, L, L), (H.RATTATA, H.CHANSEY)), USE)
        for choice in (1, 0, 1):
            self.assertEqual(state.decision.options, tuple(b.pokemon_id for b in state.players[0].bench))
            state = H.apply_kernel(state, ResolveDecision(0, state.decision.id, (state.decision.options[choice],)))
        self.assertEqual([len(b.energy) for b in state.players[0].bench], [1, 2])

    def test_a_board_over_the_limit_still_stops(self):
        five = (H.RATTATA, H.CHANSEY, H.PIKACHU, H.CHARMANDER, H.BULBASAUR)
        state = bomb((L, L, P, R, W, G), five)
        with self.assertRaises(UnsupportedError) as caught:
            H.apply_kernel(state, USE)
        self.assertEqual(caught.exception.code, LIMIT)

    def test_document(self):
        text = (pathlib.Path(__file__).resolve().parent.parent / "docs/energy-bomb-preflight-v0.424.md").read_text(encoding="utf-8")
        for word in ("15,625", "1,050", "4,096", LIMIT, "MoveOwnEnergyToBench"):
            self.assertIn(word, text)


if __name__ == "__main__":
    unittest.main()
