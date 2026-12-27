"""v0.517（docs/devolve-copied-form-knockout-v0.517.md）: 退化スプレー・退化スプレーHYPER で自分の対戦ポケモンが退化し、その姿を写す相手の［へんしん］のメタモンも HP がなくなるとき、同時の
きぜつとして処理する（TK1 の続行規約 v0.352 のある集合。v0.516 までは内部エラー）。"""

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.log_audit import log_problems, observation_problems, s2a_problems, serialization_problems

SPRAY, HYPER, DITTO, RAICHU, PIKACHU, L = "PMCG1-086", "neo2-056", "PMCG3-042", "neo2-021", "ES1-019", H.LIGHTNING
TR = "CS-KYUURA-PLAY-TR149"


def board(card, damage=30, ditto_damage=30, bench=(1, 1), prizes=3, key=TR):
    """HP30 のピカチュウから進化したわるいライチュウの前に、相手のメタモン（わるいライチュウの姿）がいる。"""
    side = {"deck": [L] * 5, "prizes": [L] * prizes}
    state = H.build_test_state([
        {**side, "active": {"card": RAICHU, "evolved_from": [PIKACHU], "energy": [L], "damage": damage}, "bench": [H.CHANSEY] * bench[0], "hand": [card]},
        {**side, "active": {"card": DITTO, "damage": ditto_damage}, "bench": [H.CHANSEY] * bench[1]}], turn_number=7, seed=1)
    if key is not None:
        state.conventions = C.registered_identity((key, 1))
    return state


class DevolveCopiedFormTest(unittest.TestCase):
    def play(self, state):
        """使って、退化させるところまで答える。"""
        state = H.apply_kernel(state, PlayTrainer(0, state.players[0].hand[0]))
        while state.trainer_in_use is not None:
            d = state.decision
            state = H.apply_kernel(state, ResolveDecision(d.player, d.id, tuple(d.options[-1:])))
        return state

    def finish(self, state, first=0):
        asked = []
        while state.decision is not None:
            d = state.decision
            asked.append((d.kind, d.player))
            self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))
            state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
            state = H.apply_kernel(state, ResolveDecision(d.player, d.id, (first,) if d.kind == "prize_first" else tuple(d.options[:1])))
        return state, asked

    def test_both_knocked_out_at_once(self):
        for card in (SPRAY, HYPER):
            for first in (0, 1):
                with self.subTest(card=card, first=first):
                    done, asked = self.finish(self.play(board(card)), first)
                    self.assertEqual(asked, [("prize_first", 0), ("take_prize", first), ("take_prize", 1 - first), ("promote_active", 1), ("promote_active", 0)])
                    self.assertEqual([(e["player"], e["timing"]) for e in done.log if e["kind"] == "knock_out"], [(0, "trainer"), (1, "trainer")])
                    self.assertEqual(([len(p.prizes) for p in done.players], done.phase.value, done.current_player), ([2, 2], "main", 0))
                    self.assertEqual((s2a_problems(done), check_invariants(done)), ([], []))

    def test_who_wins(self):
        """勝ち負けは、今までの同時のきぜつと同じ表（p.311）。"""
        for bench, prizes, outcome in (((0, 1), 3, 1), ((1, 0), 3, 0), ((1, 1), 1, None)):
            with self.subTest(bench=bench, prizes=prizes):
                done, _ = self.finish(self.play(board(SPRAY, bench=bench, prizes=prizes)))
                if outcome is None:
                    self.assertEqual(done.phase.value, "sudden_death")
                else:
                    self.assertEqual((done.phase.value, done.log[-1]["winner"]), ("game_over", outcome))

    def test_only_one_side(self):
        for damage, ditto, gone in ((30, 20, [0]), (20, 30, [1]), (20, 20, [])):
            with self.subTest(damage=damage, ditto=ditto):
                done, _ = self.finish(self.play(board(SPRAY, damage, ditto)))
                self.assertEqual([e["player"] for e in done.log if e["kind"] == "knock_out"], gone)

    def test_strict_still_stops(self):
        for key in (None, "CS-KYUURA-PLAY-TR60"):
            with self.subTest(key=key), self.assertRaises(UnsupportedError) as caught:
                self.play(board(SPRAY, key=key))
            self.assertEqual(caught.exception.code, "UNRESOLVED_TRANSFORM_REVERT_KNOCKOUT_TIMING")

    def test_log_audit_from_the_start(self):
        """正式な開始から。わるいライチュウとメタモンが 30 ずつ受けてから、退化スプレーを使う。書きかえた記録も見つける。"""
        g = Game((deck({PIKACHU: 4, RAICHU: 4, SPRAY: 4, H.CHANSEY: 4, L: 30}), deck({DITTO: 4, H.CHANSEY: 4, L: 30})),
                 ((PIKACHU, RAICHU, SPRAY, H.CHANSEY, L), (DITTO, H.CHANSEY, L, L)), conventions=f"{TR}@1")
        g.place(0, PIKACHU, (H.CHANSEY,)).place(1, DITTO, (H.CHANSEY,)).start().attach(0, L).end().attach(1, L).end().evolve(0, RAICHU)
        while (g.active(0).damage, g.active(1).damage) != (30, 30) or g.state.current_player != 0:
            player = g.state.current_player
            if len(g.active(player).energy) < 3 and H.uids(g.state, player, "hand", L):
                g.attach(player, L)
            if len(g.active(player).energy) == 3 and g.active(1 - player).damage == 0:
                g.state = H.with_coin_results(g.state, H.CoinSide.TAILS)
                g.do(UseAttack(player, 0, card=None if player == 0 else g.active(0).card))  # メタモンは、写したワザを使う
            else:
                g.end()
        g.trainer(0, SPRAY)
        while g.state.decision is not None:
            g.answer(tuple(g.state.decision.options[-1:]))
        knocked = [i for i, e in enumerate(g.state.log) if e["kind"] == "knock_out"]
        self.assertEqual([g.state.log[i]["player"] for i in knocked], [0, 1])
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        record = position(g.state.log, kind="convention_applied", element="trainer_end")
        for change in (lambda log: log.pop(record), lambda log: log[knocked[1]].update(timing="power")):
            bad = rewritten(g.state, change)
            self.assertNotEqual(log_problems(bad) + s2a_problems(bad), [])


if __name__ == "__main__":
    unittest.main()
