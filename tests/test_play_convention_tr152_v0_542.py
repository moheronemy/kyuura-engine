"""v0.542（docs/play-convention-tr152-v0.542.md）: きのみやくろこげマーカーがあるポケモンチェックでも、両方のプレイヤーのポケモンのきぜつを、1 と 2 をすべて終えてから同時に判定する
プレイ用の続行規約 PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL@1（開発用の集合 CS-KYUURA-PLAY-TR152@1。v0.351 の規約と入れかえ）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, Phase, PlayTrainer, ResolveDecision, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import MARKER_CHAR
from tests import helpers as H
from tests import test_play_convention_tr60_v0_351 as T60
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems
from tests.test_pokemon_check_double_knockout_v0_253 import DOUBLE_KO, answer

DARK, POISONED, BERRY, DK, HITMONCHAN = T60.DARK, T60.POISONED, T60.BERRY, T60.DK, T60.HITMONCHAN
MIRACLE, GOLD = "neo1-081", "neo1-079"  # きせきのみ・おうごんのみ
HD, TL = CoinSide.HEADS, CoinSide.TAILS
CHARRED = {"card": HITMONCHAN, "damage": 50, "markers": [MARKER_CHAR]}
holder = lambda berry: {"card": H.CHANSEY, "trainers": [(berry, None)]}


def board(key, sides=(), **extra):
    state = T60.board(key, **extra)
    return H.with_coin_results(state, *sides) if sides else state


class CheckDoubleKnockoutAfterAllTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 152, "0.542.0", "PC-CHECK-DOUBLE-KNOCKOUT-AFTER-ALL", (DOUBLE_KO,), "PC-CHECK-DOUBLE-KNOCKOUT-AT-END"
    PATHS, DOC, SHEET = ("darkness_and_poison", "berry_in_play", "char_damage"), "play-convention-tr152-v0.542", "play-stop-decision-sheet-v0.541.md"

    BOARDS = {"dark_and_berry": {"bench1": (holder(BERRY),)}, "dark_and_miracle_berry": {"bench0": (holder(MIRACLE),)}, "dark_and_gold_berry": {"two": DARK, "bench1": (holder(GOLD),)},
              "poison_and_berry": {"one": POISONED, "bench1": (holder(BERRY),)},
              "both_char": {"one": CHARRED, "two": CHARRED, "sides": (TL, TL)}, "char_and_poison": {"one": CHARRED, "sides": (TL,)},
              "char_dark_and_berry": {"one": CHARRED, "two": DARK, "bench0": (holder(BERRY),), "sides": (TL,)}}

    def stops(self):
        return []

    def end(self, state, mode=None):
        """番を終え、ポケモンチェックの問い（マーカーのコインの場の順番）には最初の答えを選ぶ。"""
        player = state.current_player
        state = apply_command(state, EndTurn(player)) if mode is None else H.apply_kernel(state, EndTurn(player), preflight=mode)
        while state.decision is not None and state.decision.kind == "reaction_order":
            state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
        return state

    def test_strict_and_previous_sets_still_halt(self):
        for name, extra in self.BOARDS.items():
            for key in (C.DEFAULT_SET, tr(151)):
                with self.subTest(name=name, key=key[0]):
                    done = self.end(board(key, **extra))
                    self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, DOUBLE_KO))
                    self.assertFalse([e for e in done.log if e["kind"].endswith("_damage") or e["kind"] in ("knock_out", "coin_flip")])

    def test_both_are_knocked_out_together(self):
        for name, extra in self.BOARDS.items():
            for current in (0, 1):
                with self.subTest(name=name, current=current):
                    state = board(tr(152), current=current, **extra)
                    results = [self.end(state, mode) for mode in PREFLIGHT_MODES]
                    self.assertEqual(len({repr(snap(s)) for s in results}), 1)
                    done = results[0]
                    log = done.log[len(state.log):]
                    kinds = [e["kind"] for e in log]
                    self.assertEqual({(e["player"], e["timing"]) for e in log if e["kind"] == "knock_out"}, {(0, "pokemon_check"), (1, "pokemon_check")})
                    damage = [i for i, k in enumerate(kinds) if k.endswith("_damage")]
                    self.assertLess(kinds.index("convention_applied"), min(damage))
                    self.assertLess(max(damage), kinds.index("knock_out"))
                    (record,) = records(done, self.CONV)
                    self.assertEqual(sorted(record["pokemon_ids"]), sorted(p.active.pokemon_id for p in state.players))
                    self.assertEqual((done.decision.kind, done.decision.player), ("prize_first", current))
                    self.audited(done)
                    for first in (0, 1):
                        after, answered = answer(done, first)
                        self.assertEqual((after.phase, [len(p.prizes) for p in after.players]), (Phase.MAIN, [5, 5]))
                        self.assertEqual([player for kind, player, _ in answered if kind == "promote_active"], [1 - current, current])  # 次の番のプレイヤーから
                        self.audited(after)

    def test_outcomes(self):
        for name, (extra, phase, winner) in {"opponent_cannot_field": ({"bench0": (holder(BERRY),), "bench1": ()}, Phase.GAME_OVER, 0),
                                             "last_prize": ({"bench1": (holder(BERRY),), "prizes": (1, 6)}, Phase.GAME_OVER, 0),
                                             "nobody_can_field": ({"one": CHARRED, "two": CHARRED, "bench0": (), "bench1": (), "sides": (TL, TL)}, Phase.SUDDEN_DEATH, None)}.items():
            with self.subTest(name=name):
                after, _ = answer(self.end(board(tr(152), **extra)), 0)
                self.assertEqual((after.phase, after.result.winner), (phase, winner))

    def test_coin_results(self):
        """両方にマーカー: 「うら」の方だけがきぜつする。前の集合では、コインの前に止まる。"""
        for sides, gone in (((TL, HD), {0}), ((HD, TL), {1}), ((HD, HD), set()), ((TL, TL), {0, 1})):
            with self.subTest(sides=sides):
                done = self.end(board(tr(152), sides, one=CHARRED, two=CHARRED))
                self.assertEqual({e["player"] for e in done.log if e["kind"] == "knock_out"}, gone)
                self.assertEqual(len(records(done, self.CONV)), int(len(gone) == 2))
                self.audited(done)

    def test_boundaries(self):
        """片方だけのきぜつ・きのみで残る場面・きのみもマーカーもない場面は、1 つ前の集合と同じログ（最後のものは、規約の名前だけが違う）。"""
        saved = {**DARK, "trainers": [(GOLD, None)]}
        for name, extra in {"one_side": {"two": {"card": HITMONCHAN}, "bench1": (holder(BERRY),)}, "dark_only": {}, "poison_only": {"one": POISONED}, "healed": {"one": saved}}.items():
            with self.subTest(name=name):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in self.end(board(tr(n), **extra)).log] for n in (151, 152)]
                self.assertEqual(*logs)

    def test_hosted_game(self):
        self.assertEqual(A.HostedGame(board(tr(152), **self.BOARDS["dark_and_berry"])).submit(EndTurn(0), submitter=0).outcome, D.ACCEPTED)

    def test_audit_detects_tampering(self):
        for name in ("dark_and_berry", "both_char"):
            done = self.end(board(tr(152), **self.BOARDS[name]))
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            changes = [("removed", lambda log: log.pop(at(log))), ("other_pokemon", lambda log: log[at(log)].update(pokemon_ids=(1,))), ("late", lambda log: log.append(log.pop(at(log)))),
                       ("one_side", lambda log: log.pop(position(log, kind="knock_out", player=1))), ("outside", lambda log: log.insert(0, dict(log[at(log)])))]
            for label, change in changes:
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))

    def test_audit_of_a_berry_that_changes_the_form(self):
        """v0.536 の監査の見落とし: きせきのみで「ねむり」が治ったメタモンは、相手の姿（HP 120）になり、HP が足りるようになる。変身のもとがいっしょにきぜつすると、もとの HP 50 にもどってきぜつする。"""
        ditto = {"card": H.DITTO, "damage": 40, "energy": [DK], "sleep": True, "trainers": [(MIRACLE, None)]}
        for other, gone in ({"card": H.CHANSEY}, []), ({"card": H.CHANSEY, "damage": 110, "poison": 10}, [0, 1]):
            with self.subTest(gone=gone):
                done = self.end(board(tr(152), one=ditto, two=other))
                self.assertEqual(sorted(e["player"] for e in done.log if e["kind"] == "knock_out"), gone)
                self.assertEqual(len([e for e in done.log if e.get("convention") == "PC-CHECK-BERRY-AFTER-REACHING-HP"]), 1)
                self.audited(done)

    def test_audit_from_the_start(self):
        """正式な対戦開始からの局: 番 3 に HP 40 のポニータ、番 4 に HP 30 のコラッタに悪エネルギーをつける。控えにきのみ。番 6 のポケモンチェックで、いっしょにきぜつする。"""
        g = Game((deck({H.PONYTA: 4, DK: 4, H.CHANSEY: 4, BERRY: 4}), deck({H.RATTATA: 4, DK: 4, H.CHANSEY: 4})), ((H.PONYTA, H.CHANSEY, DK, BERRY), (H.RATTATA, H.CHANSEY, DK)),
                 conventions="CS-KYUURA-PLAY-TR152@1")
        g.place(0, H.PONYTA, (H.CHANSEY,)).place(1, H.RATTATA, (H.CHANSEY,)).start().end(2)
        g.do(AttachEnergy(0, g.uid(0, DK), g.active(0).card)).do(PlayTrainer(0, g.uid(0, BERRY))).answer((g.state.players[0].bench[0].pokemon_id,))
        g.end().do(AttachEnergy(1, g.uid(1, DK), g.active(1).card)).end(3)
        done = g.answer_all().state
        self.assertEqual(([(e["turn"], e["player"]) for e in done.log if e["kind"] == "knock_out"], len(records(done, self.CONV))), ([(6, 1), (6, 0)], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))


if __name__ == "__main__":
    unittest.main()
