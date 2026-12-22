"""v0.351（docs/play-convention-tr60-v0.351.md）: ポケモンチェックの悪エネルギーの効果と「どく」で、両方のプレイヤーのポケモンがきぜつするとき、「どく」まで終えてから同時のきぜつとして判定する
プレイ用の続行規約 PC-CHECK-DOUBLE-KNOCKOUT-AT-END@1（開発用の集合 CS-KYUURA-PLAY-TR60@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import s2a_problems
from tests.test_darkness_metal_energy_v0_78 import DK, HITMONCHAN
from tests.test_marker_check_field_reset_v0_91 import BERRY
from tests.test_pokemon_check_double_knockout_v0_253 import DOUBLE_KO, answer

DARK = {"card": HITMONCHAN, "energy": [DK], "damage": 60}  # エビワラー（HP70）と悪エネルギー: ポケモンチェックで 10 ダメージ
POISONED = {"card": HITMONCHAN, "damage": 60, "poison": 10}


def board(key, one=DARK, two=POISONED, *, bench0=(H.RATTATA,), bench1=(H.RATTATA,), prizes=(6, 6), current=0):
    sides = [{"active": dict(one), "bench": list(bench0), "prizes": prizes[0]}, {"active": dict(two), "bench": list(bench1), "prizes": prizes[1]}]
    return under(H.build_test_state(sides, current_player=current, turn_number=3 + current), key)


class CheckDoubleKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 60, "0.351.0", "PC-CHECK-DOUBLE-KNOCKOUT-AT-END", (DOUBLE_KO,)
    PATHS, DOC, SHEET = ("darkness_and_poison",), "play-convention-tr60-v0.351", "play-stop-decision-sheet-v0.349.md"

    BOARDS = {"dark_and_poison": {}, "poison_and_dark": {"one": POISONED, "two": DARK}, "both_dark": {"two": DARK},
              "both_on_one_side": {"one": {**DARK, "damage": 50, "poison": 10}}, "benched": {"one": {"card": HITMONCHAN}, "bench0": ({**DARK, "card": HITMONCHAN}, H.RATTATA)}}

    def stops(self):
        return []

    def test_strict_and_previous_sets_still_halt(self):
        """既定の集合と 1 つ前の集合では、今までどおり、ダメージの前に対戦を止める。"""
        for name, extra in self.BOARDS.items():
            for key in (C.DEFAULT_SET, tr(59)):
                with self.subTest(name=name, key=key[0]):
                    state = board(key, **extra)
                    done = apply_command(state, EndTurn(0))
                    self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, DOUBLE_KO))
                    self.assertFalse([e for e in done.log if e["kind"] in ("darkness_energy_damage", "poison_damage", "knock_out")])

    def test_both_are_knocked_out_together(self):
        for name, extra in self.BOARDS.items():
            for current in (0, 1):
                if current and name == "benched":
                    continue
                with self.subTest(name=name, current=current):
                    state = board(tr(60), current=current, **extra)
                    results = [H.apply_kernel(state, EndTurn(current), preflight=mode) for mode in PREFLIGHT_MODES]
                    self.assertEqual(len({repr(snap(s)) for s in results}), 1)
                    done = results[0]
                    log = done.log[len(state.log):]
                    kinds = [e["kind"] for e in log]
                    self.assertEqual(kinds[kinds.index("pokemon_check") + 1], "convention_applied" if name != "both_on_one_side" else kinds[kinds.index("pokemon_check") + 1])
                    self.assertEqual({(e["player"], e["timing"]) for e in log if e["kind"] == "knock_out"}, {(0, "pokemon_check"), (1, "pokemon_check")})
                    self.assertLess(max(i for i, k in enumerate(kinds) if k.endswith("_damage")), kinds.index("knock_out"))
                    (record,) = records(done, self.CONV)
                    self.assertEqual(len(record["pokemon_ids"]), 2)
                    self.assertEqual((done.decision.kind, done.decision.player), ("prize_first", current))  # 先に取るプレイヤーは、番を終えたプレイヤーが選ぶ
                    self.audited(done)
                    for first in (0, 1):
                        after, answered = answer(done, first)
                        self.assertEqual(after.phase, Phase.MAIN)
                        promoted = [player for kind, player, _ in answered if kind == "promote_active"]
                        self.assertEqual(promoted, [1] if name == "benched" else [1 - current, current])  # 次の番のプレイヤーから
                        self.audited(after)

    def test_outcomes(self):
        """勝ち負けは今までの同時のきぜつの判定。"""
        cases = {"opponent_cannot_field": ({"bench1": ()}, 0), "last_prize": ({"prizes": (1, 6)}, 0), "nobody_can_field": ({"bench0": (), "bench1": ()}, None)}
        for name, (extra, winner) in cases.items():
            with self.subTest(name=name):
                after, _ = answer(apply_command(board(tr(60), **extra), EndTurn(0)), 0)
                if winner is None:
                    self.assertEqual((after.phase, after.result.winner), (Phase.SUDDEN_DEATH, None))
                else:
                    self.assertEqual((after.phase, after.result.winner), (Phase.GAME_OVER, winner))

    def test_boundaries(self):
        """片方だけのきぜつ・「どく」だけの両方のきぜつは、1 つ前の集合と同じログ（記録なし）。きのみのある場は止まるまま。"""
        for name, extra in {"one_side": {"two": {"card": HITMONCHAN}}, "poison_only": {"one": POISONED}}.items():
            with self.subTest(name=name):
                logs = [[dict(e) for e in apply_command(board(tr(n), **extra), EndTurn(0)).log] for n in (59, 60)]
                self.assertEqual(*logs)
        berry = {"card": H.CHANSEY, "trainers": [(BERRY, None)]}
        done = apply_command(board(tr(60), bench1=(berry,)), EndTurn(0))
        self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, DOUBLE_KO))
        self.assertEqual(records(done, self.CONV), [])

    def test_hosted_game(self):
        outcome = A.HostedGame(board(tr(60))).submit(EndTurn(0), submitter=0)
        self.assertEqual(outcome.outcome, D.ACCEPTED)

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(60)), EndTurn(0))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("removed", lambda log: log.pop(at(log))), ("other_pokemon", lambda log: log[at(log)].update(pokemon_ids=(1,))),
                              ("late", lambda log: log.append(log.pop(at(log)))), ("one_side", lambda log: log.pop(position(log, kind="knock_out", player=1))),
                              ("outside", lambda log: log.insert(0, dict(log[at(log)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
