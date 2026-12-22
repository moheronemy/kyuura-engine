"""v0.376（docs/play-convention-tr82-v0.376.md）: 「ゆびをふる」で、ベンチに空きがないときの「いっしょにあそぼ」を写すと、写せて、ワザは失敗する（HC9）プレイ用の続行規約
PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1（開発用の集合 CS-KYUURA-PLAY-TR82@1。v0.360 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K10 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr69_v0_360 as T69
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

HC9, W, CLEFAIRY, CLEFABLE = T69.HC9, H.WATER, T69.CLEFAIRY, T69.CLEFABLE
PICHU = "PF2-007"  # ピチュー（いっしょにあそぼ）


def board(key, bench=5, card=CLEFABLE):
    active = {"card": card, "energy": [W] * 3, **({"evolved_from": CLEFAIRY} if card == CLEFABLE else {})}
    return under(H.build_test_state([{"active": active, "bench": [H.RATTATA] * bench, "deck": [PICHU] + [W] * 9}, {"active": PICHU, "bench": [H.CHANSEY]}], turn_number=7), key)


def use(state):
    index = 0 if state.cards[state.players[0].active.card].card_id == CLEFABLE else 1
    return T69.finish(apply_command(state, UseAttack(0, index)))


class PlayTogetherTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 82, "0.376.0", "PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT", (HC9,), T69.CopiedReturnTest.CONV
    PATHS, DOC, SHEET = ("return_to_hand_without_card", "bench_full"), "play-convention-tr82-v0.376", "play-stop-decision-sheet-v0.370.md"
    CARDS = (CLEFAIRY, CLEFABLE, PICHU)

    def stops(self):
        return [("metronome", board, UseAttack(0, 0), HC9)]

    def test_the_attack_fails(self):
        state = board(tr(82))
        done = use(state)
        log = done.log[len(state.log):]
        self.assertEqual([e["kind"] for e in log if e["kind"] in ("copy_attack", "convention_applied", "attack_failed", "turn_end")],
                         ["copy_attack", "convention_applied", "attack_failed", "turn_end"])
        self.assertEqual((next(e["reason"] for e in log if e["kind"] == "attack_failed"), done.players[0].deck), ("bench_full", state.players[0].deck))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "source", "copied", "pokemon_id")], [0, f"{CLEFABLE}#0", f"{PICHU}#0", state.players[0].active.pokemon_id])
        self.audited(done)

    def test_other_boards_are_unchanged(self):
        """ベンチに空きがある・ほかの条件を書かないピッピなら、記録はなく、1 つ前の集合と同じログ。"""
        for options in ({"bench": 4}, {"card": CLEFAIRY}):
            with self.subTest(options=options):
                results = [use(board(tr(n), **options)) for n in (81, 82)]
                self.assertEqual(*[[dict(e) for e in done.log] for done in results])
                self.assertEqual(records(results[1], self.CONV), [])

    def test_the_earlier_path_is_the_same(self):
        logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T69.finish(apply_command(T69.board(tr(n)), UseAttack(0, 1))).log] for n in (81, 82)]
        self.assertEqual(*logs)
        self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_audit_detects_tampering(self):
        done = use(board(tr(82)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_copy", lambda log: log[at(log)].update(copied=f"{T69.ABRA}#0")),
                              ("other_reason", lambda log: log[at(log) + 1].update(reason="discard")), ("not_failed", lambda log: log.pop(at(log) + 1)),
                              ("not_copied", lambda log: log.pop(position(log, kind="copy_attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
