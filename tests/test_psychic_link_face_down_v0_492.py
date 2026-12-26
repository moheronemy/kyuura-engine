"""v0.492（docs/psychic-link-face-down-v0.492.md）: ナツメのフーディン（GD6-004）の［サイコリンク］がはたらく場に、自分のうらのカード（マチスの秘策）がある。
v0.491 までは、うらのカードのタイプを読んで、操作の候補・観測の作成が例外になり、ワザも使えなかった。"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, RevealFaceDown, UseAttack, apply_command, check_invariants, observe
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from kyuura_engine import snapshot as S
from kyuura_engine.errors import HiddenPropertyRead, IllegalActionError
from kyuura_engine.legal_actions import ActionHost
from tests import helpers as H
from tests.audit_games import position
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

PLAN, PSY, W = "PMCG5-093", "PMCG1-101", H.WATER
ALAKAZAM = {"card": "GD6-004", "evolved_from": ["GD6-001", "GD6-003"], "energy": [PSY] * 4}
GASTLY, MEWTWO, TOGEPI = "PMCG1-044", "PR1-007", "PR1-065"
HD = H.CoinSide.HEADS


def board(hidden, key=C.DEFAULT_SET, opponent=H.CHANSEY, bench=(MEWTWO,)):
    """フーディンがバトル場にいて、``hidden`` をマチスの秘策でうらにしてベンチに出した盤面。"""
    state = under(H.build_test_state([{"active": dict(ALAKAZAM), "bench": list(bench), "hand": [PLAN, hidden], "deck": [W] * 5},
                                      {"active": {"card": opponent, "energy": [W] * 3}, "bench": [H.CHANSEY], "deck": [W] * 5}], turn_number=7), key)
    uid = H.uids(state, 0, "hand", hidden)[0]
    asked = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", PLAN)[0]))
    return apply_command(asked, ResolveDecision(0, asked.decision.id, (uid,))), uid


def shown(state, viewer=0):
    return observe(state, viewer)["players"][0]["active"]["attacks"]


class PsychicLinkFaceDownTest(unittest.TestCase):
    def test_queries_and_known_attacks(self):
        """候補も観測も作れる。おもてのポケモンのワザは今までどおり持ち、うらのカードのワザは並ばない。"""
        for key in (C.DEFAULT_SET, tr(149)):
            with self.subTest(key=key[0]):
                state, uid = board(GASTLY, key)
                self.assertEqual({a["card_id"] for a in shown(state)}, {"GD6-004", MEWTWO})
                for actor in (0, 1):
                    ActionHost.from_state(state).session(actor).candidates()
                for viewer in (0, 1, None):
                    observe(state, viewer)
                self.assertEqual((check_invariants(state), observation_problems(state), s2a_problems(state)), ([], [], []))
                self.assertEqual(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).status, "restored")

    def test_known_attacks_can_be_used(self):
        """自分のワザ・おもてのミュウツーのワザを使える。"""
        state, _ = board(GASTLY)
        for command in (UseAttack(0, 0), UseAttack(0, 1, state.players[0].bench[0].card)):
            done = apply_command(state, command)
            self.assertGreater(done.players[1].active.damage, 0)
            self.assertEqual((check_invariants(done), observation_problems(done)), ([], []))

    def test_the_hidden_attack_stops(self):
        """うらのカードのワザを指すと、FD1 で止める。答えは本当のカードによらない。おもてにすれば使える。"""
        for hidden in (GASTLY, H.CHANSEY, H.SWITCH):
            with self.subTest(hidden=hidden):
                state, uid = board(hidden)
                with self.assertRaises(HiddenPropertyRead):
                    apply_command(state, UseAttack(0, 0, uid))
                with self.assertRaises(IllegalActionError) as caught:
                    apply_command(state, UseAttack(0, 0, state.players[1].bench[0].card))
                self.assertEqual(caught.exception.code, "INVALID_ATTACK")
        state, uid = board(GASTLY)
        opened = apply_command(state, RevealFaceDown(0, state.players[0].bench[-1].pokemon_id))
        self.assertIn(GASTLY, {a["card_id"] for a in shown(opened)})
        self.assertEqual(apply_command(opened, UseAttack(0, 0, uid)).turn_number, 8)

    def test_same_view_for_every_hidden_card(self):
        """相手・観戦者の観測は、うらのカードによらない。"""
        views = [[observe(board(hidden)[0], viewer) for viewer in (1, None)] for hidden in (GASTLY, H.CHANSEY, H.SWITCH)]
        self.assertEqual(views[0], views[1])
        self.assertEqual(views[0], views[2])

    def test_effects_that_choose_a_held_attack_still_stop(self):
        """相手が「持っているワザ」から選ぶときは、うらのカードのワザも持つかが決まらないので、今までどおり FD1 で止める。"""
        state, _ = board(GASTLY)
        with self.assertRaises(HiddenPropertyRead):
            E.held_attack_keys(state, state.players[0].active)
        clear, _ = board(GASTLY)
        clear = apply_command(clear, RevealFaceDown(0, clear.players[0].bench[-1].pokemon_id))
        self.assertTrue(E.held_attack_keys(clear, clear.players[0].active)[0])

    def test_no_effect_without_the_link(self):
        """［サイコリンク］のないポケモンでは、うらのカードを指しても今までどおり「そのワザはない」。"""
        state, uid = board(GASTLY)
        chansey = state.players[1].active
        self.assertIsNone(E.link_hidden_supplier(state, 1, chansey))
        self.assertIsNone(E.link_hidden_supplier(state, 0, state.players[0].bench[0]))
        self.assertGreaterEqual(position(state.log, kind="secret_plan_placed"), 0)


if __name__ == "__main__":
    unittest.main()
