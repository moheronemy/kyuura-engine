"""v0.544（docs/play-convention-tr154-v0.544.md）: ポケモンチェックで「ねむり・マヒ」から回復して姿が変わり、HP がのっているダメージ以下になったメタモンを、すぐあとに「きぜつ」させる
プレイ用の続行規約 PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED@1（開発用の集合 CS-KYUURA-PLAY-TR154@1。v0.543 の規約と入れかえ）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, ResolveDecision, UseAttack, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr153_v0_543 as T153
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TK1, DITTO, SUPER, PATH = T153.TK1, T153.DITTO, T153.SUPER, "recovered"
T61, T136, knocked, finish, SIDE = T153.T61, T153.T136, T153.knocked, T153.finish, T153.SIDE
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
SLEEP, PARALYSIS = {"sleep": True}, {"paralysis": 6}
SWINUB = "neo1-027"


def board(key, condition=SLEEP, *, side=HD, damage=40, current=0, owner=0, bench=(H.CHANSEY,), prizes=3):
    """「ねむり」か「マヒ」のメタモン（プレイヤー ``owner``）の前に HP 40 のポニータ。``current`` が番を終える。"""
    ditto = {**SIDE, "active": {"card": DITTO, "damage": damage, **condition}, "bench": list(bench)}
    other = {**SIDE, "active": H.PONYTA, "bench": [H.CHANSEY], "prizes": prizes}
    sides = [ditto, other] if owner == 0 else [other, ditto]
    return under(H.with_coin_results(H.build_test_state(sides, turn_number=7 + current, current_player=current), side), key)


class RecoveredKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 154, "0.544.0", "PC-TRANSFORM-CHANGE-KNOCKOUT-RECOVERED", (TK1,), T153.FacingPromotedKnockoutTest.CONV
    PATHS = (*T153.FacingPromotedKnockoutTest.PATHS, PATH)
    DOC, SHEET, CARDS = "play-convention-tr154-v0.544", "play-stop-decision-sheet-v0.541.md", (DITTO, SUPER)

    def stops(self):
        return []

    def test_strict_and_previous_sets_still_halt(self):
        for key in (C.DEFAULT_SET, tr(153)):
            for condition, side in ((SLEEP, HD), (SLEEP, TL), (PARALYSIS, HD)):
                with self.subTest(key=key[0], condition=condition, side=side.value):
                    done = apply_command(board(key, condition, side=side), EndTurn(0))
                    self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, TK1))
                    self.assertNotIn("coin_flip", [e["kind"] for e in done.log])

    def test_knocked_out_after_recovering(self):
        for condition in (SLEEP, PARALYSIS):
            for owner, current in ((0, 0), (1, 1), (0, 1), (1, 0)):
                if condition is PARALYSIS and owner != current:
                    continue  # マヒが回復するのは、持ち主の番のあと
                with self.subTest(condition=condition, owner=owner, current=current):
                    state = board(tr(154), {"paralysis": 6 + current} if condition is PARALYSIS else condition, owner=owner, current=current)
                    results = [H.apply_kernel(state, EndTurn(current), preflight=mode) for mode in PREFLIGHT_MODES]
                    self.assertEqual(len({repr(snap(s)) for s in results}), 1)
                    done = results[0]
                    self.assertEqual(knocked(done), [(owner, DITTO, "transform", False)])
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["target_owner"], record["element"]), (current, owner, PATH))
                    self.assertEqual((done.decision.kind, done.decision.player, done.turn_number), ("take_prize", 1 - owner, 7 + current))
                    self.audited(done)
                    mid = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, done.decision.options[:1]))
                    self.assertEqual((mid.decision.kind, mid.decision.player), ("promote_active", owner))
                    self.audited(mid)
                    after = finish(mid)
                    self.assertEqual((after.phase, after.current_player, after.turn_number, len(after.players[1 - owner].prizes)), (Phase.MAIN, 1 - current, 8 + current, 2))
                    kinds = [e["kind"] for e in after.log]
                    self.assertEqual((kinds.count("pokemon_check"), kinds.count("sleep_check"), kinds[-2:]), (1, int(condition is SLEEP), ["turn_start", "draw"]))
                    self.audited(after)

    def test_tails_and_enough_hp(self):
        tails = apply_command(board(tr(154), side=TL), EndTurn(0))
        self.assertEqual((tails.phase, knocked(tails), records(tails, self.CONV), tails.players[0].active.conditions.asleep), (Phase.MAIN, [], [], True))
        self.audited(tails)
        for condition in (SLEEP, PARALYSIS):
            self.assertEqual(*[[dict(e) for e in apply_command(board(tr(n), condition, damage=30), EndTurn(0)).log] for n in (153, 154)])

    def test_wins(self):
        for extra in ({"bench": ()}, {"prizes": 1}):
            with self.subTest(extra=extra):
                won = finish(apply_command(board(tr(154), **extra), EndTurn(0)))
                self.assertEqual((won.phase, won.result.winner), (Phase.GAME_OVER, 1))
                self.audited(won)

    def test_next_pokemon_can_also_be_a_transformed_one(self):
        """かわりに出したメタモン（40 ダメージ）も、出したとたんにきぜつする（経路 promoted）。そのあと、次の番が 1 回だけ始まる。"""
        state = board(tr(154), bench=({"card": DITTO, "damage": 40}, H.CHANSEY))
        after = finish(apply_command(state, EndTurn(0)))
        self.assertEqual(([k[2] for k in knocked(after)], [r["element"] for r in records(after, self.CONV)]), (["transform"] * 2, [PATH, "promoted"]))
        self.assertEqual((after.phase, after.turn_number, [e["kind"] for e in after.log].count("turn_start")), (Phase.MAIN, 8, 1))
        self.audited(after)

    def test_audit_with_a_leave_locked_pokemon(self):
        """ねむっていて「バトル場をはなれられない」メタモンが、目をさましてきぜつする（全カードの調べの盤面 3146654 と同じ形）。"""
        done = T153.locked(tr(154), SLEEP)
        self.assertEqual([(e["convention"], e.get("element")) for e in done.log if e["kind"] == "convention_applied"], [(self.CONV, PATH), ("PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT", None)])
        self.assertEqual(knocked(done)[-1], (0, DITTO, "transform", False))
        self.audited(done)

    def test_earlier_paths_are_the_same(self):
        for build, command in ((T153.waiting, T153.pick), (T61.check_board, lambda s: EndTurn(0)), (T61.T46.source_board, lambda s: UseAttack(0, 0)), (T136.T101.own_board, T136.T101.retreat)):
            states = [build(tr(n)) for n in (153, 154)]
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(s, command(s)).log] for s in states]
            self.assertEqual(*logs)

    def test_hosted_game(self):
        self.assertEqual(A.HostedGame(board(tr(154))).submit(EndTurn(0), submitter=0).outcome, D.ACCEPTED)

    def test_audit_from_the_start_and_tampering(self):
        """正式な対戦開始からの局: ウリムー（HP 40）の「こなゆき」（10 ダメージと「ねむり」）を 4 回受けるあいだ、コインはずっと「うら」。ダメージ 40 で目をさまし、ウリムーの姿になってきぜつする。"""
        g = Game((deck({DITTO: 4, H.CHANSEY: 4}), deck({SWINUB: 4, H.CHANSEY: 4, H.WATER: 20})), ((DITTO, H.CHANSEY), (SWINUB, H.WATER)), conventions="CS-KYUURA-PLAY-TR154@1")
        g.place(0, DITTO, (H.CHANSEY,)).place(1, SWINUB).start().end().attach(1, H.WATER)
        for turn in range(2, 9):
            g.state = H.with_coin_results(g.state, HD if turn == 8 else TL)
            if turn % 2:
                g.end()
            else:
                g.do(UseAttack(1, 0))
        done = g.answer_all().state
        self.assertEqual((knocked(done), len(records(done, self.CONV)), done.turn_number), ([(0, DITTO, "transform", False)], 1, 9))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("dropped", lambda log: log.pop(at(log))), ("owner", lambda log: log[at(log)].update(target_owner=1)), ("player", lambda log: log[at(log)].update(player=0)),
                              ("element", lambda log: log[at(log)].update(element="promoted")), ("timing", lambda log: log[at(log) + 1].pop("timing")),
                              ("not_recovered", lambda log: log.pop(position(log, kind="special_conditions_removed")))):
            with self.subTest(label=label):
                self.assertEqual(s2a_problems(done), [])
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
