"""v0.453（docs/play-convention-tr136-v0.453.md）: ワザで HP がのっているダメージ以下になった変身のポケモンは、ワザの終わりにもとの姿にもどっても、もどる前の姿の HP で「きぜつ」させる（TK1）
プレイ用の続行規約 PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END@1（開発用の集合 CS-KYUURA-PLAY-TR136@1。v0.402 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_play_convention_tr61_v0_352 as T61
from tests import test_play_convention_tr101_v0_402 as T101
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TK1, DITTO, SUPER, HD, TL, W = T61.TK1, T61.DITTO, T61.SUPER, H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER
STARYU, BAND, PATH = "PR1-031", "neo1-088", "attack_end_knocked_out"
GASTLY, TOGEPI, P = "GD6-005", "PRN-033", "PMCG1-101"
knocked, finish, BOOMERANG = T61.knocked, T61.finish, UseAttack(0, 0)


def board(key, *sides, damage=20, tool=None, bench=(H.CHANSEY,)):
    """プレイヤー 0 のカスミのヒトデマンの前に、その姿（HP 40）のメタモン（ダメージ ``damage``）。コインの既定は「おもて」。"""
    target = {"card": DITTO, "damage": damage, **({"trainers": [(tool, None)]} if tool else {})}
    state = H.build_test_state([{"active": {"card": STARYU, "energy": [W]}, "bench": [H.RATTATA]}, {"active": target, "bench": list(bench)}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD,))), key)


def super_board(key):
    """［すごいへんしん］でナツメのゴースの姿（HP 30。もとの姿は HP 40）になったメタモンに、「ぱっときえる」（30 ダメージ。使い手は手札にもどる）を使う番。"""
    state = under(H.build_test_state([{"active": {"card": GASTLY, "energy": [P, P]}, "bench": [H.CHANSEY]}, {"active": {"card": SUPER, "energy": [W]}, "bench": [H.CHANSEY]}],
                                     turn_number=6, current_player=1), key)
    state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(1, state.players[1].active.pokemon_id, 0))
    return apply_command(apply_command(state, ResolveDecision(1, state.decision.id, (state.players[0].active.pokemon_id,))), EndTurn(1))


def switch_board(key):
    """トゲピーの姿（HP 40）でダメージ 30 のメタモンに、10 ダメージを与えて自分を控えと入れ替えるワザ。入れ替えると、メタモンはラッキーの姿になる。"""
    return under(H.build_test_state([{"active": {"card": TOGEPI, "energy": [W]}, "bench": [H.CHANSEY]}, {"active": {"card": DITTO, "damage": 30}, "bench": [H.RATTATA]}], turn_number=7), key)


class AttackEndKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 136, "0.453.0", "PC-TRANSFORM-CHANGE-KNOCKOUT-ATTACK-END", (TK1,), T101.RetreatRevertKnockoutTest.CONV
    PATHS = (*T101.RetreatRevertKnockoutTest.PATHS, PATH)
    DOC, SHEET, CARDS = "play-convention-tr136-v0.453", "play-stop-decision-sheet-v0.450.md", (DITTO, SUPER, STARYU)

    def stops(self):
        return [("switch", switch_board, BOOMERANG, TK1)]

    def test_returning_attackers_stop_in_the_previous_set(self):
        """使い手が手札にもどる 2 つの場面: 1 つ前の集合では TK1 で止まる。既定の集合では、先に別の問い（HP 以上の相手がいるときに場をはなれる処理）で止まる。"""
        for build, command in ((board, BOOMERANG), (super_board, UseAttack(0, 1))):
            for key, code in ((tr(135), TK1), (C.DEFAULT_SET, "UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT")):
                for mode in PREFLIGHT_MODES:
                    with self.subTest(command=command, key=key[0], mode=mode):
                        state = build(key)
                        before = snap(state)
                        with self.assertRaises(UnsupportedError) as caught:
                            H.apply_kernel(state, command, preflight=mode)
                        self.assertEqual((caught.exception.code, snap(state)), (code, before))
            self.assertEqual(len({repr(snap(H.apply_kernel(build(tr(136)), command, preflight=mode))) for mode in PREFLIGHT_MODES}), 1)

    def test_knocked_out_by_the_hp_before_reverting(self):
        done = apply_command(board(tr(136)), BOOMERANG)
        self.assertEqual([k[:2] for k in knocked(done)], [(1, DITTO)])
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["target_owner"], record["source"], record["element"]), (0, 1, f"{STARYU}#0", PATH))
        self.assertIn(STARYU, [done.cards[u].card_id for u in done.players[0].hand])
        self.audited(done)
        after = finish(done)
        self.assertEqual((after.phase, after.current_player, len(after.players[0].prizes), len(after.players[1].prizes)), (Phase.MAIN, 1, 5, 6))
        self.assertEqual([after.cards[p.active.card].card_id for p in after.players], [H.RATTATA, H.CHANSEY])
        self.audited(after)

    def test_other_ways_to_change(self):
        """［すごいへんしん］のもとがいなくなる場面と、使い手の入れ替えで別の姿に変わる場面。"""
        for build, command, card, source in ((super_board, UseAttack(0, 1), SUPER, f"{GASTLY}#1"), (switch_board, BOOMERANG, DITTO, f"{TOGEPI}#0")):
            with self.subTest(card=card):
                done = finish(apply_command(build(tr(136)), command))
                self.assertEqual([k[:2] for k in knocked(done)], [(1, card)])
                self.assertEqual([(r["source"], r["element"]) for r in records(done, self.CONV)], [(source, PATH)])
                self.audited(done)

    def test_the_attacker_wins_without_a_bench(self):
        won = finish(apply_command(board(tr(136), bench=()), BOOMERANG))
        self.assertEqual((won.phase, won.result.winner), (Phase.GAME_OVER, 0))
        self.audited(won)

    def test_tails_has_no_record(self):
        """「うら」なら使い手が残り、姿はもどらない。いつもどおりきぜつする。"""
        done = apply_command(board(tr(136), TL), BOOMERANG)
        self.assertEqual(([k[:2] for k in knocked(done)], records(done, self.CONV)), ([(1, DITTO)], []))
        self.audited(done)

    def test_other_damages_are_unchanged(self):
        for damage, gone in ((0, 0), (10, 0), (30, 1)):  # 30: もどったあとの HP 50 でも「きぜつ」する
            for side in (HD, TL):
                with self.subTest(damage=damage, side=side.value):
                    done = [apply_command(board(tr(n), side, damage=damage), BOOMERANG) for n in (135, 136)]
                    self.assertEqual(*[[dict(e) for e in s.log] for s in done])
                    self.assertEqual(len(knocked(done[1])), gone)

    def test_overlap_with_a_knockout_effect_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(136), HD, HD, tool=BAND), BOOMERANG)
        self.assertEqual(caught.exception.code, TK1)

    def test_earlier_paths_are_the_same(self):
        for build, command in ((T61.trainer_board, lambda s: T61.choose(s, T61.EKANS)), (T61.power_board, lambda s: T61.choose(s, H.RATTATA)), (T61.check_board, lambda s: EndTurn(0)),
                               (T61.T46.source_board, lambda s: UseAttack(0, 0)), (T101.own_board, T101.retreat), (T101.other_board, T101.retreat)):
            states = [build(tr(n)) for n in (135, 136)]
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(s, command(s)).log] for s in states]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def game(self):
        """正式な対戦開始からの局: メタモンの前で、カスミのヒトデマンが「スターブーメラン」を 2 回（「うら」「おもて」）使う。"""
        g = Game((deck({STARYU: 4, H.RATTATA: 4}), deck({DITTO: 4, H.RATTATA: 4})), ((STARYU, H.RATTATA, W), (DITTO, H.RATTATA)), conventions="CS-KYUURA-PLAY-TR136@1")
        g.place(0, STARYU, (H.RATTATA,)).place(1, DITTO, (H.RATTATA,)).start().attach(0, W)
        for side in (TL, HD):
            g.state = H.with_coin_results(g.state, side)
            g.do(BOOMERANG).answer_all()
            if side is TL:
                g.end()
        return finish(g.state)

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual([r["element"] for r in records(done, self.CONV)], [PATH])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        # 記録なしで、HP より小さいダメージのきぜつがあれば見つける
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        done = finish(apply_command(board(tr(136)), BOOMERANG))
        self.assertEqual(s2a_problems(done), [])
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        for label, change in (("player", edit(player=1)), ("owner", edit(target_owner=0)), ("element", edit(element="retreat")), ("no_source", lambda log: log[position(log, convention=self.CONV)].pop("source")),
                              ("not_knocked", lambda log: log.pop(position(log, kind="knock_out"))), ("no_attack", lambda log: log.pop(position(log, kind="attack"))),
                              ("twice", lambda log: log.insert(position(log, convention=self.CONV), dict(log[position(log, convention=self.CONV)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
