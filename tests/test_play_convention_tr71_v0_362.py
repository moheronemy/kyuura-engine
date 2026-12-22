"""v0.362（docs/play-convention-tr71-v0.362.md）: ［とうめい］のポケモンが、ワザの効果で［とうめい］のポケモンと入れ替わるとき、［とうめい］のコインを、受ける順に投げる（T27）プレイ用の続行規約
PC-TRANSPARENCY-COIN-RECEIVING-ORDER@1（開発用の集合 CS-KYUURA-PLAY-TR71@1。v0.283 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_play_convention_tr34_v0_283 as T34
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

T27, GRIMER, HAUNTER, GASTLY = T34.T27, "PMCG6-007", T34.HAUNTER, T34.GASTLY  # キョウのベトベター（0: ベトベトハンド）
HD, TL = CoinSide.HEADS, CoinSide.TAILS


def board(key, *sides, bench=None):
    """コインの順: ワザのコイン → 入れ替えを受けるゴーストの［とうめい］ → 新しいゴーストの［とうめい］。"""
    state = H.build_test_state([{"active": {"card": GRIMER, "energy": [H.GRASS]}, "bench": [H.RATTATA]},
                                {"active": T34.haunter(), "bench": [T34.haunter(), H.CHANSEY] if bench is None else bench}], turn_number=5)
    return under(H.with_coin_results(state, *(sides or (HD, TL, TL))), key)


def hand(state, pick=0):
    """「ベトベトハンド」を使い、選ぶ決定があれば、控えの ``pick`` 番目を選ぶ。"""
    turn, state = state.turn_number, apply_command(state, UseAttack(0, 0))
    while state.decision is not None and state.turn_number == turn:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[pick:pick + 1]))
    return state


class ReceivingOrderTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 71, "0.362.0", "PC-TRANSPARENCY-COIN-RECEIVING-ORDER", (T27,), T34.CONV_ID
    PATHS, DOC, SHEET, CARDS = ("switched_in",), "play-convention-tr71-v0.362", "play-stop-decision-sheet-v0.349.md", (GRIMER, HAUNTER)

    def stops(self):
        only = lambda key: board(key, bench=[T34.haunter()])  # 控えがゴーストだけ
        return [("only_haunter", only, UseAttack(0, 0), T27)]

    def checks(self, state):
        return [(e["element"], e["result"]) for e in state.log if e["kind"] == "evade_check"]

    def test_each_pokemon_flips_when_it_receives(self):
        for second, poisoned in ((TL, True), (HD, False)):
            with self.subTest(second=second):
                state = board(tr(71), HD, TL, second)
                old, new = state.players[1].active, state.players[1].bench[0]
                done = hand(state)
                self.assertEqual([r for _, r in self.checks(done)], ["tails", second.value])
                self.assertEqual(done.players[1].active.pokemon_id, new.pokemon_id)
                self.assertEqual([e["condition"] for e in done.log if e["kind"] == "special_condition"], ["poison"] if poisoned else [])
                (record,) = records(done, self.CONV)
                self.assertEqual((record["target_owner"], record["target"], list(record["pokemon_ids"])), (1, new.pokemon_id, [old.pokemon_id]))
                self.audited(done)

    def test_heads_first_means_no_switch(self):
        """入れ替えを受けなければ、入れ替わるポケモンはいないので、2 回目のコインも記録もない。"""
        done = hand(board(tr(71), HD, HD))
        self.assertEqual(([r for _, r in self.checks(done)], records(done, self.CONV)), (["heads"], []))
        self.assertNotIn("special_condition", [e["kind"] for e in done.log])
        self.audited(done)

    def test_switching_in_another_pokemon_is_unchanged(self):
        logs = [[dict(e) for e in hand(board(tr(n), bench=[H.CHANSEY])).log] for n in (70, 71)]
        self.assertEqual(*logs)

    def test_board_order_is_the_same(self):
        """v0.283 の場面（わるいマグカルゴの「かえんだん」）は、規約の名前のほかは同じログ。"""
        for coins in T34.COINS:
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T34.play(T34.flame_board(tr(n), *coins)).log] for n in (70, 71)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_log_audit_from_the_start(self):
        g = Game((deck({GRIMER: 4, H.GRASS: 12}), deck({GASTLY: 4, HAUNTER: 4})), ((GRIMER, H.GRASS), (GASTLY, GASTLY, HAUNTER, HAUNTER)), conventions="CS-KYUURA-PLAY-TR71@1")
        g.place(0, GRIMER).place(1, GASTLY, (GASTLY,)).start().attach(0, H.GRASS).end(3).evolve(1, HAUNTER)
        from kyuura_engine import EvolvePokemon

        g.do(EvolvePokemon(1, g.uid(1, HAUNTER), g.state.players[1].bench[0].pokemon_id)).end()
        g.state = H.with_coin_results(g.state, HD, TL, TL)
        done = hand(g.state)
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = hand(board(tr(71)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("removed", lambda log: log.pop(at(log))), ("other_player", lambda log: log[at(log)].update(player=1)), ("other_target", lambda log: log[at(log)].update(target=99)),
                              ("no_earlier", lambda log: log[at(log)].update(pokemon_ids=())), ("no_coin", lambda log: log.pop(at(log) + 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
