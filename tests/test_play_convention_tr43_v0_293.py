"""v0.293（docs/play-convention-tr43-v0.293.md）: フラッシュでおもてにした山札のカードを、いちばん上として見えないまま手札へ移す処理（上から 2 枚以上をまとめて引く・
取る、山札の途中から取る）では、移すおもてのカードを相手にも見えるものとして進める（FU3）プレイ用の続行規約 PC-FACE-UP-DECK-TAKE-SHOWN@1（開発用の集合
CS-KYUURA-PLAY-TR43@1）。

利用者の決定（2026-12-21。決定用の一覧 docs/play-stop-decision-sheet-v0.280.md の F11 の案 A）。明示的に選んだ TR43 の集合だけで有効。プレイ用の取り決めで、公式の裁定ではない
（FU3 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも v0.126・v0.135 のテストの盤面。フラッシュで両方の山札の上から 5 枚をおもてにする。規約集合はフラッシュのあとに置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR42）は今のまま止まる（マサキでまとめて引く・パソコン通信で山札の途中から取る・クイズの使う前の確かめ）
- TR43: 3 つの経路で、規約の記録と face_up_deck_taken（コマンドの終わり。全員に公開）
- 境界: いちばん上だけを引く・取るのは記録なし（TR42 と同じログ）。FU2・FU4・FU5 は TR43 でも止まる
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・決定を待つあいだの保存と復元・対戦の入口・文書
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import CheckFaceUpDeckCard, PlayTrainer, ResolveDecision, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import faceup as FU
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import observe, visible_log
from tests import test_flash_faceup_deck_v0_126 as T126
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr42_v0_292 as T42
from tests import test_quiz_answer_rejection_v0_135 as T135
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR43, TR42 = ("CS-KYUURA-PLAY-TR43", 1), ("CS-KYUURA-PLAY-TR42", 1)
CONV_ID = "PC-FACE-UP-DECK-TAKE-SHOWN"
FU3 = FU.FACE_UP_DECK_HIDDEN_TAKE_CODE
SCENES = (f"{FU3}#draw", f"{FU3}#decision-halt", f"{FU3}#quiz-precheck")
STRICT_SETS = (C.DEFAULT_SET, TR42)
EXISTING_SET_DIGESTS = {**T42.EXISTING_SET_DIGESTS, TR42: "sha256:bde7b2fcfc34d5c6b05ed60291a4c792062036b362af59f629aad6a3c548784d"}
under, snap, audited = T11.under, T11.snap, T11.audited
FIELDS = ["player", "cards"]
card_in_hand = T126.card_in_hand


def bill(key):
    """プレイヤー 0 の番。フラッシュのあと（自分の山札の上から 5 枚がおもて）、手札にマサキ（2 枚引く）。"""
    return under(T126.play_flash(T126.board(hand=(T126.FLASH, T126.BILL))), key)


def search(key):
    """プレイヤー 0 の番。フラッシュのあと、パソコン通信で手札 2 枚をすてた（山札から 1 枚を選ぶ決定を待つ）。"""
    state = under(T126.play_flash(T126.board(hand=(T126.FLASH, T126.COMPUTER_SEARCH, T126.BILL, T126.OAK))), key)
    state = apply_command(state, PlayTrainer(0, card_in_hand(state, T126.COMPUTER_SEARCH)))
    d = state.decision
    return apply_command(state, ResolveDecision(0, d.id, tuple(uid for uid in d.options if state.cards[uid].card_id in (T126.BILL, T126.OAK))))


def quiz(key):
    """プレイヤー 0 の番。フラッシュのあと（両方の山札の上から 5 枚がおもて）、手札にカツラのクイズ その2。"""
    return under(T135.legal_marks(T135.QUIZ2, T135.HITMONCHAN_P, "both"), key)


def hidden_of(state, player=0):
    """いちばん上より下のおもてのカード（山札の上からの順）。"""
    return [uid for uid in state.players[player].deck[1:] if uid in state.face_up_deck]


def run_bill(key):
    state = bill(key)
    return apply_command(state, PlayTrainer(0, card_in_hand(state, T126.BILL)))


def run_search(key, pick=None):
    state = search(key)
    choice = hidden_of(state)[0] if pick is None else pick(state)
    return apply_command(state, ResolveDecision(0, state.decision.id, (choice,)))


def run_quiz(key):
    state = quiz(key)
    for step in T135.quiz_steps(T135.QUIZ2):
        state = apply_command(state, step(state))
    return state


def records(done):
    return [e for e in done.log if e["kind"] == "convention_applied" and e["convention"] == CONV_ID]


class RegistrationTest(unittest.TestCase):
    def test_tr43_set_members_and_digests(self):
        spec = C.SETS[TR43]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        self.assertEqual(len(C.SETS[TR42].members), 61)
        self.assertEqual(spec.members, C.SETS[TR42].members + ((CONV_ID, 1),))
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR43])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, SCENES)
        self.assertEqual(set(convention.scenes), set(C.scenes_for_code(FU3)))
        self.assertEqual(convention.content["record"], FIELDS)
        self.assertIn("2026-12-21", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if set(SCENES) & set(c.scenes)], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr43(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            for case in ("draw", "decision-halt", "quiz-precheck"):
                self.assertIsNone(C.continuation_for(bill(key), FU3, case), (key, case))
        for case in ("draw", "decision-halt", "quiz-precheck"):
            found = C.continuation_for(bill(TR43), FU3, case)
            self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), f"{FU3}#{case}", FU3))
        self.assertIsNone(C.continuation_for(bill(TR43), FU3))  # 事例を渡さなければ決めない（事例が 3 つ）

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def assert_stops(self, state, command):
        before = T126.fingerprint(state)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, command)
        self.assertEqual(caught.exception.code, FU3)
        self.assertEqual(T126.fingerprint(state), before)

    def test_multi_draw_stops(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                state = bill(key)
                self.assert_stops(state, PlayTrainer(0, card_in_hand(state, T126.BILL)))

    def test_middle_take_stops(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                state = search(key)
                self.assert_stops(state, ResolveDecision(0, state.decision.id, (hidden_of(state)[0],)))

    def test_quiz_stops_before_use(self):
        for key in STRICT_SETS:
            with self.subTest(key=key):
                state = quiz(key)
                self.assert_stops(state, PlayTrainer(0, card_in_hand(state, T135.QUIZ2, 0)))


class AppliesTest(unittest.TestCase):
    def check_shown(self, state, done, player, cards, scene):
        [record] = records(done)
        self.assertEqual({k: record[k] for k in FIELDS}, {"player": player, "cards": tuple(cards)})
        self.assertEqual((record["scene"], record["code"]), (scene, FU3))
        i = next(i for i, e in enumerate(done.log) if e == record)
        self.assertEqual(dict(done.log[i + 1]), {"kind": "face_up_deck_taken", "turn": record["turn"], "player": player, "cards": tuple(cards),
                                                 "card_ids": tuple(done.cards[uid].card_id for uid in cards)})
        for uid in cards:
            self.assertIn(uid, done.players[player].hand)
            self.assertNotIn(uid, done.face_up_deck)
        self.assertEqual(FU.prefix_problems(done), [])
        audited(self, done)

    def test_multi_draw_shows_the_hidden_face_up_card(self):
        state = bill(TR43)
        top, second = state.players[0].deck[:2]
        done = run_bill(TR43)
        self.assertEqual([e for e in done.log[len(state.log):] if e["kind"] == "draw"][0]["cards"], (top, second))
        self.check_shown(state, done, 0, (second,), f"{FU3}#draw")  # いちばん上（見えていた）は書かない
        self.assertEqual(done.log[-1]["kind"], "face_up_deck_top")  # 新しいいちばん上の公開は、記録のあと（今までと同じログ）

    def test_middle_take_shows_the_chosen_card(self):
        state = search(TR43)
        chosen = hidden_of(state)[1]
        done = run_search(TR43, lambda s: chosen)
        self.check_shown(state, done, 0, (chosen,), f"{FU3}#decision-halt")
        shuffle = [e for e in done.log[len(state.log):] if e["kind"] == "shuffle"][-1]
        self.assertEqual(shuffle["face_up_cleared"], 4)  # 取ったカードを除いた印を、切る前に消す（今までと同じ）
        self.assertEqual(FU.face_up_in_deck(done, 0), ())

    def test_quiz_draw_goes_through(self):
        state = quiz(TR43)
        done = run_quiz(TR43)
        drawer = next(e["player"] for e in done.log[len(state.log):] if e["kind"] == "draw")
        drawn = next(e["cards"] for e in done.log[len(state.log):] if e["kind"] == "draw")
        hidden = tuple(uid for uid in drawn[1:] if uid in state.face_up_deck)
        self.assertTrue(hidden)
        self.check_shown(state, done, drawer, hidden, f"{FU3}#draw")  # 使う前の確かめ（quiz-precheck）は記録を書かず、引いたときに書く


class BoundaryTest(unittest.TestCase):
    def test_taking_the_visible_top_is_unchanged(self):
        """いちばん上（見えている）を取る・いちばん上だけがおもての山札から引くのは、今までどおり（記録なし。TR42 と同じログ）。"""
        for run in (lambda key: run_search(key, lambda s: s.players[0].deck[0]), self.top_only_bill):
            logs = []
            for key in (TR43, TR42):
                done = run(key)
                logs.append([dict(e) for e in done.log])
            self.assertEqual(logs[0], logs[1])
            self.assertFalse([e for e in logs[0] if e["kind"] in ("convention_applied", "face_up_deck_taken")])

    @staticmethod
    def top_only_bill(key):
        state = bill(key)
        state.face_up_deck = tuple(uid for uid in state.face_up_deck if uid not in state.players[0].deck[1:])  # いちばん上だけがおもての盤面（テスト用。v0.126 と同じ）
        return apply_command(state, PlayTrainer(0, card_in_hand(state, T126.BILL)))

    def test_other_face_up_stops_remain(self):
        """FU2（確かめる要求）・FU4（上に置く）・FU5（見てもどす）は、TR43 でも止まる。"""
        state = bill(TR43)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, CheckFaceUpDeckCard(0, 1, 2))
        self.assertEqual(caught.exception.code, T126.CODES["FU2"])
        state = under(T126.play_flash(T126.board(hand=(T126.FLASH, T126.RETRIEVER), discard0=(T126.RATICATE_C,))), TR43)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, PlayTrainer(0, card_in_hand(state, T126.RETRIEVER)))
        self.assertEqual(caught.exception.code, T126.CODES["FU4"])
        state = under(T126.play_flash(T126.board(hand=(T126.FLASH, T126.POKEDEX))), TR43)
        state = apply_command(state, PlayTrainer(0, card_in_hand(state, T126.POKEDEX)))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, ResolveDecision(0, state.decision.id, (max(state.decision.options),)))
        self.assertEqual(caught.exception.code, T126.CODES["FU5"])


class VisibilityTest(unittest.TestCase):
    def test_record_and_shown_cards_are_public_and_the_same_for_everyone(self):
        done = run_search(TR43)
        seen = [[dict(e) for e in visible_log(done, viewer) if e["kind"] in ("convention_applied", "face_up_deck_taken")] for viewer in (0, 1, None)]
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[0], seen[2])
        self.assertEqual([e["kind"] for e in seen[0]], ["convention_applied", "face_up_deck_taken"])
        self.assertEqual(set(seen[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, set(FIELDS))

    def test_hidden_positions_do_not_leak_before_the_take(self):
        """取る前の観測（相手・観戦者）は、TR42 と同じ（規約集合のほかは、いちばん上より下のおもてのカードを見せない）。"""
        views = []
        for key in (TR43, TR42):
            state = search(key)
            views.append([json.dumps(observe(state, viewer)["players"][0]["deck"], sort_keys=True) for viewer in (1, None)])
        self.assertEqual(views[0], views[1])


class SnapshotTest(unittest.TestCase):
    def test_restore_while_the_search_decision_waits(self):
        state = search(TR43)
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state)))
        self.assertEqual(report.status, "restored")
        self.assertEqual(report.state.conventions, C.registered_identity(TR43))
        self.assertEqual(report.state.face_up_deck, state.face_up_deck)
        choice = hidden_of(state)[0]
        self.assertEqual(snap(apply_command(report.state.clone(), ResolveDecision(0, state.decision.id, (choice,)))),
                         snap(apply_command(state.clone(), ResolveDecision(0, state.decision.id, (choice,)))))


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr43(self):
        state = bill(TR43)
        game = A.HostedGame(state.clone())
        self.assertEqual(game.submit(PlayTrainer(0, card_in_hand(state, T126.BILL)), submitter=0).outcome, D.ACCEPTED)
        state = bill(C.DEFAULT_SET)
        game = A.HostedGame(state.clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(PlayTrainer(0, card_in_hand(state, T126.BILL)), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)


class AuditTest(unittest.TestCase):
    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied" and e["convention"] == CONV_ID)
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        for label, done in (("draw", run_bill(TR43)), ("middle", run_search(TR43)), ("quiz", run_quiz(TR43))):
            self.assertEqual(s2a_problems(done), [], label)
            for name, change in (("extra_field", lambda log, i: log[i].update(pokemon_id=1)), ("missing_cards", lambda log, i: log[i].pop("cards")),
                                 ("bad_player", lambda log, i: log[i].update(player=2)),
                                 ("other_player", lambda log, i: log[i].update(player=1 - log[i]["player"])),
                                 ("no_cards", lambda log, i: log[i].update(cards=())), ("other_card", lambda log, i: log[i].update(cards=(log[i]["cards"][0] + 1,))),
                                 ("twice_card", lambda log, i: log[i].update(cards=log[i]["cards"] * 2)),
                                 ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_SHIFT_COLOR_DURATION", code="UNRESOLVED_SHIFT_COLOR_DURATION")),
                                 ("wrong_version", lambda log, i: log[i].update(version=2)),
                                 ("missing", lambda log, i: log.pop(i)),
                                 ("moved_after", lambda log, i: log.insert(i + 1, log.pop(i))),
                                 ("twice", lambda log, i: log.insert(i, dict(log[i]))),
                                 ("not_shown", lambda log, i: log.pop(i + 1)),
                                 ("shown_other_id", lambda log, i: log[i + 1].update(card_ids=("PMCG1-001",) * len(log[i + 1]["card_ids"]))),
                                 ("shown_extra_field", lambda log, i: log[i + 1].update(position=1)),
                                 ("both_missing", lambda log, i: (log.pop(i + 1), log.pop(i)))):
                with self.subTest(label=label, name=name):
                    self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_visible_top_cannot_be_recorded(self):
        """いちばん上として見えていたカード（取った・引いた）は、記録に書けない。"""
        for done, take in ((run_search(TR43, lambda s: s.players[0].deck[0]), "search_deck"),):
            uid = next(e["card"] for e in done.log if e["kind"] == take)
            bad = done.clone()
            log = [dict(e) for e in bad.log]
            log += [{"kind": "convention_applied", "turn": log[-1]["turn"], "convention": CONV_ID, "version": 1, "scene": SCENES[1], "code": FU3, "player": 0, "cards": (uid,)},
                    {"kind": "face_up_deck_taken", "turn": log[-1]["turn"], "player": 0, "cards": (uid,), "card_ids": (done.cards[uid].card_id,)}]
            bad.log = type(bad.log)(log)
            self.assertNotEqual(s2a_problems(bad), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = run_bill(TR43)
        done.conventions = C.registered_identity(TR42)
        self.assertNotEqual(s2a_problems(done), [])


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr43-v0.293.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr43-v0.293.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR43[0], 1, C.PINNED_SET_DIGESTS[TR43], len(C.SETS[TR43].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR43@1", FU3, data["convention"]["digest"], data["set"]["digest"], "2026-12-21", "公式の裁定でも", "face_up_deck_taken"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.280.md"):
            self.assertIn("play-convention-tr43-v0.293.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
