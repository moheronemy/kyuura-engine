"""v0.569（docs/play-convention-tr167-v0.569.md）: 失敗することがあるワザ「かまいたち」でも、クチバシティジムのコインを、ワザの説明のコインの前に投げる（VM1）プレイ用の続行規約
PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT@1（開発用の集合 CS-KYUURA-PLAY-TR167@1。v0.443 の規約と入れかえ）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from tests import test_play_convention_tr131_v0_443 as T131
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import s2a_problems

VM1, HD, TL, GYM, SPEAROW, PICHU = T131.VM1, T131.HD, T131.TL, T131.GYM, T131.SPEAROW, T131.PICHU
SLASH = UseAttack(0, 1, stadium_coin=True)  # かまいたち（40。「うら」なら失敗する）


def board(key, *sides, **options):
    return T131.board(key, *sides, active=SPEAROW, **options)


class FailingAttackTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 167, "0.569.0", "PC-VERMILION-GYM-COIN-BEFORE-ATTACK-TEXT", (VM1,), T131.GymCoinOrderTest.CONV
    PATHS, DOC, SHEET, CARDS = ("attack_text_failure",), "play-convention-tr167-v0.569", "play-stop-decision-sheet-v0.562.md", (GYM, SPEAROW)

    def stops(self):
        return [("plain", board, SLASH, VM1), ("confused", lambda key: board(key, confusion=True), SLASH, VM1), ("baby", lambda key: board(key, opponent=PICHU), SLASH, VM1)]

    def check(self, state, seen, own, opponent):
        done = apply_command(state, SLASH)
        self.assertEqual(T131.coins(done)[len(T131.coins(state)):], seen)
        self.assertEqual((done.players[0].active.damage, None if done.players[1].active is None else done.players[1].active.damage), (own, opponent))
        self.assertEqual([[r[k] for k in ("player", "source", "pokemon_id", "card")] for r in records(done, self.CONV)], [[0, f"{SPEAROW}#1", state.players[0].active.pokemon_id, state.stadium.card]])
        self.audited(done)

    def test_the_gym_coin_comes_first(self):
        for gym, text, own, opponent in ((HD, HD, 0, 50), (TL, HD, 10, 40), (HD, TL, 0, 0), (TL, TL, 0, 0)):
            with self.subTest(gym=gym, text=text):
                self.check(board(tr(167), gym, text), [("stadium", gym.value), ("attack", text.value)], own, opponent)

    def test_after_the_earlier_coins(self):
        for options, source, own in (({"confusion": True}, "confusion", 20), ({"smoke": True}, "attack_check", 10)):  # 「えんまく」で受けた 10 をふくむ
            with self.subTest(source=source):
                self.check(board(tr(167), TL, **options), [(source, "tails")], own, 0)
                base = 0 if source == "confusion" else 10
                self.check(board(tr(167), HD, TL, HD, **options), [(source, "heads"), ("stadium", "tails"), ("attack", "heads")], base + 10, 40 if source == "confusion" else None)  # HP 40 のタッツーは、きぜつする
                self.check(board(tr(167), HD, TL, TL, **options), [(source, "heads"), ("stadium", "tails"), ("attack", "tails")], base, 0)

    def test_without_the_gym_coin_it_is_the_same(self):
        self.assertEqual(*[[dict(e) for e in apply_command(board(tr(n), HD), UseAttack(0, 1)).log] for n in (166, 167)])

    def test_earlier_scenes_are_the_same(self):
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        for options in ({"confusion": True}, {"smoke": True}, {"opponent": PICHU}):
            done = [apply_command(T131.board(tr(n), HD, TL, TL, **options), T131.QUICK) for n in (166, 167)]
            self.assertEqual(name(done[0]), name(done[1]))
            self.assertEqual(len(records(done[1], self.CONV)), 1)
            self.audited(done[1])

    def test_audit_detects_tampering(self):
        at = lambda log: position(log, convention=self.CONV)
        gym = lambda log: position(log, kind="stadium_attack_coin")
        for sides in ((TL, HD), (TL, TL)):
            done = apply_command(board(tr(167), *sides), SLASH)
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("card", lambda log: log[at(log)].update(card=0)), ("dropped", lambda log: log.pop(at(log))),
                                  ("no_gym_coin", lambda log: log.pop(gym(log))), ("gym_last", lambda log: log.insert(gym(log) + 1, log.pop(gym(log))))):
                with self.subTest(sides=sides, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
