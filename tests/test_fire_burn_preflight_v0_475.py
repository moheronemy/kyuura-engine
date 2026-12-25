"""v0.475（docs/fire-burn-preflight-v0.475.md）: ブーバーの「ファイヤーバーン」の宣言の前の先読みでも、特殊能力のない控えの同じ基本エネルギーカードを、枚数だけにまとめる。"""

from __future__ import annotations

import pathlib
import unittest
from unittest import mock

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack
from kyuura_engine import effects as E
from kyuura_engine.resolution import preflight
from tests import helpers as H
from tests import test_fire_rush_preflight_v0_446 as T446
from tests import test_variable_coins_search_attachments_v0_113 as T113

F, W, L = H.FIRE, H.WATER, H.LIGHTNING
RECYCLE = "neo1-096"
MAGMARS = ("QSG-012", "ES3-012")
USE, LIMIT = UseAttack(0, 0), T446.LIMIT
mon, CHANSEY, plain, HAUNTER = T446.mon, T446.CHANSEY, T446.plain, T446.HAUNTER


def burn(own, bench, opponent=None, card="QSG-012"):
    return T113.board(mon(card, own), bench=bench, opponent=opponent or mon(CHANSEY))


def tried(state, **options):
    with mock.patch.object(T446, "USE", USE):
        return T446.tried(state, **options)


def stopped():
    """対戦で止まった場面（0.473.0 の全デッキの対戦）の、番のプレイヤーの場。"""
    return burn((F, F, L, F, F, F, F, RECYCLE, F), [
        mon("QSG-011", (F, F, F), evolved_from="QSG-010"), mon("neo4-025", (F, F, F, RECYCLE, F)),
        mon("neo4-019", (L, F, L, RECYCLE), evolved_from="neo2-049"), mon("PF1-005", (F, F, F, L), evolved_from="PF1-004"), mon("QSG-010", (F, F, F))])


class FireBurnPreflightTest(unittest.TestCase):
    def test_grouped_and_ungrouped_agree(self):
        """まとめた先読みは、まとめない先読みと同じ答えで、同じ終わりの場をすべて試す。数は多くならない。"""
        for card in MAGMARS:
            cases = {
                "控え 3 匹": burn((F, F), plain(2, 1, 2), card=card),
                "ほかの色もつく": burn((F, W), [mon(H.CHARMANDER, (W, F, F)), mon(H.PIKACHU, (F, L))], card=card),
                "とうめいの控え": burn((F,), [HAUNTER, *plain(2, 1)], card=card),
                "とうめいの控え 2 匹": burn((F,), [HAUNTER, HAUNTER, *plain(1)], card=card),
                "ダメージを受けない相手": burn((F, F), plain(2, 1), mon(CHANSEY, prevent_damage=T113.TURN - 1), card=card),
                "きぜつする相手": burn((F, F), plain(2, 2), mon(H.RATTATA), card=card),
                "キュウコン 2 匹": burn((F,), [mon(H.BLAINES_NINETALES, (F, F))] * 2, card=card),
            }
            for name, state in cases.items():
                with self.subTest(card=card, name=name):
                    (answer, count, ends), (full_answer, full_count, full_ends) = tried(state), tried(state, grouped=False)
                    self.assertEqual((answer, ends), (full_answer, full_ends))
                    if answer == "accepted":
                        self.assertTrue(ends)
                        self.assertLessEqual(count, full_count)
            self.assertEqual(tried(cases["控え 3 匹"])[0], "accepted")

    def test_the_stopped_board(self):
        """止まった場面: 使い手の炎 7 枚と控えの炎 14 枚なので、(7 + 1) × (14 + 1) 通り。0 枚（「のぞむなら」）も試す。上限の数は変えていない。"""
        self.assertEqual(preflight.MAX_BRANCHES, 4096)
        state = stopped()
        self.assertFalse(any(E.powers_of(state, p) for p in state.players[0].in_play()))
        self.assertEqual(tried(state)[:2], ("accepted", 120))
        self.assertEqual(tried(state, grouped=False)[0][0], LIMIT)
        for mode in ("derived", "legacy"):
            self.assertEqual(tried(stopped(), mode=mode)[0], "accepted")

    def test_the_player_still_chooses_every_card(self):
        """まとめるのは先読みだけ。実際の決定では、どのポケモンのどのカードも選べ、枚数ぶんのダメージになる。"""
        state = stopped()
        asked = H.apply_kernel(state, USE)
        self.assertEqual((len(asked.decision.options), asked.decision.min_choices, asked.decision.max_choices), (21, 0, 21))
        last = asked.players[0].bench[4]
        done = H.apply_kernel(asked, ResolveDecision(0, asked.decision.id, tuple(last.energy)))
        self.assertEqual([len(p.energy) for p in done.players[0].in_play()], [9, 3, 5, 4, 4, 0])
        printed = state.definitions["QSG-012"].attacks[0].damage
        self.assertEqual(done.players[1].active.damage, printed + 30)
        none = H.apply_kernel(asked, ResolveDecision(0, asked.decision.id, ()))
        self.assertEqual(none.players[1].active.damage, printed)

    def test_a_board_over_the_limit_still_stops(self):
        """特殊能力を持つ控えはまとめないので、多くつくと今までどおり止まる。"""
        ninetales = mon(H.BLAINES_NINETALES, (F,) * 6)
        with self.assertRaises(UnsupportedError) as caught:
            H.apply_kernel(burn((F, F), [ninetales] * 4), USE)
        self.assertEqual(caught.exception.code, LIMIT)

    def test_document(self):
        text = (pathlib.Path(__file__).resolve().parent.parent / "docs/fire-burn-preflight-v0.475.md").read_text(encoding="utf-8")
        for word in ("120", "4,096", LIMIT, "OptionalDiscardForBonus"):
            self.assertIn(word, text)


if __name__ == "__main__":
    unittest.main()
