"""v0.386（docs/play-convention-tr92-v0.386.md）: おもてのカードがある山札の上に置くカードは、うらにする（FU4）プレイ用の続行規約 PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK@1
（開発用の集合 CS-KYUURA-PLAY-TR92@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K14 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import faceup, legal_actions
from kyuura_engine.engine import check_invariants
from kyuura_engine.observation import observe
from tests import helpers as H
from tests import test_flash_faceup_deck_v0_126 as T126
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

FU4, HD, W, F = "UNRESOLVED_FACE_UP_DECK_PLACE_TOP", H.CoinSide.HEADS, H.WATER, H.FIRE
FLASH, RETRIEVER, POKEDEX = T126.FLASH, T126.RETRIEVER, T126.POKEDEX
MANKEY = "PMCG6-056"  # カツラのマンキー（1: わるいいたずら）


def flashed(key, *, flash=True, hand=(RETRIEVER, W, W)):
    """プレイヤー 0 が「フラッシュ」を使ったあと。どちらのトラッシュにもカードがある（プレイヤー 0 は進化カード）。"""
    ordinary = [H.RATTATA, H.CHANSEY, W, F, H.GRASS, H.PSYCHIC] * 2
    state = H.build_test_state([{"active": {"card": MANKEY, "energy": [F]}, "bench": [H.RATTATA], "hand": [FLASH, *hand], "deck": ordinary, "discard": [T126.RATICATE_C]},
                                {"active": H.CHANSEY, "bench": [H.RATTATA], "deck": ordinary, "discard": [H.CHANSEY, W]}], current_player=0, turn_number=7)
    state = under(state, key)
    return T126.play_flash(state) if flash else state


def mischief(state, side=HD):
    state = apply_command(H.with_coin_results(state, side), UseAttack(0, 0))
    return state if state.decision is None else apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))


class PlacedFaceDownTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 92, "0.386.0", "PC-CARD-PLACED-FACE-DOWN-ON-FACE-UP-DECK", (FU4,)
    DOC, SHEET, CARDS = "play-convention-tr92-v0.386", "play-stop-decision-sheet-v0.370.md", (MANKEY, FLASH)

    def stops(self):
        retriever = T126.card_in_hand(flashed(tr(91)), RETRIEVER)
        return [("mischief", flashed, UseAttack(0, 0), FU4), ("retriever", flashed, PlayTrainer(0, retriever), FU4)]

    def test_mischief_covers_the_face_up_cards_until_the_card_is_drawn(self):
        state = flashed(tr(92))
        marks = faceup.face_up_in_deck(state, 1)
        placed = state.players[1].discard[0]
        done = mischief(state)  # のせたあと番が終わり、プレイヤー 1 が番の最初にのせたカードを引く
        at = position(done.log, convention=self.CONV)
        self.assertEqual([done.log[at][k] for k in ("player", "available")], [1, 5])
        self.assertEqual((done.log[at + 1]["kind"], done.log[at + 1]["card"]), ("put_discard_on_deck_top", placed))
        self.assertIn(placed, done.players[1].hand)
        self.assertEqual((faceup.face_up_in_deck(done, 1), faceup.visible_top(done, 1)), (marks, marks[0]))  # 引いたので、下のおもてのカードがまた見える
        self.assertEqual(records(done, "PC-FACE-UP-DECK-TAKE-SHOWN"), [])
        self.audited(done)

    def retrieved(self, hand=(RETRIEVER, W, W)):
        """プレイヤー 0 が自分の山札の上に、トラッシュのカードを置いたあと（番は続く）。"""
        state = flashed(tr(92), hand=hand)
        state = apply_command(state, PlayTrainer(0, T126.card_in_hand(state, RETRIEVER)))
        while state.decision is not None:
            state = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:max(1, state.decision.min_choices)]))
        return state

    def test_the_covered_deck_is_observed_and_audited(self):
        done = self.retrieved()
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual(check_invariants(done), [])
        for viewer in (0, 1, None):
            view = observe(done, viewer)["players"][0]["deck"]
            self.assertEqual((view["face_up_count"], view["face_up_top"]), (5, None))
            self.assertEqual([entry["position"] for entry in view["known_face_up"]] if viewer == 0 else view.get("known_face_up"), [1, 2, 3, 4, 5] if viewer == 0 else None)
        self.assertEqual(observation_problems(done), [])
        self.assertEqual((legal_actions._face_up_positions(done, 0), faceup.covered(done)), ([1, 2, 3, 4, 5], True))  # 候補に示す位置（置いた枚数と、おもての枚数から決まる）
        self.audited(done)

    def test_drawing_two_shows_the_covered_card(self):
        """うらのカードとおもてのカードをまとめて引くと、v0.293 の規約のとおり、見えなかったおもてのカードを公開する。"""
        state = self.retrieved(hand=(RETRIEVER, H.BILL, W, W))
        top = faceup.face_up_in_deck(state, 0)[0]
        done = apply_command(state, PlayTrainer(0, T126.card_in_hand(state, H.BILL)))
        self.assertEqual([tuple(e["cards"]) for e in records(done, "PC-FACE-UP-DECK-TAKE-SHOWN")], [(top,)])
        self.assertEqual(faceup.face_up_count(done, 0), 4)
        self.audited(done)

    def test_look_and_return_still_stops(self):
        state = flashed(tr(92), hand=(POKEDEX,))
        state = apply_command(state, PlayTrainer(0, T126.card_in_hand(state, POKEDEX)))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, ResolveDecision(0, state.decision.id, (state.decision.options[-1],)))
        self.assertEqual(caught.exception.code, T126.CODES["FU5"])

    def test_without_face_up_cards_is_unchanged(self):
        results = [mischief(flashed(tr(n), flash=False)) for n in (91, 92)]
        self.assertEqual(*[[dict(e) for e in done.log] for done in results])
        self.assertEqual(records(results[1], self.CONV), [])

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 「フラッシュ」のあと「わるいいたずら」でのせ、相手が引き、そのあとの番も続ける。マサキで 2 枚まとめて引く場面も入れる。"""
        g = Game((deck({MANKEY: 4, FLASH: 4, H.CHANSEY: 4, F: 12}), deck({H.CHANSEY: 4, H.BILL: 4, H.RATTATA: 4})), ((MANKEY, FLASH, H.CHANSEY, F), (H.CHANSEY, H.RATTATA, H.BILL, H.BILL)),
                 conventions="CS-KYUURA-PLAY-TR92@1")
        g.place(0, MANKEY, (H.CHANSEY,)).place(1, H.CHANSEY, (H.RATTATA,)).start().attach(0, F).end().trainer(1, H.BILL).end()
        g.trainer(0, FLASH)
        while g.state.decision is not None:
            g.answer(g.state.decision.options)
        g.state = mischief(g.state)
        self.assertEqual(len(records(g.state, self.CONV)), 1)
        g.trainer(1, H.BILL).end(2)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = mischief(flashed(tr(92)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_count", lambda log: log[at(log)].update(available=4)),
                              ("no_card", lambda log: log.pop(at(log) + 1)), ("no_record", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
