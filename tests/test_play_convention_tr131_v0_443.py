"""v0.443（docs/play-convention-tr131-v0.443.md）: クチバシティジムのコインは、ワザを失敗させるコインのあとに投げる。ワザが失敗したら投げない（VM1）プレイ用の続行規約
PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS@1（開発用の集合 CS-KYUURA-PLAY-TR131@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

VM1, W, F, HD, TL = "UNRESOLVED_VERMILION_GYM_ATTACK_ORDER", H.WATER, "PMCG1-102", H.CoinSide.HEADS, H.CoinSide.TAILS
GYM, RATTATA, SPEAROW, PICHU, SHELLDER = "PMCG5-076", "PMCG5-056", "PMCG5-057", "neo1-042", "PMCG3-012"
QUICK = UseAttack(0, 1, stadium_coin=True)


def board(key, *sides, opponent=H.CHANSEY, smoke=False, active=RATTATA, **conditions):
    """7 番に、プレイヤー 0 がクチバシティジムを出したところ（``smoke`` なら、6 番に相手のタッツーの「えんまく」を受けている）。"""
    state = H.build_test_state([{"active": {"card": active, "energy": [F, F], **conditions}, "bench": [H.CHANSEY], "hand": [GYM], "deck": [W] * 5},
                                {"active": {"card": H.HORSEA, "energy": [W]} if smoke else opponent, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=8 if smoke else 7, current_player=1 if smoke else 0)
    state = under(state, key)
    if smoke:
        state = apply_command(state, UseAttack(1, 0))
    state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", GYM)[0]))
    return H.with_coin_results(state, *(sides or (TL,)))


def coins(state):
    return [(e["source"], e["result"]) for e in state.log if e["kind"] == "coin_flip"]


class GymCoinOrderTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 131, "0.443.0", "PC-VERMILION-GYM-COIN-AFTER-FAILURE-COINS", (VM1,)
    DOC, SHEET, CARDS = "play-convention-tr131-v0.443", "play-stop-decision-sheet-v0.437.md", (GYM, RATTATA, PICHU)

    def stops(self):
        return [("confused", lambda key: board(key, confusion=True), QUICK, VM1), ("smoke", lambda key: board(key, smoke=True), QUICK, VM1), ("baby", lambda key: board(key, opponent=PICHU), QUICK, VM1)]

    def check(self, state, seen, own, opponent):
        done = apply_command(state, QUICK)
        self.assertEqual(coins(done)[len(coins(state)):], seen)
        self.assertEqual((done.players[0].active.damage, done.players[1].active.damage), (own, opponent))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "card")], [0, f"{RATTATA}#1", state.players[0].active.pokemon_id, state.stadium.card])
        self.audited(done)

    def test_confused(self):
        """こんらんの「うら」は 20 ダメージだけ。「おもて」ならジムのコイン（+10 か、自分に 10）、でんこうせっかのコイン。"""
        for sides, seen, own, opponent in (((TL,), [("confusion", "tails")], 20, 0),
                                           ((HD, HD, TL), [("confusion", "heads"), ("stadium", "heads"), ("attack", "tails")], 0, 20),
                                           ((HD, TL, TL), [("confusion", "heads"), ("stadium", "tails"), ("attack", "tails")], 10, 10)):
            with self.subTest(sides=sides):
                self.check(board(tr(131), *sides, confusion=True), seen, own, opponent)

    def test_smokescreen(self):
        for sides, seen, own, opponent in (((TL,), [("attack_check", "tails")], 10, 0), ((HD, TL, TL), [("attack_check", "heads"), ("stadium", "tails"), ("attack", "tails")], 20, 10)):  # 「えんまく」で受けた 10 をふくむ
            with self.subTest(sides=sides):
                self.check(board(tr(131), *sides, smoke=True), seen, own, opponent)

    def test_baby_rule_and_confusion(self):
        for confusion, sides, seen, own, opponent in ((False, (TL,), [("baby_rule", "tails")], 0, 0), (False, (HD, TL, TL), [("baby_rule", "heads"), ("stadium", "tails"), ("attack", "tails")], 10, 10),
                                                      (True, (HD, TL), [("baby_rule", "heads"), ("confusion", "tails")], 20, 0),
                                                      (True, (HD, HD, TL, TL), [("baby_rule", "heads"), ("confusion", "heads"), ("stadium", "tails"), ("attack", "tails")], 10, 10)):
            with self.subTest(confusion=confusion, sides=sides):
                self.check(board(tr(131), *sides, opponent=PICHU, **({"confusion": True} if confusion else {})), seen, own, opponent)

    def test_an_attack_that_may_fail_still_stops(self):
        """マチスのオニスズメの、説明が「「うら」なら、このワザは失敗する」と書くワザ。"""
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(131), active=SPEAROW, confusion=True), UseAttack(0, self.failing_index(), stadium_coin=True))
        self.assertEqual(caught.exception.code, VM1)

    def failing_index(self):
        state = board(tr(131), active=SPEAROW)
        return next(i for i, a in enumerate(state.definitions[SPEAROW].attacks) if "失敗" in (a.text_ja or ""))

    def test_without_other_coins_it_is_unchanged(self):
        for command, conditions in ((QUICK, {}), (UseAttack(0, 1), {"confusion": True})):
            logs = [[dict(e) for e in apply_command(board(tr(n), HD, HD, HD, **conditions), command).log] for n in (130, 131)]
            self.assertEqual(*logs)

    def game(self, *sides):
        """正式な対戦開始からの局: シェルダーの「おもて」でこんらんになったマチスのコラッタが、次の番にジムのコインを選んで「きあいだめ」を使う。"""
        g = Game((deck({RATTATA: 4, GYM: 4}), deck({SHELLDER: 4})), ((RATTATA, GYM, W, W), (SHELLDER, W)), conventions="CS-KYUURA-PLAY-TR131@1")
        g.place(0, RATTATA).place(1, SHELLDER).start().attach(0).end().attach(1)
        g.state = H.with_coin_results(g.state, HD)
        g.do(UseAttack(1, 0)).attach(0).trainer(0, GYM)
        g.state = H.with_coin_results(g.state, *sides)
        return g.do(QUICK).answer_all().end().state

    def test_log_audit_from_the_start(self):
        for sides in ((TL,), (HD, HD, TL), (HD, TL, TL)):
            with self.subTest(sides=sides):
                done = self.game(*sides)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(131), HD, TL, TL, confusion=True), QUICK)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        gym = lambda log: position(log, kind="stadium_attack_coin")
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("card", lambda log: log[at(log)].update(card=0)), ("dropped", lambda log: log.pop(at(log))),
                              ("no_gym_coin", lambda log: log.pop(gym(log))), ("gym_first", lambda log: log.insert(at(log) + 1, log.pop(gym(log))))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))
        failed = apply_command(board(tr(131), TL, confusion=True), QUICK)
        self.assertEqual(s2a_problems(failed), [])


if __name__ == "__main__":
    unittest.main()
