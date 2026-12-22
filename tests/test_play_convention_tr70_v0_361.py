"""v0.361（docs/play-convention-tr70-v0.361.md）: 「みずかき」で山札が 3 枚より少ないプレイヤーは、あるだけ見る（LT1）プレイ用の続行規約 PC-ATTACK-DECK-TOP-SHORT@1
（開発用の集合 CS-KYUURA-PLAY-TR70@1。v0.335 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr56_v0_335 as T56
from tests import test_private_looks_deck_movement_v0_95 as T95
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

LT1, GOLDUCK, PSYDUCK, W, R, X = T56.LT1, H.LIGHT_GOLDUCK, H.PSYDUCK, H.WATER, H.FIRE, H.RATTATA


def board(key, own=(W, X), opponent=(R,)):
    return under(T95.board({"card": GOLDUCK, "energy": [W], "evolved_from": PSYDUCK}, deck=list(own), opponent_deck=list(opponent)), key)


def webbed(state, take=True):
    """「みずかき」を最後まで（``take`` なら、選べるカードをすべて選ぶ）。途中の状態も返す。"""
    seen, turn, state = [], state.turn_number, apply_command(state, UseAttack(0, 0))
    while state.decision is not None and state.turn_number == turn:
        seen.append(state)
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options if take else ()))
    return seen, state


class WebbedShortTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 70, "0.361.0", "PC-ATTACK-DECK-TOP-SHORT", (LT1,), "PC-ARRANGE-DECK-TOP-SHORT"
    PATHS, DOC, SHEET = ("arrange_deck_top", "each_player_take_looked"), "play-convention-tr70-v0.361", "play-stop-decision-sheet-v0.349.md"
    CARDS = (GOLDUCK,)

    def stops(self):
        return [("both_short", board, UseAttack(0, 0), LT1), ("one_empty", lambda key: board(key, (W, X, X, W), ()), UseAttack(0, 0), LT1)]

    def test_both_look_at_what_is_left(self):
        seen, done = webbed(board(tr(70)))
        self.assertEqual([(s.decision.player, len(s.decision.options)) for s in seen], [(0, 1), (1, 1)])
        self.assertEqual([(r["target_owner"], r["required"], r["available"], r["processed"]) for r in records(done, self.CONV)], [(0, 3, 2, 2), (1, 3, 1, 1)])
        self.assertEqual([e["player"] for e in done.log if e["kind"] == "shuffle"], [0, 1])
        for state in (*seen, done):
            self.audited(state)

    def test_an_empty_deck_does_nothing(self):
        for own, opponent, empty in (((W, X, X, W), (), 1), ((), (W, X, X, W), 0)):
            with self.subTest(empty=empty):
                seen, done = webbed(board(tr(70), own, opponent), take=False)
                self.assertEqual([s.decision.player for s in seen], [1 - empty])
                log = done.log
                self.assertEqual([e["player"] for e in log if e["kind"] == "look_at_deck_top_none"], [empty])
                self.assertNotIn(empty, [e["player"] for e in log if e["kind"] == "shuffle"])
                self.assertEqual([r["processed"] for r in records(done, self.CONV)], [0])
                self.audited(done)

    def test_looked_cards_are_private(self):
        from kyuura_engine.observation import visible_log

        _, done = webbed(board(tr(70)), take=False)
        for player in (0, 1):
            other = [e for e in visible_log(done, 1 - player) if e["kind"] == "look_at_deck_top" and e["player"] == player]
            self.assertEqual((len(other), any(isinstance(u, int) for e in other for u in (e.get("cards") or ()))), (1, False))

    def test_enough_cards_are_unchanged(self):
        logs = [[dict(e) for e in webbed(board(tr(n), (W, X, R), (X, X, W, W)))[1].log] for n in (69, 70)]
        self.assertEqual(*logs)

    def test_earlier_path_is_the_same(self):
        logs = []
        for n in (69, 70):
            _, looked = T56.look(T56.board(tr(n)), 1)
            logs.append([{k: v for k, v in e.items() if k != "convention"} for e in looked.log])
        self.assertEqual(*logs)
        self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_flash_search_still_stops(self):
        """ひかるミュウの「フラッシュサーチ」（山札の上の 3 枚から 1 枚を手札に加える）は、この集合でも止まる。"""
        state = under(T95.board({"card": "PRN-044", "energy": [H.LIGHTNING]}, deck=[W, W], opponent_deck=[W] * 5), tr(70))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, UseAttack(0, 0))
        self.assertEqual(caught.exception.code, LT1)

    def game(self, left):
        """正式な対戦開始から番を進め、自分の山札が ``left`` 枚の番に使った局。"""
        g = Game((deck({PSYDUCK: 4, GOLDUCK: 4}), deck({H.CHANSEY: 4})), ((PSYDUCK, GOLDUCK, W), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR70@1")
        g.place(0, PSYDUCK).place(1, H.CHANSEY).start().attach(0, W).end(2).evolve(0, GOLDUCK)
        while len(g.state.players[0].deck) > left:
            g.end(2)
        g.do(UseAttack(0, 0))
        while g.state.decision is not None and "looked" in g.state.decision.kind:
            g.answer(g.state.decision.options)
        return g.state

    def test_log_audit_from_the_start(self):
        for left in (2, 0):
            with self.subTest(left=left):
                done = self.game(left)
                self.assertTrue(records(done, self.CONV))
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        dropped = rewritten(self.game(2), lambda log: log.pop(position(log, convention=self.CONV)))
        self.assertTrue([p for p in log_problems(dropped) if "見るワザの処理ではない" in p])

    def test_audit_detects_tampering(self):
        _, done = webbed(board(tr(70), (W, X, X), (R,)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_owner", lambda log: log[at(log)].update(target_owner=0)),
                              ("other_count", lambda log: log[at(log)].update(available=2, processed=2)), ("enough", lambda log: log[at(log)].update(required=1)),
                              ("not_looked", lambda log: log.pop(at(log) + 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
