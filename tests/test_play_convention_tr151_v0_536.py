"""v0.536（docs/play-convention-tr151-v0.536.md）: ポケモンチェックの 1 の途中で HP に届いたポケモンを、「どく」まで終えてから 1 回だけ判定するプレイ用の続行規約 PC-CHECK-BERRY-AFTER-REACHING-HP@1
（開発用の集合 CS-KYUURA-PLAY-TR151@1）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.536.md の AC1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, Phase, PlayTrainer, ResolveDecision, UnsupportedError, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import MARKER_CHAR
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems
from tests.test_pokemon_check_order_v0_535 import BERRY, BY1, DAMAGE, DK, GOLD, TOOL, board, holder

PONYTA = {"card": H.PONYTA, "tool": GOLD}


def answer(state, *choices, mode="derived"):
    return H.apply_kernel(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)), preflight=mode)


class BerryAfterReachingHpTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 151, "0.536.0", "PC-CHECK-BERRY-AFTER-REACHING-HP", (BY1,)
    DOC, SHEET = "play-convention-tr151-v0.536", "play-stop-decision-sheet-v0.536.md"

    def stops(self):
        build = lambda key: apply_command(board(holder(30, **PONYTA), key=key), EndTurn(0))
        return [("damage_first", build, ResolveDecision(0, build(tr(151)).decision.id, (DAMAGE,)), BY1)]

    def test_strict_and_previous_sets_refuse_the_answer(self):
        for key in (C.DEFAULT_SET, tr(150)):
            for spec in (holder(30, **PONYTA), holder(110), holder(30, card=H.PONYTA, poison=10)):
                mid = apply_command(board(spec, key=key), EndTurn(0))
                self.assertEqual((mid.decision.kind, mid.decision.context_value("unresolved_choices")), ("reaction_order", (DAMAGE,)))
                for mode in PREFLIGHT_MODES:
                    with self.subTest(key=key[0], mode=mode), self.assertRaises(UnsupportedError) as caught:
                        answer(mid, DAMAGE, mode=mode)
                    self.assertEqual(caught.exception.code, BY1)

    def test_order_decides_whether_it_stays(self):
        for theirs in (False, True):
            spec = holder(30, **PONYTA)
            mid = apply_command(board(theirs=spec, key=tr(151)) if theirs else board(spec, key=tr(151)), EndTurn(0))
            self.assertEqual((mid.decision.player, mid.decision.context_value("unresolved_choices")), (0, None))
            results = [answer(mid, DAMAGE, mode=mode) for mode in PREFLIGHT_MODES]
            self.assertEqual(len({repr(snap(s)) for s in results}), 1)
            done = results[0]
            target = done.players[int(theirs)].active
            self.assertEqual((done.phase, done.current_player, target.damage, target.trainers), (Phase.MAIN, 1, 0, []))
            (record,) = records(done, self.CONV)
            self.assertEqual(record["pokemon_ids"], (target.pokemon_id,))
            kinds = [e["kind"] for e in done.log]
            self.assertEqual([k for k in kinds if k in ("convention_applied", "darkness_energy_damage", "tool_heal", "knock_out")], ["convention_applied", "darkness_energy_damage", "tool_heal"])
            self.audited(done)
            lost = answer(mid, TOOL)
            self.assertEqual(([e["kind"] for e in lost.log if e["kind"] in ("tool_heal", "knock_out")], records(lost, self.CONV)), (["knock_out"], []))
            self.audited(lost)

    def test_not_asked_when_only_the_way_differs(self):
        """途中で HP に届くかだけが違い、最後の結果が同じなら、順番を聞かずに規約の記録を書く。"""
        for name, spec, damage in (("dark", holder(110), 100), ("poison", holder(30, card=H.PONYTA, poison=10), 30)):
            with self.subTest(name=name):
                done = apply_command(board(spec, key=tr(151)), EndTurn(0))
                self.assertEqual((done.phase, done.players[0].active.damage, len(records(done, self.CONV))), (Phase.MAIN, damage, 1))
                self.audited(done)

    def test_char_marker(self):
        state = board(holder(100, energy=(), markers=[MARKER_CHAR]), key=tr(151))
        for side, damage, count in ((CoinSide.HEADS, 80, 0), (CoinSide.TAILS, 100, 1)):
            done = apply_command(H.with_coin_results(state, side), EndTurn(0))
            self.assertEqual((done.phase, done.players[0].active.damage, len(records(done, self.CONV))), (Phase.MAIN, damage, count))
            self.audited(done)

    def test_same_log_when_hp_is_not_reached(self):
        for spec in (holder(10), holder(30), holder(0)):
            logs = []
            for number in (150, 151):
                state = apply_command(board(spec, key=tr(number)), EndTurn(0))
                logs.append([repr(e) for e in (answer(state, DAMAGE) if state.decision else state).log])
            self.assertEqual(*logs)

    def game(self):
        """正式な対戦開始からの局: HP 40 のポニータに悪エネルギーとおうごんのみをつけ、30 までたまったあとのポケモンチェックで、ダメージを先にする。"""
        g = Game((deck({H.PONYTA: 4, DK: 4, GOLD: 4}), deck({H.CHANSEY: 4})), ((H.PONYTA, DK, GOLD), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR151@1")
        g.place(0, H.PONYTA).place(1, H.CHANSEY).start().end(2)
        g.do(AttachEnergy(0, g.uid(0, DK), g.state.players[0].active.card)).do(PlayTrainer(0, g.uid(0, GOLD)))
        g.answer(g.state.decision.options).end(4)
        self.assertEqual((g.state.players[0].active.damage, g.state.decision.kind), (30, "reaction_order"))
        return g.answer((DAMAGE,)).state

    def test_audit_from_the_start(self):
        done = self.game()
        self.assertEqual((done.players[0].active.damage, len(records(done, self.CONV))), (0, 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, kind="convention_applied")
        for label, change in (("other", lambda log: log[at(log)].update(pokemon_ids=(99,))), ("none", lambda log: log[at(log)].update(pokemon_ids=())),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))), ("late", lambda log: log.insert(at(log) + 1, log.pop(at(log))))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
