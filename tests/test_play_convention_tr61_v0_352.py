"""v0.352（docs/play-convention-tr61-v0.352.md）: トレーナー・特殊能力の処理のあとや、ポケモンチェックで、変身の姿が変わって HP がのっているダメージ以下になったポケモンを「きぜつ」させる（TK1）
プレイ用の続行規約 PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED@1（開発用の集合 CS-KYUURA-PLAY-TR61@1。v0.323 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UseAttack, UsePokemonPower, apply_command
from kyuura_engine.coins import CoinSide
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_play_convention_tr46_v0_323 as T46
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TK1, DITTO, SUPER, EKANS = T46.TK1, T46.DITTO, "ES2-032", T46.EKANS  # メタモン［へんしん］（HP50）・メタモン［すごいへんしん］（HP40）・アーボ（HP40）
knocked, finish = T46.knocked, T46.finish


def trainer_board(key, damage=40, bench=(EKANS, H.HITMONCHAN), opponent_bench=(H.RATTATA,)):
    """エビワラー（HP70）の姿のメタモン（ダメージ ``damage``）の前で、番のプレイヤーが「ポケモンいれかえ」を使い、出すポケモンを選ぶところ。"""
    state = under(H.build_test_state([{"active": H.HITMONCHAN, "bench": list(bench), "hand": [H.SWITCH]},
                                      {"active": {"card": DITTO, "damage": damage}, "bench": list(opponent_bench)}], turn_number=5), key)
    return apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.SWITCH)[0]))


def power_board(key, damage=30, target=H.RATTATA, bench=(H.HITMONCHAN,)):
    """ダメージ ``damage`` のメタモン（HP40）が［すごいへんしん］の「おもて」で、相手のコラッタ（HP30）を選ぶところ。"""
    state = under(H.build_test_state([{"active": {"card": SUPER, "damage": damage}, "bench": list(bench)}, {"active": target, "bench": [H.HITMONCHAN]}], turn_number=5), key)
    return apply_command(H.with_coin_results(state, CoinSide.HEADS), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))


def check_board(key, damage=40, bench=(H.RATTATA,), opponent_bench=(H.RATTATA,), current=0, own_poison=10):
    """「どく」のエビワラー（HP70・ダメージ 60）と、その姿の「どく」のメタモン（ダメージ ``damage``）。番を終えるとポケモンチェックでエビワラーがきぜつし、メタモンは HP50 にもどる。"""
    return under(H.build_test_state([{"active": {"card": H.HITMONCHAN, "damage": 60, "poison": 10}, "bench": list(bench)},
                                     {"active": {"card": DITTO, "damage": damage, **({"poison": own_poison} if own_poison else {})}, "bench": list(opponent_bench)}],
                                    current_player=current, turn_number=5 + current), key)


def choose(state, card):
    d = state.decision
    pick = next(o for o in d.options if state.cards[(state.find_pokemon(o) or (0, None))[1].card].card_id == card)
    return ResolveDecision(d.player, d.id, (pick,))


class TransformChangeExtendedTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 61, "0.352.0", "PC-TRANSFORM-CHANGE-KNOCKOUT-EXTENDED", (TK1,), T46.CONV
    PATHS = ("source_knocked_out", "promoted", "trainer_end", "power_end", "check_source_knocked_out")
    DOC, SHEET, CARDS = "play-convention-tr61-v0.352", "play-stop-decision-sheet-v0.349.md", (DITTO, SUPER, EKANS)

    def stops(self):
        return [("trainer", trainer_board, choose(trainer_board(tr(61)), EKANS), TK1), ("power", power_board, choose(power_board(tr(61)), H.RATTATA), TK1),
                ("check", check_board, EndTurn(0), TK1)]

    def one(self, done, element, owner):
        (record,) = records(done, self.CONV)
        self.assertEqual((record["target_owner"], record["element"]), (owner, element))

    def test_after_a_trainer(self):
        state = trainer_board(tr(61))
        done = apply_command(state, choose(state, EKANS))
        self.assertEqual(knocked(done), [(1, DITTO, "trainer", False)])
        self.one(done, "trainer_end", 1)
        self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 0))
        self.audited(done)
        after = finish(done)
        self.assertEqual((after.phase, after.current_player, len(after.players[0].prizes), after.cards[after.players[1].active.card].card_id), (Phase.MAIN, 0, 5, H.RATTATA))
        self.audited(after)

    def test_trainer_with_only_such_a_choice(self):
        """控えがアーボだけでも使える（1 つ前の集合では、手札から出す前に止まる）。相手に控えがなければ、番のプレイヤーの勝ち。"""
        from kyuura_engine import UnsupportedError

        with self.assertRaises(UnsupportedError) as caught:
            trainer_board(tr(60), bench=(EKANS,))
        self.assertEqual(caught.exception.code, TK1)
        state = trainer_board(tr(61), bench=(EKANS,), opponent_bench=())
        done = finish(apply_command(state, choose(state, EKANS)))
        self.assertEqual((done.phase, done.result.winner), (Phase.GAME_OVER, 0))

    def test_after_a_power(self):
        state = power_board(tr(61))
        done = apply_command(state, choose(state, H.RATTATA))
        self.assertEqual(knocked(done), [(0, SUPER, "power", False)])
        self.one(done, "power_end", 0)
        self.audited(done)
        after = finish(done)
        self.assertEqual((after.phase, after.current_player, len(after.players[1].prizes), after.cards[after.players[0].active.card].card_id), (Phase.MAIN, 0, 5, H.HITMONCHAN))
        self.audited(after)

    def test_pokemon_check_is_simultaneous(self):
        for current in (0, 1):
            with self.subTest(current=current):
                done = apply_command(check_board(tr(61), current=current), EndTurn(current))
                self.assertEqual(sorted(knocked(done)), [(0, H.HITMONCHAN, "pokemon_check", False), (1, DITTO, "pokemon_check", False)])
                self.one(done, "check_source_knocked_out", 1)
                self.assertEqual((done.decision.kind, done.decision.player), ("prize_first", current))
                self.audited(done)
                after = finish(done, 6 + current)
                while after.decision is not None:
                    after = finish(after, after.turn_number)
                self.assertEqual([len(p.prizes) for p in after.players], [5, 5])
                self.audited(after)

    def test_pokemon_check_outcomes(self):
        lost = finish(apply_command(check_board(tr(61), opponent_bench=()), EndTurn(0)))
        self.assertEqual((lost.phase, lost.result.winner), (Phase.GAME_OVER, 0))
        both = apply_command(check_board(tr(61), bench=(), opponent_bench=()), EndTurn(0))
        while both.phase is not Phase.SUDDEN_DEATH:
            both = apply_command(both, ResolveDecision(both.decision.player, both.decision.id, both.decision.options[:1]))

    def test_other_cases_are_unchanged(self):
        """姿が変わっても HP がダメージより大きい・ほかの控えを選ぶなら、1 つ前の集合と同じログ。"""
        def log(state, command=None):
            return [dict(e) for e in (state if command is None else apply_command(state, command)).log]
        for name, run in {"trainer_low": lambda k: log(s := trainer_board(k, 30), choose(s, EKANS)), "trainer_other": lambda k: log(s := trainer_board(k), choose(s, H.HITMONCHAN)),
                          "power_low": lambda k: log(s := power_board(k, 20), choose(s, H.RATTATA)), "check_low": lambda k: log(check_board(k, 30), EndTurn(0))}.items():
            with self.subTest(name=name):
                self.assertEqual(run(tr(60)), run(tr(61)))

    def test_earlier_paths_are_the_same(self):
        def same(build, command):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(build(tr(n)), command).log] for n in (60, 61)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)
        same(T46.source_board, UseAttack(0, 0))
        d = T46.promote_board(tr(61)).decision
        same(T46.promote_board, ResolveDecision(1, d.id, d.options[:1]))

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: ダメージ 40 のメタモンの前で、「ポケモンいれかえ」でアーボを出す。"""
        g = Game((deck({H.HITMONCHAN: 4, EKANS: 4, H.SWITCH: 4, H.FIGHTING: 12}), deck({DITTO: 4, H.CHANSEY: 4})),
                 ((H.HITMONCHAN, EKANS, H.SWITCH, H.FIGHTING), (DITTO, H.CHANSEY)), conventions="CS-KYUURA-PLAY-TR61@1")
        g.place(0, H.HITMONCHAN, (EKANS,)).place(1, DITTO, (H.CHANSEY,)).start().attach(0, H.FIGHTING).do(UseAttack(0, 0)).answer_all()
        g.end().do(UseAttack(0, 0)).answer_all()
        g.end()
        self.assertEqual(g.active(1).damage, 40)
        g.trainer(0, H.SWITCH)
        g.do(choose(g.state, EKANS))
        done = g.answer_all().state
        self.assertEqual([r["element"] for r in records(done, self.CONV)], ["trainer_end"])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        s, p = trainer_board(tr(61)), power_board(tr(61))
        trainer, power = finish(apply_command(s, choose(s, EKANS))), finish(apply_command(p, choose(p, H.RATTATA)))
        check = apply_command(check_board(tr(61)), EndTurn(0))
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        drop = lambda **fields: lambda log: log.pop(position(log, **fields))
        for label, done, change in (("trainer_owner", trainer, edit(target_owner=0)), ("trainer_element", trainer, edit(element="power_end")), ("trainer_not_knocked", trainer, drop(kind="knock_out")),
                                    ("power_owner", power, edit(target_owner=1)), ("power_not_used", power, drop(kind="pokemon_power")),
                                    ("check_not_knocked", check, drop(kind="knock_out", player=1)), ("check_element", check, edit(element="source_knocked_out")),
                                    ("check_outside", check, drop(kind="pokemon_check"))):
            with self.subTest(label=label):
                self.assertEqual(s2a_problems(done), [])
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
