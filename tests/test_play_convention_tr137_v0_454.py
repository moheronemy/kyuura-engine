"""v0.454（docs/play-convention-tr137-v0.454.md）: 「ちょうのうりょく」で相手の「ちょうのうりょく」を選んだら、もう一度コインを 3 枚投げる（HC9）プレイ用の続行規約
PC-COPIED-ATTACK-REPEATS-COPYING@1（開発用の集合 CS-KYUURA-PLAY-TR137@1。v0.391 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest
from unittest import mock

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.resolution import PREFLIGHT_MODES, preflight
from tests import helpers as H
from tests import test_play_convention_tr69_v0_360 as T69
from tests import test_play_convention_tr91_v0_385 as T91
from tests import test_play_convention_tr95_v0_391 as T95
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC9, W, P, HD, TL = T69.HC9, H.WATER, H.PSYCHIC, H.CoinSide.HEADS, H.CoinSide.TAILS
PSYDUCK, DITTO, TOGEPI, KEY = "PMCG5-021", "PMCG3-042", "PR1-065", "PMCG5-021#0"
ALL, POWER = (HD, HD, HD), UseAttack(0, 0)
ENDS = {0: (TL, TL, TL), 1: (TL, HD, TL), 2: (HD, HD, TL)}  # 「おもて」の数 → 面


def board(key, *sides, attacker=PSYDUCK, defender=PSYDUCK):
    state = H.build_test_state([{"active": {"card": attacker, "energy": [P]}, "bench": [H.RATTATA], "deck": [W] * 6}, {"active": defender, "bench": [H.CHANSEY], "deck": [W] * 6}],
                               turn_number=7, current_player=0)
    return under(H.with_coin_results(state, *sides) if sides else state, key)


def finish(state):
    """写すワザの決定に、はじめの選べるもので答え続ける。"""
    while state.decision is not None:
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
    return state


class PsychicPowerRepeatTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 137, "0.454.0", "PC-COPIED-ATTACK-REPEATS-COPYING", (HC9,), T95.RequirementsTest.CONV
    PATHS = (*T95.RequirementsTest.PATHS, "same_copying_attack")
    DOC, SHEET, CARDS = "play-convention-tr137-v0.454", "play-stop-decision-sheet-v0.450.md", (PSYDUCK, DITTO, TOGEPI)

    def stops(self):
        return [("psyduck", lambda key: board(key, *ENDS[2]), POWER, HC9), ("ditto", lambda key: board(key, *ALL, *ENDS[1], attacker=DITTO), POWER, HC9)]

    def test_every_number_of_repeats(self):
        for attacker in (PSYDUCK, DITTO):
            for repeats in range(4):
                for heads, last in ENDS.items():
                    with self.subTest(attacker=attacker, repeats=repeats, heads=heads):
                        state = board(tr(137), *ALL * repeats, *last, attacker=attacker)
                        asked, done = 0, apply_command(state, POWER)
                        while done.decision is not None:
                            self.assertEqual((done.decision.player, len(done.decision.options), done.decision.context_value("unresolved_choices")), (0, 1, None))
                            self.audited(done)
                            done, asked = apply_command(done, ResolveDecision(0, done.decision.id, done.decision.options)), asked + 1
                        events = [dict(e) for e in done.log[len(state.log):]]
                        found = records(done, self.CONV)
                        self.assertEqual((asked, len(found), sum(e["kind"] == "coin_flip" for e in events)), (repeats, repeats, 3 * (repeats + 1)))
                        self.assertEqual(done.players[1].active.damage, 20 if heads == 2 else 0)
                        self.assertEqual(sum(e["kind"] == "draw" and e["player"] == 0 for e in events), int(heads == 1))
                        self.assertEqual({(r["player"], r["source"], r["copied"], r["pokemon_id"]) for r in found}, {(0, KEY, KEY, state.players[0].active.pokemon_id)} if repeats else set())
                        self.audited(done)

    def test_the_preflight_stops_repeating(self):
        """先読みで試す結果の数は小さい（くり返しを同じ場にもどったところで打ち切る）。どの先読みの方法でも、くり返しの途中でも同じ結果。"""
        tried, original = [], preflight.explore

        def counting(*args, **kwargs):
            found, count = original(*args, **kwargs)
            tried.append(count)
            return found, count

        with mock.patch.object(preflight, "explore", counting):
            H.apply_kernel(board(tr(137), *ENDS[0]), POWER, preflight="derived_full")
        self.assertTrue(tried and max(tried) <= 10, tried)
        results = set()
        for mode in PREFLIGHT_MODES:
            state = H.apply_kernel(board(tr(137), *ALL, *ALL, *ENDS[2]), POWER, preflight=mode)
            while state.decision is not None:
                state = H.apply_kernel(state, ResolveDecision(0, state.decision.id, state.decision.options), preflight=mode)
            results.add(repr(snap(state)))
        self.assertEqual(len(results), 1)

    def test_other_opponents_are_unchanged(self):
        for sides in (ENDS[0], ENDS[1], ENDS[2], ALL):
            logs = [[dict(e) for e in finish(apply_command(board(tr(n), *sides, defender=H.RATTATA), POWER)).log] for n in (136, 137)]
            self.assertEqual(*logs)
        self.assertIn("copy_attack", [e["kind"] for e in logs[1]])

    def test_metronomes_still_stop(self):
        """コイン 1 枚の「ゆびをふる」（トゲピー）どうしは、決めていない（選ぶと止まる）。"""
        index = next(i for i, a in enumerate(board(tr(137), defender=TOGEPI).definitions[TOGEPI].attacks) if a.name_ja == "ゆびをふる")
        state = under(H.build_test_state([{"active": {"card": TOGEPI, "energy": [W] * 3}, "bench": [H.RATTATA]}, {"active": TOGEPI, "bench": [H.CHANSEY]}], turn_number=7), tr(137))
        asked = apply_command(H.with_coin_results(state, HD), UseAttack(0, index))
        self.assertEqual(asked.decision.context_value("unresolved_choices"), (index,))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(asked, ResolveDecision(0, asked.decision.id, (index,)))
        self.assertEqual(caught.exception.code, HC9)

    def test_earlier_sites_are_the_same(self):
        for build, play in ((T95.board, T95.use),):
            for energy in ((T95.R, T95.W, T95.L),):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in play(build(tr(n), energy)).log] for n in (136, 137)]
                self.assertEqual(*logs)

    def game(self, *sides):
        """正式な対戦開始からの局: カスミのコダックどうし。"""
        g = Game((deck({PSYDUCK: 4, P: 20}), deck({PSYDUCK: 4})), ((PSYDUCK, P), (PSYDUCK,)), conventions="CS-KYUURA-PLAY-TR137@1")
        g.place(0, PSYDUCK).place(1, PSYDUCK).start().attach(0, P)
        g.state = H.with_coin_results(g.state, *sides)
        return g.do(POWER).answer_all().end().state

    def test_log_audit_from_the_start(self):
        for repeats in (0, 1, 2):
            for last in ENDS.values():
                done = self.game(*ALL * repeats, *last)
                self.assertEqual(len(records(done, self.CONV)), repeats)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = finish(apply_command(board(tr(137), *ALL, *ENDS[2]), POWER))
        self.assertEqual(s2a_problems(done), [])
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        first = lambda log: next(i for i, e in enumerate(log) if e["kind"] == "coin_flip")
        for label, change in (("player", edit(player=1)), ("copied", edit(copied="PMCG1-060#0")), ("pokemon", edit(pokemon_id=99)), ("no_copy", lambda log: log.pop(position(log, kind="copy_attack"))),
                              ("tails_before", lambda log: log[first(log)].update(result="tails")), ("one_coin_less", lambda log: log.pop(position(log, kind="coin_flip")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
