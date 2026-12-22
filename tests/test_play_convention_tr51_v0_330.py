"""v0.330（docs/play-convention-tr51-v0.330.md）: ［へんしん］のメタモンのエネルギーは、必要なエネルギーに無色がまじるワザ（ニョロボンの「みずでっぽう」など）の「多いエネルギー」でも、
どの色としても数える（TE1）プレイ用の続行規約 PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED@1（開発用の集合 CS-KYUURA-PLAY-TR51@1。v0.275 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests import test_play_convention_tr28_v0_275 as T28
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

TE1 = T28.TE1
POLIWRATH = "PMCG1-033"  # ニョロボン（みずでっぽう: 水 水 無色）
WATER_GUN = load_card_pool().definitions[POLIWRATH].attacks[0]


def poliwrath(energy=()):
    pool = load_card_pool().definitions
    middle = next(c for c, d in pool.items() if d.name_ja == "ニョロゾ")
    basic = next(c for c, d in pool.items() if d.name_ja == "ニョロモ")
    return {"card": POLIWRATH, "energy": list(energy), "evolved_from": [basic, middle]}


def board(key, fire=5, *, other=(), mine=None):
    """［へんしん］のメタモン（「炎」``fire`` 枚）が、ニョロボンの姿で「みずでっぽう」を使う。"""
    active = {"card": H.DITTO, "energy": [H.FIRE] * fire + list(other)} if mine is None else mine
    return under(H.build_test_state([{"active": active, "bench": [H.RATTATA]}, {"active": poliwrath(), "bench": [H.RATTATA]}], turn_number=T28.TURN), key)


def dealt(state):
    return [e["amount"] for e in state.log if e["kind"] == "damage"][-1]


class MixedCostTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 51, "0.330.0", "PC-TRANSFORM-ENERGY-ANY-COLOR-EXTENDED", (TE1,), T28.CONV_ID
    PATHS, DOC = ("extra_energy_damage_mixed",), "play-convention-tr51-v0.330"
    CARDS = (POLIWRATH, H.DITTO)

    def stops(self):
        return [("water_gun", board, UseAttack(0, 0), TE1)]

    def test_all_of_them_count(self):
        """目安 30 に、必要な 3 個より多い 1 個につき 10（2 個まで）。"""
        for fire, expected in ((4, WATER_GUN.damage + 10), (5, WATER_GUN.damage + 20), (6, WATER_GUN.damage + 20)):
            with self.subTest(fire=fire):
                done = apply_command(board(tr(51), fire), UseAttack(0, 0))
                self.assertEqual(dealt(done), expected)
                (record,) = records(done, self.CONV)
                self.assertEqual((record["source"], record["element"], record["energy_type"]), (f"{POLIWRATH}#0", self.PATHS[0], "water"))
                self.audited(done)

    def test_the_same_damage_as_a_real_poliwrath_with_water(self):
        for count in (3, 4, 5, 6):
            with self.subTest(count=count):
                real = apply_command(board(tr(51), mine=poliwrath([H.WATER] * count)), UseAttack(0, 0))
                self.assertEqual(records(real, self.CONV), [])
                if count > 3:
                    self.assertEqual(dealt(apply_command(board(tr(51), count), UseAttack(0, 0))), dealt(real))

    def test_special_energy_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(51), 3, other=(H.DOUBLE_COLORLESS_ENERGY,)), UseAttack(0, 0))
        self.assertEqual(caught.exception.code, TE1)

    def test_earlier_sites_are_the_same(self):
        """v0.275 の箇所は、規約の名前のほかは 1 つ前の集合と同じログ。"""
        for name in T28.SCENES:
            with self.subTest(name=name):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T28.played(name, tr(n))[1].log] for n in (50, 51)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)
        self.audited(T28.played("ember", tr(51))[1])

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(51)), UseAttack(0, 0))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{POLIWRATH}#1")),
                              ("other_color", lambda log: log[at(log)].update(energy_type="metal")), ("other_element", lambda log: log[at(log)].update(element="coins")),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
