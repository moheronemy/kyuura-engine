"""v0.567（docs/play-convention-tr165-v0.567.md）: 「たたきつけろ!挑戦状」で選んだ、おもてになっている山札のカードは、うらにして置く（FU6）プレイ用の続行規約
PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN@1（開発用の集合 CS-KYUURA-PLAY-TR165@1）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE8 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, apply_command, visible_log
from kyuura_engine import conventions as C
from kyuura_engine import faceup
from kyuura_engine.observation import observe
from tests import helpers as H
from tests import test_flash_faceup_deck_v0_126 as T126
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

FU6, FLASH, CHALLENGE, W = "UNRESOLVED_FACE_UP_DECK_MOVE", T126.FLASH, "PMCG4-058", H.WATER
DECK = [H.RATTATA, H.CHANSEY, W, H.GROWLITHE, W, H.PONYTA, W, W]  # 上の 5 枚（0〜4）がおもてになる


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))


def challenged(key, deck=DECK, foe=DECK, flash=True):
    """プレイヤー 0 が「フラッシュ」のあとに「たたきつけろ!挑戦状」を使い、相手が受けたところ（プレイヤー 0 が選ぶ）。"""
    state = under(H.build_test_state([{"active": H.CHANSEY, "bench": [H.CHANSEY], "hand": [FLASH, CHALLENGE], "deck": deck}, {"active": H.CHANSEY, "bench": [H.CHANSEY], "deck": foe}],
                                     turn_number=7, current_player=0), key)
    state = T126.play_flash(state) if flash else state
    return answer(apply_command(state, PlayTrainer(0, T126.card_in_hand(state, CHALLENGE))), 1)


def picks(state, *cards):
    """今選べるもののうち、カード ``cards`` の uid。"""
    return tuple(next(u for u in state.decision.options if state.cards[u].card_id == card) for card in cards)


class BenchedFaceDownTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, PATHS = 165, "0.567.0", "PC-FACE-UP-DECK-CARD-BENCHED-FACE-DOWN", (FU6,), ("face_down_bench",)
    DOC, SHEET, CARDS = "play-convention-tr165-v0.567", "play-stop-decision-sheet-v0.562.md", (FLASH, CHALLENGE)

    def stops(self):
        asked = challenged(C.DEFAULT_SET)
        for cards in ((H.RATTATA,), (H.CHANSEY, H.PONYTA)):
            yield "-".join(cards), challenged, ResolveDecision(0, asked.decision.id, picks(asked, *cards)), FU6

    def test_both_players_choose(self):
        for mine in ((H.RATTATA,), (H.CHANSEY,), (H.RATTATA, H.CHANSEY, H.PONYTA), (H.PONYTA,)):
            for theirs in ((H.GROWLITHE,), (H.PONYTA,), ()):
                with self.subTest(mine=mine, theirs=theirs):
                    state = challenged(tr(165))
                    chosen, marked = picks(state, *mine), set(state.face_up_deck)
                    waiting = answer(state, *chosen)
                    self.audited(waiting)
                    gone = marked & set(chosen)
                    self.assertEqual([(r["player"], set(r) & {"card", "cards", "available"}) for r in records(waiting, self.CONV)], [(0, set())] if gone else [])
                    self.assertEqual((waiting.decision.player, waiting.set_aside[0].cards), (1, chosen))
                    for viewer in (1, None):  # 相手と観戦者には、枚数だけが見える
                        view = observe(waiting, viewer)["players"][0]["deck"]
                        self.assertEqual(view["face_up_count"], 5 - len(gone))
                        self.assertNotIn("known_face_up", view)
                        benched = next(e for e in visible_log(waiting, viewer) if e["kind"] == "face_down_bench")
                        self.assertNotIn("cards", benched)
                    if len(theirs) == 0:
                        done = answer(waiting)
                    else:
                        done = answer(waiting, *picks(waiting, *theirs))
                    self.audited(done)
                    self.assertIsNone(done.decision)
                    self.assertEqual([done.cards[p.card].card_id for p in done.players[0].bench], [H.CHANSEY, *mine])
                    self.assertEqual([done.cards[p.card].card_id for p in done.players[1].bench], [H.CHANSEY, *theirs])
                    self.assertEqual((done.face_up_deck, len(records(done, self.CONV))), ((), 1 if gone else 0))  # 山札を切ったので、うらにもどる

    def test_choosing_other_cards_is_the_same(self):
        logs = []
        for key in (tr(164), tr(165)):
            state = challenged(key)
            state = answer(state, *picks(state, H.PONYTA))
            logs.append([dict(e) for e in answer(state, *picks(state, H.RATTATA)).log])
        self.assertEqual(logs[0], logs[1])

    def test_nothing_changes_when_the_opponent_has_no_choice(self):
        """相手に選べるポケモンがなければ、同じ操作の中で場に出して切るので、今までも止まらない（記録もない）。"""
        logs = []
        for key in (C.DEFAULT_SET, tr(165)):
            state = challenged(key, foe=[W] * 8)
            done = answer(state, *picks(state, H.RATTATA))
            self.assertIsNone(done.decision)
            logs.append([dict(e) for e in done.log])
        self.assertEqual(logs[0], logs[1])

    def test_the_next_face_up_card_is_shown(self):
        state = challenged(tr(165))
        self.assertEqual(faceup.visible_top(state, 0), state.players[0].deck[0])
        done = answer(state, *picks(state, H.RATTATA))
        self.assertEqual(done.cards[faceup.visible_top(done, 0)].card_id, H.CHANSEY)
        self.assertEqual([(e["card_id"], e["face_up_count"]) for e in done.log if e["kind"] == "face_up_deck_top"], [(H.CHANSEY, 4)])

    def test_audit_finds_tampering(self):
        state = challenged(tr(165))
        done = answer(state, *picks(state, H.CHANSEY))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("removed", lambda log: log.pop(at(log))), ("moved", lambda log: log.insert(at(log) - 1, log.pop(at(log))))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
