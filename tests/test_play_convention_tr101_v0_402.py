"""v0.402（docs/play-convention-tr101-v0.402.md）: 「にげる」で変身の姿が変わって HP がのっているダメージ以下になったポケモンを、「にげる」のすぐあとに「きぜつ」させる（TK1）プレイ用の続行規約
PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT@1（開発用の集合 CS-KYUURA-PLAY-TR101@1。v0.352 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, Retreat, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_play_convention_tr61_v0_352 as T61
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TK1, DITTO, SUPER, HD, TL = T61.TK1, T61.DITTO, T61.SUPER, H.CoinSide.HEADS, H.CoinSide.TAILS
GASTLY, RAICHU = "PMCG3-029", {"card": "PMCG1-038", "evolved_from": H.PIKACHU}
SPIKER, TRAP = {"card": H.FORRETRESS_NEO2, "evolved_from": H.PINECO_NEO4}, {"card": "PMCG4-043", "evolved_from": "PMCG4-038"}
# ライチュウ（HP80・にげる 1）・ゴース（HP50・にげる 0）・フォレトス［まきびし］・わるいダグトリオ［おとしあな］
knocked, finish = T61.knocked, T61.finish


def own_board(key, damage=60, opponent_bench=(H.RATTATA,), bench=(H.CHANSEY,), **active):
    """ライチュウの姿のメタモン（ダメージ ``damage``）の持ち主の番。"""
    return under(H.build_test_state([{"active": {"card": DITTO, "damage": damage, "energy": [H.WATER], **active}, "bench": list(bench)}, {"active": RAICHU, "bench": list(opponent_bench)}],
                                    turn_number=7), key)


def other_board(key, damage=30, bench=(H.RATTATA,), ditto_bench=(H.CHANSEY,)):
    """ゴースの姿のメタモン（ダメージ ``damage``）の前の、相手の番。"""
    return under(H.build_test_state([{"active": GASTLY, "bench": list(bench)}, {"active": {"card": DITTO, "damage": damage}, "bench": list(ditto_bench)}], turn_number=7), key)


def super_board(key, damage=40):
    """［すごいへんしん］で相手のライチュウの姿になったメタモン（ダメージ ``damage``）の持ち主の番。"""
    state = under(H.build_test_state([{"active": {"card": SUPER, "energy": [H.WATER]}, "bench": [H.CHANSEY]}, {"active": RAICHU, "bench": [H.RATTATA]}], turn_number=7), key)
    state = apply_command(H.with_coin_results(state, HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    state = apply_command(state, ResolveDecision(0, state.decision.id, (state.players[1].active.pokemon_id,)))
    state.players[0].active.damage = damage
    return state


def retreat(state, index=0):
    p = state.players[0]
    return Retreat(0, tuple(p.active.energy), p.bench[index].card)


class RetreatRevertKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 101, "0.402.0", "PC-TRANSFORM-CHANGE-KNOCKOUT-RETREAT", (TK1,), T61.TransformChangeExtendedTest.CONV
    PATHS = (*T61.TransformChangeExtendedTest.PATHS, "retreat")
    DOC, SHEET, CARDS = "play-convention-tr101-v0.402", "play-stop-decision-sheet-v0.401.md", (DITTO, SUPER)

    def stops(self):
        return [(name, build, retreat(build(tr(101))), TK1) for name, build in (("own", own_board), ("other", other_board), ("super", super_board))]

    def one(self, done, owner):
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["target_owner"], record["element"]), (0, owner, "retreat"))

    def test_own_pokemon_returns_to_the_bench(self):
        for build, card in ((own_board, DITTO), (super_board, SUPER)):
            with self.subTest(card=card):
                state = build(tr(101))
                done = apply_command(state, retreat(state))
                self.assertEqual(knocked(done), [(0, card, "retreat", False)])
                self.one(done, 0)
                self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 1))
                self.audited(done)
                after = finish(done)
                self.assertEqual((after.phase, after.current_player, after.turn_number, len(after.players[1].prizes), len(after.players[0].bench)), (Phase.MAIN, 0, 7, 5, 0))
                self.audited(after)

    def test_the_opponents_pokemon_changes(self):
        state = other_board(tr(101))
        done = apply_command(state, retreat(state))
        self.assertEqual(knocked(done), [(1, DITTO, "retreat", False)])
        self.one(done, 1)
        self.audited(done)
        after = finish(done)
        self.assertEqual((after.phase, after.current_player, len(after.players[0].prizes), after.cards[after.players[1].active.card].card_id), (Phase.MAIN, 0, 5, H.CHANSEY))
        self.audited(after)
        won = finish(apply_command(s := other_board(tr(101), ditto_bench=()), retreat(s)))
        self.assertEqual((won.phase, won.result.winner), (Phase.GAME_OVER, 0))

    def test_reactions(self):
        """出たポケモンが［まきびし］できぜつしなければ続け、きぜつするなら止める。［おとしあな］も止める。"""
        state = own_board(tr(101), opponent_bench=(SPIKER,))
        done = apply_command(state, retreat(state))
        self.assertEqual([k[1] for k in knocked(done)], [DITTO])
        self.assertEqual(done.players[0].active.damage, 10)
        self.audited(done)
        for name, opponent, damaged in (("spikes", SPIKER, True), ("trap", TRAP, False)):
            with self.subTest(name=name):
                state = own_board(tr(101), opponent_bench=(opponent,), bench=(H.RATTATA,))
                state.players[0].bench[0].damage = 20 if damaged else 0
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, retreat(state))
                self.assertEqual(caught.exception.code, TK1)

    def test_other_cases_are_unchanged(self):
        def log(state):
            return [dict(e) for e in apply_command(H.with_coin_results(state, TL), retreat(state)).log]
        for name, build in (("own_low", lambda k: own_board(k, 40)), ("other_low", lambda k: other_board(k, 20)), ("super_low", lambda k: super_board(k, 30)), ("confused", lambda k: own_board(k, 40, confusion=True))):
            with self.subTest(name=name):
                self.assertEqual(log(build(tr(100))), log(build(tr(101))))

    def test_earlier_paths_are_the_same(self):
        for build, command in ((T61.trainer_board, lambda s: T61.choose(s, T61.EKANS)), (T61.power_board, lambda s: T61.choose(s, H.RATTATA)), (T61.check_board, lambda s: EndTurn(0)),
                               (T61.T46.source_board, lambda s: UseAttack(0, 0))):
            states = [build(tr(n)) for n in (100, 101)]
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(s, command(s)).log] for s in states]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: ラッキーの姿でダメージを受けたメタモンがにげる。"""
        g = Game((deck({DITTO: 4, H.RATTATA: 4}), deck({H.HITMONCHAN: 4, H.FIGHTING: 20})), ((DITTO, H.RATTATA, H.WATER, H.WATER), (H.HITMONCHAN, H.FIGHTING, H.FIGHTING)),
                 conventions="CS-KYUURA-PLAY-TR101@1")
        g.place(0, DITTO, (H.RATTATA,)).place(1, H.HITMONCHAN).start().attach(0).end().attach(1, H.FIGHTING).do(UseAttack(1, 0))
        g.attach(0).end().attach(1, H.FIGHTING).do(UseAttack(1, 0))
        while g.active(0).damage < 50:
            g.end().do(UseAttack(1, 0))
        done = g.do(Retreat(0, tuple(g.active(0).energy[:g.state.card_def(g.active(1).card).retreat_cost]), g.state.players[0].bench[0].card)).answer_all().state
        self.assertEqual([r["element"] for r in records(done, self.CONV)], ["retreat"])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        own = finish(apply_command(s := own_board(tr(101)), retreat(s)))
        other = finish(apply_command(s := other_board(tr(101)), retreat(s)))
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        for label, done, change in (("owner", own, edit(target_owner=1)), ("player", own, edit(player=1)), ("element", own, edit(element="trainer_end")),
                                    ("not_knocked", own, lambda log: log.pop(position(log, kind="knock_out"))), ("no_retreat", own, lambda log: log.pop(position(log, kind="retreat"))),
                                    ("timing", other, lambda log: log[position(log, kind="knock_out")].update(timing="trainer")), ("other_owner", other, edit(target_owner=0)),
                                    ("twice", other, lambda log: log.insert(position(log, convention=self.CONV), dict(log[position(log, convention=self.CONV)])))):
            with self.subTest(label=label):
                self.assertEqual(s2a_problems(done), [])
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
