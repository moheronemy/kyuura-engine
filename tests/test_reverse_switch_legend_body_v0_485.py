"""v0.485（docs/reverse-switch-legend-body-v0.485.md）: 自分の対戦ポケモンの［でんせつのからだ］がはたらいているときの「ポケモンぎゃくしめい」。使った側は入れ替わらず、相手の側の入れ替えに進む。
v0.484 までは、状態の確かめが、使った側の入れ替えがまだだとみなし、内部エラーで断っていた。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

REVERSE, SUICUNE, ENTEI, W = "neo1-075", "PF3-006", "PF3-005", H.WATER


def board(key=C.DEFAULT_SET, active=SUICUNE, bench=(H.CHANSEY, H.RATTATA), opponent=H.CHANSEY, opponent_bench=(H.CHANSEY, H.RATTATA)):
    return under(H.build_test_state([{"active": active, "bench": list(bench), "hand": [REVERSE], "deck": [W] * 5},
                                     {"active": opponent, "bench": list(opponent_bench), "deck": [W] * 5}], turn_number=7), key)


def play(state):
    return apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", REVERSE)[0]))


class ReverseSwitchTest(unittest.TestCase):
    def clean(self, state):
        self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual((report.status, report.state.decision), ("restored", state.decision))

    def test_only_the_opponent_side_is_switched(self):
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state = board(key)
                asked = play(state)
                self.assertEqual((asked.decision.player, asked.decision.context_value("stage"), asked.decision.options), (0, 1, tuple(p.pokemon_id for p in state.players[1].bench)))
                self.assertEqual([(e["player"], e["pokemon_id"]) for e in asked.log if e["kind"] == "trainer_effect_blocked"], [(0, state.players[0].active.pokemon_id)])
                self.clean(asked)
                for chosen in asked.decision.options:
                    done = apply_command(asked, ResolveDecision(0, asked.decision.id, (chosen,)))
                    self.assertEqual((done.players[0].active.pokemon_id, done.players[1].active.pokemon_id), (state.players[0].active.pokemon_id, chosen))
                    self.assertIsNone(done.decision)
                    self.clean(done)

    def test_other_boards(self):
        """相手の側が効果を受けないなら、使った側だけが入れ替わる。両方なら、どちらも入れ替わらない。相手に控えがいなければ、そこで終わる。"""
        theirs = play(board(active=H.CHANSEY, opponent=ENTEI))
        self.assertEqual((theirs.decision.player, theirs.decision.context_value("stage")), (1, 0))
        done = apply_command(theirs, ResolveDecision(1, theirs.decision.id, theirs.decision.options[:1]))
        self.assertEqual((done.decision, done.players[0].active.pokemon_id), (None, theirs.decision.options[0]))
        self.clean(done)
        for state in (board(opponent=ENTEI, active=SUICUNE), board(opponent_bench=())):
            after = play(state)
            self.assertEqual((after.decision, [p.active.pokemon_id for p in after.players]), (None, [p.active.pokemon_id for p in state.players]))
            self.clean(after)

    def test_the_state_check_still_finds_a_missing_first_stage(self):
        """使った側の入れ替えの記録がないのに、相手の側の決定が出ていれば、今までどおり見つける。"""
        bad = rewritten(play(board()), lambda log: log.pop(position(log, kind="trainer_effect_blocked")))
        self.assertTrue([p for p in check_invariants(bad) if "入れ替えのまえに出ている" in p])

    def test_audit(self):
        g = Game((deck({SUICUNE: 4, REVERSE: 4, H.CHANSEY: 4}), deck({H.CHANSEY: 4, H.RATTATA: 4})), ((SUICUNE, H.CHANSEY, REVERSE), (H.CHANSEY, H.RATTATA)), conventions="CS-KYUURA-PLAY-TR149@1")
        done = g.place(0, SUICUNE, (H.CHANSEY,)).place(1, H.CHANSEY, (H.RATTATA,)).start().trainer(0, REVERSE).answer_all().end().state
        self.assertEqual([e["player"] for e in done.log if e["kind"] == "switch"], [1])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))


if __name__ == "__main__":
    unittest.main()
