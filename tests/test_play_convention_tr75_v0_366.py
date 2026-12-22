"""v0.366（docs/play-convention-tr75-v0.366.md）: ［おとしあな］のダメージは入れ替えのあとにベンチで受けるので、控えのタケシのサイドンの［ベンチガード］を使える（SH1）プレイ用の続行規約
PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH@1（開発用の集合 CS-KYUURA-PLAY-TR75@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J16 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, ResolveDecision, Retreat, UnsupportedError, apply_command
from kyuura_engine.decisions import BENCH_GUARD
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

SH1, HEADS, TAILS = "UNRESOLVED_SINKHOLE_TIMING", "heads", "tails"
LOWER = {"evolved_from": H.BROCKS_RHYHORN, "played_turn": 1, "evolved_turn": 3}
RHYDON = {"card": H.BROCKS_RHYDON, **LOWER}


def board(key, bench=(RHYDON,), traps=1, sides=(TAILS,), active=None, **options):
    """プレイヤー 0 のコラッタが、ラッキーと入れ替わってにげられる番。控えにタケシのサイドン、相手の場にわるいダグトリオ。"""
    trap = {"card": H.DARK_DUGTRIO, "evolved_from": H.ROCKET_DIGLETT, "played_turn": 2, "evolved_turn": 4}
    from kyuura_engine.coins import CoinSide

    state = under(H.build_test_state([{"active": active or H.RATTATA, "bench": [H.CHANSEY, *bench]}, {"active": trap, "bench": [trap] * (traps - 1) + [H.CHANSEY]}], turn_number=5, **options), key)
    return H.with_coin_results(state, *(CoinSide(side) for side in sides))


def flee(state):
    return Retreat(0, (), state.players[0].bench[0].card)


def pick(state, *pids):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, tuple(pids)))


def damages(state):
    return {p.pokemon_id: p.damage for p in state.players[0].in_play()}


class SinkholeBenchGuardTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 75, "0.366.0", "PC-SINKHOLE-BENCH-GUARD-AFTER-SWITCH", (SH1,)
    PATHS, DOC, SHEET, CARDS = ("bench_guard_after_switch",), "play-convention-tr75-v0.366", "play-stop-decision-sheet-v0.349.md", (H.DARK_DUGTRIO, H.BROCKS_RHYDON)

    def stops(self):
        return [("guard", board, flee(board(tr(75))), SH1)]

    def asked(self, **options):
        state = board(tr(75), **options)
        done = apply_command(state, flee(state))
        self.assertEqual((done.decision.kind, done.decision.player, done.decision.min_choices), (BENCH_GUARD, 0, 0))
        return state, done, state.players[0].active.pokemon_id

    def test_using_and_not_using(self):
        state, done, pid = self.asked()
        (rhydon,) = done.decision.options
        self.assertEqual(done.decision.max_choices, 1)
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["pokemon_id"], tuple(record["pokemon_ids"])), (0, pid, (rhydon,)))
        self.audited(done)
        for choice, expected in (((), (20, 0)), ((rhydon,), (10, 10))):
            with self.subTest(choice=choice):
                after = pick(done, *choice)
                self.assertEqual((damages(after)[pid], damages(after)[rhydon]), expected)
                self.assertEqual((after.phase, after.current_player), (Phase.MAIN, 0))
                self.audited(after)

    def test_heads_asks_nothing(self):
        state = board(tr(75), sides=(HEADS,))
        done = apply_command(state, flee(state))
        self.assertIsNone(done.decision)
        self.assertEqual((records(done, self.CONV), set(damages(done).values())), ([], {0}))
        self.audited(done)

    def test_two_rhydon_take_all_of_it(self):
        _, done, pid = self.asked(bench=(RHYDON, RHYDON))
        self.assertEqual((len(done.decision.options), done.decision.max_choices), (2, 2))
        after = pick(done, *done.decision.options)
        self.assertEqual(sorted(damages(after).values()), [0, 0, 10, 10])
        self.assertEqual(damages(after)[pid], 0)
        self.audited(after)

    def test_two_traps_ask_each_time(self):
        _, done, pid = self.asked(traps=2, sides=(TAILS, TAILS))
        (rhydon,) = done.decision.options
        second = pick(done, rhydon)
        self.assertEqual(second.decision.kind, BENCH_GUARD)
        after = pick(second, rhydon)
        self.assertEqual((damages(after)[pid], damages(after)[rhydon], len(records(after, self.CONV))), (20, 20, 2))
        self.audited(second)
        self.audited(after)

    def test_rhydon_can_be_knocked_out(self):
        """かわりに受けて残りHPがなくなったサイドンは、「にげる」の処理のあとにきぜつする。すでに残りHPのないサイドンの力を、2 つめのダメージに使う答えは止める（KD1）。"""
        _, done, _ = self.asked(bench=({**RHYDON, "damage": 70},))
        after = pick(done, *done.decision.options)
        self.assertIn("knock_out", [e["kind"] for e in after.log[len(done.log):]])
        self.audited(after)
        _, done, _ = self.asked(bench=({**RHYDON, "damage": 70},), traps=2, sides=(TAILS, TAILS))
        second = pick(done, *done.decision.options)
        with self.assertRaises(UnsupportedError) as caught:
            pick(second, *second.decision.options)
        self.assertEqual(caught.exception.code, "UNRESOLVED_REACTION_BY_KNOCKED_OUT_POKEMON")
        declined = pick(second)
        self.assertIn("knock_out", [e["kind"] for e in declined.log[len(second.log):]])
        self.audited(second)
        self.audited(declined)

    def test_retreated_pokemon_can_be_knocked_out_or_saved(self):
        """残りHP 20 のコラッタは、使わなければきぜつし、使えば残る。"""
        _, done, pid = self.asked(active={"card": H.RATTATA, "damage": 10})
        self.assertNotIn(pid, damages(pick(done)))
        saved = pick(done, *done.decision.options)
        self.assertEqual(damages(saved)[pid], 20)
        self.audited(saved)

    def test_without_a_usable_power_is_the_same_as_before(self):
        """控えにサイドンがいない・サイドンが新しい対戦ポケモンになるときは、1 つ前の集合と同じログ。"""
        for bench, to in (((), 0), ((RHYDON,), 1)):
            logs = []
            for n in (74, 75):
                state = board(tr(n), bench=bench)
                logs.append([dict(e) for e in apply_command(state, Retreat(0, (), state.players[0].bench[to].card)).log])
            self.assertEqual(*logs)

    def test_confused_pokemon_still_stops(self):
        state = board(tr(75), active={"card": H.RATTATA, "confusion": True})
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, flee(state))
        self.assertEqual(caught.exception.code, SH1)

    def test_audit_detects_tampering(self):
        _, done, pid = self.asked()
        after = pick(done, *done.decision.options)
        self.assertEqual(s2a_problems(after), [])
        at = lambda log: log[position(log, convention=self.CONV)]
        for label, change in (("other_player", lambda log: at(log).update(player=1)), ("other_pokemon", lambda log: at(log).update(pokemon_id=99)), ("no_holder", lambda log: at(log).update(pokemon_ids=(98,))),
                              ("heads", lambda log: log[position(log, kind="sinkhole_check")].update(result="heads")), ("no_record", lambda log: log.pop(position(log, convention=self.CONV)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(after, change)))


if __name__ == "__main__":
    unittest.main()
