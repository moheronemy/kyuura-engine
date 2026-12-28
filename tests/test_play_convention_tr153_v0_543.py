"""v0.543（docs/play-convention-tr153-v0.543.md）: きぜつなどのあとの交代で、相手がバトル場に出したポケモンの姿になり、HP がのっているダメージ以下になったメタモンを、すぐあとに「きぜつ」させる
プレイ用の続行規約 PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED@1（開発用の集合 CS-KYUURA-PLAY-TR153@1。v0.453 の規約と入れかえ）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Phase, ResolveDecision, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr136_v0_453 as T136
from tests import test_play_convention_tr61_v0_352 as T61
from tests import test_promote_dead_end_halt_v0_537 as T537
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TK1, DITTO, SUPER, PATH = T61.TK1, T61.DITTO, T61.SUPER, "facing_promoted"
knocked, finish, SIDE = T61.knocked, T61.finish, T537.SIDE


def waiting(key, bench=(H.PONYTA, H.CHANSEY), **kw):
    """40 ダメージのメタモン（プレイヤー 0）の前で、相手の対戦ポケモンが「どく」できぜつし、控えから出すところ。"""
    return T537.waiting(bench, key=key, **kw)


def pick(state, card=H.PONYTA):
    option = next(p.pokemon_id for p in state.players[1].bench if state.cards[p.card].card_id == card)
    return ResolveDecision(1, state.decision.id, (option,))


def attack_board(key, own_bench=(H.CHANSEY,), prizes=6):
    """エビワラー（HP 70）の姿で 40 ダメージのメタモンが、写した「ジャブ」（20）で相手をきぜつさせる番。"""
    return under(H.build_test_state([{**SIDE, "active": {"card": DITTO, "damage": 40, "energy": [H.WATER] * 3}, "bench": list(own_bench)},
                                     {**SIDE, "active": {"card": H.HITMONCHAN, "damage": 60}, "bench": [H.PONYTA, H.CHANSEY], "prizes": prizes}], turn_number=7), key)


def locked(key, ditto=None):
    """クサイハナの「ねばるみつ」（「おもて」。30 ダメージ）で「バトル場をはなれられない」メタモン（ダメージ 40）の前で、クサイハナが「どく」できぜつし、控えのポニータ（HP 40）を出したあと。"""
    state = under(H.build_test_state([{**SIDE, "active": {"card": DITTO, "damage": 10, **(ditto or {})}, "bench": [H.CHANSEY]},
                                      {**SIDE, "active": {"card": "neo1-008", "evolved_from": ["neo1-024"], "damage": 50, "poison": 10, "energy": [H.GRASS] * 3}, "bench": [H.PONYTA]}],
                                     turn_number=8, current_player=1), key)
    state = apply_command(H.with_coin_results(state, *[H.CoinSide.HEADS] * 2), UseAttack(1, 1))
    while state.decision is not None and state.decision.kind == "take_prize":
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
    return apply_command(state, pick(state))


class FacingPromotedKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 153, "0.543.0", "PC-TRANSFORM-CHANGE-KNOCKOUT-FACING-PROMOTED", (TK1,), T136.AttackEndKnockoutTest.CONV
    PATHS = (*T136.AttackEndKnockoutTest.PATHS, PATH)
    DOC, SHEET, CARDS = "play-convention-tr153-v0.543", "play-stop-decision-sheet-v0.541.md", (DITTO, SUPER)

    def stops(self):
        return [("poison", waiting, pick(waiting(tr(153))), TK1)]

    def one(self, done, player=1, owner=0):
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["target_owner"], record["element"]), (player, owner, PATH))

    def test_dead_end_continues(self):
        """控えが HP 40 のポケモンだけ（盤面 51413 と同じ形）: 前の集合では対戦が止まる。"""
        for bench in ((H.PONYTA,), (H.PONYTA, H.PONYTA)):
            for turn in (7, 8):
                with self.subTest(bench=len(bench), turn=turn):
                    for key in (C.DEFAULT_SET, tr(152)):
                        state = waiting(key, bench, turn=turn)
                        halted = apply_command(state, pick(state))
                        self.assertEqual((halted.phase, halted.halt.code), (Phase.HALTED, TK1))
                    state = waiting(tr(153), bench, turn=turn)
                    done = apply_command(state, pick(state))
                    self.assertEqual(knocked(done)[-1], (0, DITTO, "transform", False))
                    self.one(done)
                    self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 1))
                    self.audited(done)
                    after = finish(done, done.turn_number)
                    self.assertEqual((after.phase, len(after.players[1].prizes), after.cards[after.players[0].active.card].card_id), (Phase.MAIN, 2, H.CHANSEY))
                    self.audited(after)

    def test_audit_with_a_leave_locked_pokemon(self):
        """「バトル場をはなれられない」ポケモンのきぜつの規約の記録が、この規約の記録ときぜつのあいだに入る。"""
        done = locked(tr(153))
        self.assertEqual([e["convention"] for e in done.log if e["kind"] == "convention_applied"], [self.CONV, "PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT"])
        self.assertEqual(knocked(done)[-1], (0, DITTO, "transform", False))
        self.one(done)
        self.audited(done)

    def test_after_an_attack(self):
        state = attack_board(tr(153))
        results = [H.apply_kernel(state, UseAttack(0, 0), preflight=mode) for mode in PREFLIGHT_MODES]
        self.assertEqual(len({repr(snap(s)) for s in results}), 1)
        mid = results[0]
        mid = apply_command(mid, ResolveDecision(0, mid.decision.id, mid.decision.options[:1]))
        done = apply_command(mid, pick(mid))
        self.assertEqual([k[:3] for k in knocked(done)], [(1, H.HITMONCHAN, None), (0, DITTO, "transform")])
        self.one(done)
        self.audited(done)
        after = finish(done, 7)
        self.assertEqual((after.phase, after.current_player, after.turn_number), (Phase.MAIN, 1, 8))
        self.audited(after)

    def test_wins(self):
        """メタモンの持ち主に控えがない・相手が最後のサイドを取る。"""
        state = attack_board(tr(153), own_bench=())
        mid = apply_command(state, UseAttack(0, 0))
        mid = apply_command(mid, ResolveDecision(0, mid.decision.id, mid.decision.options[:1]))
        won = finish(apply_command(mid, pick(mid)))
        self.assertEqual((won.phase, won.result.winner), (Phase.GAME_OVER, 1))
        self.audited(won)

    def test_larger_hp_is_unchanged(self):
        for card, damage in ((H.CHANSEY, 40), (H.PONYTA, 30)):
            with self.subTest(card=card, damage=damage):
                logs = []
                for n in (152, 153):
                    state = waiting(tr(n), ditto_damage=damage)
                    logs.append([dict(e) for e in apply_command(state, pick(state, card)).log])
                self.assertEqual(*logs)

    def test_earlier_paths_are_the_same(self):
        for build, command in ((T61.trainer_board, lambda s: T61.choose(s, T61.EKANS)), (T61.power_board, lambda s: T61.choose(s, H.RATTATA)), (T61.check_board, lambda s: EndTurn(0)),
                               (T61.T46.source_board, lambda s: UseAttack(0, 0)), (T136.T101.own_board, T136.T101.retreat), (T136.board, lambda s: T136.BOOMERANG),
                               (T61.T46.promote_board, lambda s: ResolveDecision(1, s.decision.id, s.decision.options[:1]))):
            states = [build(tr(n)) for n in (152, 153)]
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(s, command(s)).log] for s in states]
            self.assertEqual(*logs)
            self.assertTrue(records(apply_command(states[1], command(states[1])), self.CONV))

    def test_audit_from_the_start_and_tampering(self):
        """正式な対戦開始からの局: ダメージ 40 のメタモンの前で、相手のエビワラーが「どく」ではなくワザできぜつし、HP 40 のポニータが出る。"""
        g = Game((deck({DITTO: 4, H.CHANSEY: 4, H.WATER: 20}), deck({H.HITMONCHAN: 4, H.PONYTA: 4, H.FIGHTING: 20})),
                 ((DITTO, H.CHANSEY, H.WATER), (H.HITMONCHAN, H.PONYTA, H.FIGHTING)), conventions="CS-KYUURA-PLAY-TR153@1")
        g.place(0, DITTO, (H.CHANSEY,)).place(1, H.HITMONCHAN, (H.PONYTA,)).start().attach(0, H.WATER).do(UseAttack(0, 0))
        g.attach(1, H.FIGHTING).do(UseAttack(1, 0)).do(UseAttack(0, 0)).do(UseAttack(1, 0)).do(UseAttack(0, 0)).end().do(UseAttack(0, 0))
        done = g.answer_all().state
        self.assertEqual([k[:3] for k in knocked(done)], [(1, H.HITMONCHAN, None), (0, DITTO, "transform")])
        self.one(done)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("dropped", lambda log: log.pop(at(log))), ("owner", lambda log: log[at(log)].update(target_owner=1)), ("player", lambda log: log[at(log)].update(player=0)),
                              ("element", lambda log: log[at(log)].update(element="promoted")), ("timing", lambda log: log[at(log) + 1].pop("timing"))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
