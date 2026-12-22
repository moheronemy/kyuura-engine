"""v0.356（docs/play-convention-tr65-v0.356.md）: 「かみなりショック」で、ひらいしんマーカーのある相手の対戦ポケモンが、2 つのダメージを別々に受ける（HR1）プレイ用の続行規約
PC-MARKED-DEFENDER-DAMAGES-SEPARATE@1（開発用の集合 CS-KYUURA-PLAY-TR65@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J8 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from tests import helpers as H
from tests import test_marker_check_field_reset_v0_91 as T91
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HR1, ELECTABUZZ, ROD, L = T91.HR1, T91.ELECTABUZZ, T91.MARKER_LIGHTNING_ROD, T91.L
KAKUNA, WEEDLE, CLEFABLE, CLEFAIRY = "neo2-007", "neo2-002", "PMCG2-044", H.CLEFAIRY  # コクーン（どくをだす）・ピクシー（ちいさくなる）


def pluspower(key, marked=True):
    return under(T91.board(T91.mon(ELECTABUZZ, (L, L), trainers=[(H.PLUSPOWER, T91.TURN)]), opponent=T91.mon(H.CHANSEY, markers=[ROD] if marked else [])), key)


def defender(key):
    return under(T91.board(T91.mon(ELECTABUZZ, (L, L)), opponent=T91.mon(H.CHANSEY, markers=[ROD], trainers=[(H.DEFENDER, T91.TURN)])), key)


def guarded(key, card, below, energy, index, damage=0):
    """相手（プレイヤー 1）がワザを使って番を終えたあと、エレブーの番。"""
    state = H.build_test_state([{"active": {"card": ELECTABUZZ, "energy": [L, L]}, "bench": [H.CHANSEY]},
                                {"active": {"card": card, "evolved_from": below, "energy": list(energy), "markers": [ROD], "damage": damage}, "bench": [H.RATTATA]}], current_player=1, turn_number=6)
    return under(apply_command(state, UseAttack(1, index)), key)


def kakuna(key, damage=0):
    return guarded(key, KAKUNA, WEEDLE, (H.GRASS, H.GRASS), 0, damage)


def clefable(key):
    return guarded(key, CLEFABLE, CLEFAIRY, (H.WATER, H.WATER), 1)


class SeparateDamagesTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 65, "0.356.0", "PC-MARKED-DEFENDER-DAMAGES-SEPARATE", (HR1,)
    DOC, SHEET, CARDS = "play-convention-tr65-v0.356", "play-stop-decision-sheet-v0.349.md", (ELECTABUZZ, KAKUNA, CLEFABLE)

    def stops(self):
        return [(name, build, UseAttack(0, 1), HR1) for name, build in (("pluspower", pluspower), ("defender", defender), ("kakuna", kakuna), ("clefable", clefable))]

    def bolt(self, build, *args):
        state = build(tr(65), *args)
        done = apply_command(state, UseAttack(0, 1))
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)
        return done, [e for e in done.log[len(state.log):]]

    def test_each_damage_is_modified(self):
        for build, amounts in ((pluspower, [20, 30]), (defender, [0, 0]), (clefable, [0, 0])):
            with self.subTest(build=build.__name__):
                done, log = self.bolt(build)
                self.assertEqual([e["amount"] for e in log if e["kind"] == "damage"], amounts)
                self.assertEqual(done.players[1].active.damage, sum(amounts))

    def test_reaction_works_for_each_damage(self):
        """コクーンの「どくをだす」は、ダメージごとにはたらく: 相手はどくになり、控えは 10 ダメージを 2 回受ける。"""
        done, log = self.bolt(kakuna)
        self.assertEqual([e["amount"] for e in log if e["kind"] == "damage" and "target" not in e][:2], [10, 20])
        self.assertIsNotNone(done.players[0].active.conditions.poison)
        self.assertEqual(done.players[0].bench[0].damage, 20)

    def test_knocked_out_by_the_first_damage(self):
        done, log = self.bolt(kakuna, 60)
        self.assertEqual([(e["player"]) for e in log if e["kind"] == "knock_out"], [1])

    def test_same_result_has_no_record(self):
        plain = lambda key: under(T91.board(T91.mon(ELECTABUZZ, (L, L)), opponent=T91.mon(H.CHANSEY, markers=[ROD])), key)
        for build in (plain, lambda key: pluspower(key, marked=False)):
            logs = [[dict(e) for e in apply_command(build(tr(n)), UseAttack(0, 1)).log] for n in (64, 65)]
            self.assertEqual(*logs)

    def game(self):
        """正式な対戦開始からの局: 3 番に「ひらいしん」、5 番にプラスパワーのついた「かみなりショック」。"""
        g = Game((deck({ELECTABUZZ: 4, L: 12, H.PLUSPOWER: 4}), deck({H.CHANSEY: 4})), ((ELECTABUZZ, L, L, H.PLUSPOWER), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR65@1")
        g.place(0, ELECTABUZZ).place(1, H.CHANSEY).start().attach(0, L).do(UseAttack(0, 0)).answer_all().end().attach(0, L).trainer(0, H.PLUSPOWER)
        return g.answer_all().do(UseAttack(0, 1))

    def test_log_audit_from_the_start(self):
        done = self.game().state
        self.assertEqual(([e["amount"] for e in done.log if e["kind"] == "damage"], len(records(done, self.CONV))), ([20, 30], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done, _ = self.bolt(pluspower)
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{ELECTABUZZ}#0")),
                              ("late", lambda log: log.insert(at(log) + 2, log.pop(at(log)))), ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))),
                              ("combined", lambda log: log[at(log) + 1].update(steps=(("1 基本となる計算", 30),)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
