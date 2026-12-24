"""v0.446（docs/fire-rush-preflight-v0.446.md）: わるいバクフーンの「ファイヤーラッシュ」の宣言の前の先読みで、特殊能力のない控えの同じ基本エネルギーカードを、枚数だけにまとめる。"""

from __future__ import annotations

import pathlib
import unittest
from unittest import mock

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack
from kyuura_engine import effects as E
from kyuura_engine.engine import apply_command_traced
from kyuura_engine.errors import EngineError
from kyuura_engine.resolution import events, preflight
from kyuura_engine.resolution.kernel import DryRunComplete
from tests import helpers as H
from tests import test_variable_coins_search_attachments_v0_113 as T113

F, W, L = H.FIRE, H.WATER, H.LIGHTNING
mon, TYPHLOSION, CHANSEY = T113.mon, T113.DARK_TYPHLOSION, T113.CHANSEY
USE, LIMIT = UseAttack(0, 1), "UNSUPPORTED_PREFLIGHT_LIMIT"
HAUNTER = mon(H.HAUNTER, (F, F), evolved_from=H.GASTLY)  # ［とうめい］


def rush(own, bench, opponent=None):
    return T113.board(mon(TYPHLOSION, own), bench=bench, opponent=opponent or mon(CHANSEY))


def plain(*counts):
    return [mon(H.CHARMANDER, (F,) * count) for count in counts]


def tried(state, grouped=True, mode="derived_full"):
    """(受け付けたか・拒否のコードと理由の文, 試した結果の数, 終わりの場の集まり)。終わりの場は、特殊能力のない控えに残る枚数の分け方を区別しない（合計だけ）。"""
    ends = set()
    real = preflight.explore

    def explore(state, body, catalog, **options):
        def seen(res):
            stop = None
            try:
                body(res)
            except DryRunComplete as done:
                stop = done
            s = res.state
            cards = lambda uids: tuple(sorted(s.cards[u].card_id for u in uids))
            shared = {p.pokemon_id for p in s.players[0].bench if not E.powers_of(s, p)}
            ends.add((
                tuple((p.pokemon_id, p.damage, None if p.pokemon_id in shared else cards(p.energy)) for side in s.players for p in side.in_play()),
                cards(uid for p in s.players[0].bench if p.pokemon_id in shared for uid in p.energy),
                tuple(cards(side.discard) for side in s.players),
            ))
            if stop is not None:
                raise stop
        return real(state, seen, catalog, **{**options, "group": grouped})

    with mock.patch.object(preflight, "explore", explore):
        try:
            _, trace = apply_command_traced(state, USE, preflight=mode)
        except EngineError as error:
            return (error.code, str(error)), None, ends
    return "accepted", trace.of(events.PreflightResult)[0].branches, ends


class FireRushPreflightTest(unittest.TestCase):
    def test_grouped_and_ungrouped_agree(self):
        """まとめた先読みは、まとめない先読みと同じ答えで、同じ終わりの場をすべて試す。数は多くならない。"""
        cases = {
            "控え 3 匹": rush((F, F), plain(2, 1, 2)),
            "ほかの色もつく": rush((F, W), [mon(H.CHARMANDER, (W, F, F)), mon(H.PIKACHU, (F, L))]),
            "とうめいの控え": rush((F,), [HAUNTER, *plain(2, 1)]),
            "とうめいの控え 2 匹": rush((F,), [HAUNTER, HAUNTER, *plain(1)]),
            "ダメージを受けない相手": rush((F, F), plain(2, 1), mon(CHANSEY, prevent_damage=T113.TURN - 1)),
            "きぜつする相手": rush((F, F), plain(2, 2), mon(H.RATTATA)),
        }
        for name, state in cases.items():
            with self.subTest(name=name):
                (answer, count, ends), (full_answer, full_count, full_ends) = tried(state), tried(state, grouped=False)
                self.assertEqual((answer, ends), (full_answer, full_ends))
                if answer == "accepted":
                    self.assertTrue(ends)
                    self.assertLessEqual(count, full_count)
        self.assertEqual(tried(cases["とうめいの控え"])[0], "accepted")
        self.assertNotEqual(tried(cases["とうめいの控え 2 匹"])[0], "accepted")  # T27 は、まとめても見つかる
        self.assertNotEqual(tried(cases["ダメージを受けない相手"])[0], "accepted")  # v0.4b の問い

    def test_counts_of_the_stopped_boards(self):
        """対戦で止まった 5 つの場面（使い手 6 枚と控え）: 使い手の枚数 a と控えの合計 b ごとに、a + b 枚のコインの「おもて」の数だけを試す。上限の数は変えていない。"""
        self.assertEqual(preflight.MAX_BRANCHES, 4096)
        for bench, expected in (((3, 1, 3, 2, 0), 594), ((3, 1, 4, 2, 0), 692), ((4, 1, 4, 2, 0), 797), ((4, 1, 4, 2, 1), 909), ((7, 2, 3, 1, 0), 1028)):
            with self.subTest(bench=bench):
                state = rush((F,) * 6, plain(*bench))
                total = sum(a + b + 1 for a in range(7) for b in range(sum(bench) + 1)) - 1  # 0 枚は試さない
                self.assertEqual((total, tried(state)[:2]), (expected, ("accepted", expected)))
        self.assertEqual(tried(rush((F,) * 6, plain(3, 1, 3, 2, 0)), grouped=False)[0][0], LIMIT)
        for mode in ("derived", "legacy"):
            self.assertEqual(tried(rush((F,) * 6, plain(3, 1, 3, 2, 0)), mode=mode)[0], "accepted")

    def test_pokemon_with_powers_are_not_grouped(self):
        """特殊能力を持つ控えは、ポケモンごとに分けたまま（最大HP がついているエネルギーで変わるもの・［とうめい］など）。"""
        ninetales = mon(H.BLAINES_NINETALES, (F, F))
        state = rush((F,), [ninetales, ninetales])
        self.assertTrue(all(E.powers_of(state, p) for p in state.players[0].bench))
        self.assertEqual(tried(state)[1:], tried(state, grouped=False)[1:])

    def test_the_player_still_chooses_every_card(self):
        """まとめるのは先読みだけ。実際の決定では、どの控えのどのカードも選べる。"""
        state = rush((F, F), plain(2, 2))
        asked = H.apply_kernel(state, USE)
        last = state.players[0].bench[1]
        self.assertEqual(len(asked.decision.options), 6)
        done = H.apply_kernel(asked, ResolveDecision(0, asked.decision.id, tuple(last.energy)))
        self.assertEqual([len(p.energy) for p in done.players[0].in_play()], [2, 2, 0])

    def test_a_board_over_the_limit_still_stops(self):
        ninetales = mon(H.BLAINES_NINETALES, (F, F, F, F))
        with self.assertRaises(UnsupportedError) as caught:
            H.apply_kernel(rush((F,) * 4, [ninetales] * 4), USE)
        self.assertEqual(caught.exception.code, LIMIT)

    def test_document(self):
        text = (pathlib.Path(__file__).resolve().parent.parent / "docs/fire-rush-preflight-v0.446.md").read_text(encoding="utf-8")
        for word in ("1,028", "4,096", LIMIT, "DiscardFieldEnergyAnyNumber"):
            self.assertIn(word, text)


if __name__ == "__main__":
    unittest.main()
