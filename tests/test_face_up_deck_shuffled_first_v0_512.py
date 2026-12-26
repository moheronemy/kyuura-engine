"""v0.512（docs/face-up-deck-shuffled-first-v0.512.md）: フラッシュでおもてになった山札を、同じ操作の中で切ってから引いたカードは、おもてのカードではない（切る前にうらにもどす。
CR-FLASH-PROCEDURE）。使えるはずの操作を FU3 で断らず、引いたカードを相手に公開しない。"""

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, check_invariants, visible_log
from kyuura_engine import conventions as C
from tests import helpers as H
from tests.log_audit import observation_problems, s2a_problems

TR149 = ("CS-KYUURA-PLAY-TR149", 1)
FLASH, ELM, BILL = "ES2-035", "neo1-078", "PMCG1-074"
CHANSEY, FIRE, WATER = "PMCG1-068", "PMCG1-098", "PMCG1-099"


def flashed(card, key, seed=3):
    """プレイヤー 0 がフラッシュを使い、両方の山札の上の 5 枚がおもてになった盤面。手札に ``card`` がある。"""
    side = {"active": {"card": CHANSEY}, "deck": [FIRE] * 9, "prizes": [WATER] * 3}
    state = H.build_test_state([{**side, "hand": [FLASH, card]}, {**side, "hand": [WATER] * 4}], turn_number=7, seed=seed)
    if key != C.DEFAULT_SET:
        state.conventions = C.registered_identity(key)
    state = play(state, FLASH)
    while state.decision is not None:
        d = state.decision
        state = H.apply_kernel(state, ResolveDecision(d.player, d.id, tuple(d.options[:d.min_choices])))
    return state


def play(state, card):
    return H.apply_kernel(state, PlayTrainer(0, H.uids(state, 0, "hand", card)[0]))


class ShuffledFirstTest(unittest.TestCase):
    def test_cards_drawn_after_the_shuffle_are_not_shown(self):
        for key in (C.DEFAULT_SET, TR149):
            for seed in (3, 4):
                with self.subTest(set=key[0], seed=seed):
                    before = flashed(ELM, key, seed)
                    done = play(before, ELM)
                    new = done.log[len(before.log):]
                    kinds = [e["kind"] for e in new]
                    self.assertIn("shuffle", kinds)
                    self.assertFalse({"face_up_deck_taken", "convention_applied"} & set(kinds))
                    drawn = next(e for e in new if e["kind"] == "draw")["cards"]
                    # 山札の上の 5 枚（おもてだったカード）が、引いたカードの中にある場面であること
                    self.assertTrue(set(drawn) & set(before.face_up_deck))
                    seen = [e for e in visible_log(done, 1)[len(before.log):] if e["kind"] == "draw"]
                    self.assertFalse(any(uid in e.get("cards", ()) for e in seen for uid in drawn))
                    self.assertEqual((check_invariants(done), observation_problems(done), s2a_problems(done)), ([], [], []))

    def test_the_other_deck_stays_face_up(self):
        done = play(flashed(ELM, TR149), ELM)
        self.assertEqual({done.cards[u].owner for u in done.face_up_deck}, {1})

    def test_cards_drawn_without_a_shuffle_are_still_shown(self):
        """切らずに 2 枚引けば、今までどおり、2 枚目を公開する（TR43）。"""
        before = flashed(BILL, TR149)
        done = play(before, BILL)
        taken = [e for e in done.log[len(before.log):] if e["kind"] == "face_up_deck_taken"]
        self.assertEqual([e["cards"] for e in taken], [(before.players[0].deck[1],)])


if __name__ == "__main__":
    unittest.main()
