"""v0.332（docs/play-convention-tr53-v0.332.md）: 「きぜつ」しない効果（ゴマゾウの「こらえる」・わるいフォレトスの「こうてつか」）は、残りHPがなくなった時点で残りHPを「10」にする（KS1）
プレイ用の続行規約 PC-KO-SURVIVAL-AT-HP-ZERO@1（開発用の集合 CS-KYUURA-PLAY-TR53@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H9 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_endure_armor_up_v0_110 as T110
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

KS1, KS2 = "UNRESOLVED_KO_SURVIVAL_TIMING", "UNRESOLVED_KO_SURVIVAL_OVERLAP"
HD, TL = CoinSide.HEADS, CoinSide.TAILS
IVYSAUR = "PMCG1-008"  # フシギソウ（1: どくのこな。20 ダメージと「どく」）
PIDGEY = "PMCG1-059"  # ポッポ（0: かぜおこし。10 ダメージと入れ替え）


def endured(key, opponent, *sides, damage=30, coin=HD, **extra):
    """「こらえる」のゴマゾウ（HP 40。ダメージ ``damage``）が、相手の番にワザを受けるところ。"""
    _, given = T110.endured(opponent, coin, phanpy=T110.mon(T110.PHANPY, (T110.F_,), damage=damage, **extra))
    return H.with_coin_results(under(given, key), *sides) if sides else under(given, key)


def bubble(key, *sides, **kw):
    return endured(key, T110.mon(T110.SQUIRTLE, (T110.W,)), *(sides or (HD,)), **kw)


def powder(key):
    """「こうてつか」のわるいフォレトス（HP 60。ダメージ 50）が、フシギソウの「どくのこな」を受けるところ。"""
    _, given = T110.armored(T110.mon(IVYSAUR, (T110.G,) * 3, evolved_from="PMCG1-001"), forretress=T110.mon(T110.FORRETRESS, (T110.G, T110.G), damage=50))
    return under(given, key)


def events(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


class SurvivalAtHpZeroTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 53, "0.332.0", "PC-KO-SURVIVAL-AT-HP-ZERO", (KS1,)
    PATHS, DOC = ("attack_element_target",), "play-convention-tr53-v0.332"
    CARDS = (T110.PHANPY, T110.FORRETRESS, T110.SQUIRTLE, IVYSAUR)

    def stops(self):
        return [("bubble", bubble, UseAttack(1, 0), KS1), ("powder", powder, UseAttack(1, 1), KS1),
                ("gust", lambda key: endured(key, T110.mon(PIDGEY, (T110.W, T110.W))), UseAttack(1, 0), KS1)]

    def test_the_effect_hits_the_pokemon_with_ten_left(self):
        for side, paralyzed in ((HD, True), (TL, False)):
            with self.subTest(side=side):
                state = bubble(tr(53), side)
                phanpy = state.players[0].active
                done = apply_command(state, UseAttack(1, 0))
                got = events(state, done)
                i = got.index("convention_applied")
                self.assertEqual(got[i - 1:i + 3], ["damage", "convention_applied", "knockout_survived", "coin_flip"])
                after = done.find_pokemon(phanpy.pokemon_id)[1]
                self.assertEqual(E.max_hp(done, after) - after.damage, 10)
                self.assertEqual("special_condition" in got, paralyzed)
                self.assertNotIn("knock_out", got)
                self.assertEqual(got.count("knockout_survived"), 1)  # きぜつの判定の窓で、もう一度はたらかない
                self.audited(done)

    def test_poison_then_knocks_it_out_at_the_check(self):
        """「どくのこな」: 残りHP 10 で「どく」になり、そのあとのポケモンチェックの 10 ダメージできぜつする（どくのダメージはワザのダメージではない）。"""
        state = powder(tr(53))
        done = apply_command(state, UseAttack(1, 1))
        got = events(state, done)
        self.assertLess(got.index("knockout_survived"), got.index("special_condition"))
        self.assertEqual([e.get("timing") for e in done.log[len(state.log):] if e["kind"] == "knock_out"], ["pokemon_check"])
        self.audited(done)

    def test_the_switch_happens(self):
        state = endured(tr(53), T110.mon(PIDGEY, (T110.W, T110.W)))
        done = T110.settle(apply_command(state, UseAttack(1, 0)))
        self.assertNotEqual(done.players[0].active.pokemon_id, state.players[0].active.pokemon_id)
        self.assertEqual(len(done.players[1].prizes), len(state.players[1].prizes))
        self.audited(done)

    def test_unchanged_cases(self):
        """致死量でない・効果を受けていない・残りの要素が当たらないワザは、1 つ前の集合と同じログ。"""
        for label, build, index in (("nonlethal", lambda key: bubble(key, damage=0), 0), ("without", lambda key: bubble(key, coin=TL), 0),
                                    ("damage_only", lambda key: endured(key, T110.mon(H.HITMONCHAN, (T110.F_,))), 0)):
            with self.subTest(label=label):
                logs = [[dict(e) for e in apply_command(build(tr(n)), UseAttack(1, index)).log] for n in (52, 53)]
                self.assertEqual(*logs)

    def test_overlaps_still_stop(self):
        """きあいのハチマキもついていれば、順番が決まらないので KS2。"""
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(bubble(tr(53), trainers=[(T110.FOCUS_BAND, None)]), UseAttack(1, 0))
        self.assertEqual(caught.exception.code, KS2)

    def test_audit_detects_tampering(self):
        done = apply_command(bubble(tr(53)), UseAttack(1, 0))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("not_survived", lambda log: log.pop(position(log, kind="knockout_survived"))), ("no_attack", lambda log: [log.pop(i) for i in reversed(range(len(log))) if log[i]["kind"] == "attack"])):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))
        self.assertEqual(len(records(done, self.CONV)), 1)


if __name__ == "__main__":
    unittest.main()
