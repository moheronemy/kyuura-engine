"""v0.563（docs/fake-oaks-invention-face-up-v0.563.md）: 「にせオーキドの発明」は、相手の山札を切ってからサイドを置く。切る前におもてのカードはうらにもどす（CR-FLASH-PROCEDURE）
ので、フラッシュでおもてになった山札でも、断らずにうらのまま置く。"""

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, check_invariants, visible_log
from kyuura_engine import conventions as C
from kyuura_engine import faceup
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems, serialization_problems
from tests.test_face_up_deck_shuffled_first_v0_512 import flashed

INVENTION = "neo4-111"
SETS = (C.DEFAULT_SET, ("CS-KYUURA-PLAY-TR161", 1))


def asked(key, seed):
    """両方の山札の上の 5 枚がおもてのとき、「にせオーキドの発明」を使い、置きなおすかを聞かれたところ。"""
    before = flashed(INVENTION, key, seed)
    state = H.apply_kernel(before, PlayTrainer(0, H.uids(before, 0, "hand", INVENTION)[0]))
    return SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state


class FakeOaksInventionTest(unittest.TestCase):
    def test_prizes_are_dealt_face_down_after_the_shuffle(self):
        moved = 0
        for key in SETS:
            for seed in range(8):
                with self.subTest(set=key[0], seed=seed):
                    state = asked(key, seed)
                    marked = set(state.players[1].deck) & set(state.face_up_deck)
                    self.assertEqual(len(marked), 5)
                    done = H.apply_kernel(state, ResolveDecision(0, state.decision.id, (1,)))
                    new = done.log[len(state.log):]
                    self.assertEqual([e["kind"] for e in new][:4], ["request_answered", "prizes_to_deck", "shuffle", "deck_top_to_prizes"])
                    self.assertEqual(new[2]["face_up_cleared"], 5)
                    moved += bool(marked & set(done.players[1].prizes))
                    # 相手の山札にもサイドにも、おもてのカードはない。自分の山札はおもてのまま
                    self.assertEqual({done.cards[u].owner for u in done.face_up_deck}, {0})
                    self.assertEqual((len(done.players[1].prizes), done.decision), (3, None))
                    for viewer in (0, 1):  # 置いたカードは、どちらにも見せない
                        dealt = [e for e in visible_log(done, viewer) if e["kind"] == "deck_top_to_prizes"]
                        self.assertEqual([(e["count"], "cards" in e) for e in dealt], [(3, False)])
                    self.assertEqual((check_invariants(done), observation_problems(done), serialization_problems(done), s2a_problems(done)), ([], [], [], []))
        self.assertTrue(moved)  # おもてだったカードがサイドになった場面があること

    def test_keeping_the_prizes_leaves_the_deck_face_up(self):
        state = asked(SETS[1], 1)
        done = H.apply_kernel(state, ResolveDecision(0, state.decision.id, ()))
        self.assertEqual((done.face_up_deck, done.players[1].prizes), (state.face_up_deck, state.players[1].prizes))

    def test_dealing_without_a_shuffle_is_still_stopped(self):
        """切った記録がなければ、サイドへ移ったおもてのカードは、今までどおり FU6 で止める。"""
        before = asked(SETS[1], 1)
        after = before.clone()
        side = after.players[1]
        card = side.deck.pop(0)
        side.prizes.append(card)
        self.assertIn(card, before.face_up_deck)
        for shuffled, want in ((False, faceup.FACE_UP_DECK_MOVE_CODE), (True, None)):
            with self.subTest(shuffled=shuffled):
                state = after.clone()
                if shuffled:
                    state.add_event("shuffle", player=1)
                state.add_event("deck_top_to_prizes", player=1, count=1, trainer_card=0)
                found = faceup.command_problem(before, state)
                self.assertEqual(found and found[0], want)


if __name__ == "__main__":
    unittest.main()
