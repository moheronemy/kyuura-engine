"""v0.413（docs/play-convention-tr108-v0.413.md）: 「場に出てから、1回しか使えない」ワザを写して使え、写したポケモンも場に出てから 1 回だけ使える（VA1）プレイ用の続行規約
PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD@1（開発用の集合 CS-KYUURA-PLAY-TR108@1。v0.381 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.effects import available_attacks
from tests import helpers as H
from tests import test_play_convention_tr87_v0_381 as T87
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

COPY, MIRROR, VA1 = "UNSUPPORTED_COPIED_ATTACK", "UNSUPPORTED_MIRROR_MOVE_ATTACK", "UNRESOLVED_VIRTUAL_ONCE_ATTACK"
W, HD, TL = H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS
FARFETCHD, LEEK = "PMCG1-063", "PMCG1-063#0"  # カモネギ（0: ネギでたたく・1: ナベでたたく）


def clefairy(key, opponent=FARFETCHD, **more):
    """プレイヤー 0 のピッピが「ゆびをふる」を使い、相手のワザを選ぶ決定を待つ状態。"""
    state = H.build_test_state([{"active": {"card": H.CLEFAIRY, "energy": [W, W, W]}, "bench": [H.RATTATA]}, {"active": {"card": opponent, "energy": [W], **more}, "bench": [H.CHANSEY]}],
                               current_player=0, turn_number=7)
    return apply_command(under(state, key), UseAttack(0, 1))


def ditto(key):
    """カモネギの姿のメタモン。"""
    state = H.build_test_state([{"active": {"card": H.DITTO, "energy": [W, W, W]}, "bench": [H.RATTATA]}, {"active": FARFETCHD, "bench": [H.CHANSEY]}], current_player=0, turn_number=7)
    return under(state, key)


def leek(state):
    option = next(o for o in available_attacks(state, state.players[0].active) if (o.card_id, o.attack_index) == (FARFETCHD, 0))
    return UseAttack(0, 0, option.card)


def choose(state, index, *coins):
    return apply_command(H.with_coin_results(state, *coins) if coins else state, ResolveDecision(0, state.decision.id, (index,)))


def damages(state):
    return [e["amount"] for e in state.log if e["kind"] == "damage"]


class CopiedOnceAttackTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 108, "0.413.0", "PC-COPIED-EFFECTS-AND-ONCE-ATTACKS-HELD", (COPY, MIRROR, VA1), T87.CopiedNextTurnDamageTest.CONV
    PATHS = (*T87.CopiedNextTurnDamageTest.PATHS, "copied_once_attack")
    DOC, SHEET, CARDS = "play-convention-tr108-v0.413", "play-stop-decision-sheet-v0.410.md", (FARFETCHD, "PMCG6-018", "PMCG6-037")

    def stops(self):
        sample = clefairy(tr(107))
        return [("copy", clefairy, ResolveDecision(0, sample.decision.id, (0,)), COPY), ("ditto", ditto, leek(ditto(tr(107))), VA1)]

    def test_copied_attack_works_once(self):
        for coin, dealt in ((HD, [30]), (TL, [])):
            with self.subTest(coin=coin):
                start = clefairy(tr(108))
                pid = start.players[0].active.pokemon_id
                done = choose(start, 0, coin)
                self.assertEqual([x for x in damages(done) if x], dealt)
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["copied"], record["element"]), (0, f"{H.CLEFAIRY}#1", pid, LEEK, "copied_once_attack"))
                self.assertEqual(done.players[0].active.attacks_used_once, ())
                self.audited(done)
                second = apply_command(apply_command(done, EndTurn(1)), UseAttack(0, 1))
                self.assertEqual(second.decision.options, (1,))  # 「うら」でも使ったことになる。「ナベでたたく」は選べる
                self.audited(choose(second, 1))

    def test_the_originals_use_does_not_matter(self):
        state = H.build_test_state([{"active": {"card": FARFETCHD, "energy": [W]}, "bench": [H.RATTATA]}, {"active": {"card": H.CLEFAIRY, "energy": [W, W, W]}, "bench": [H.CHANSEY]}],
                                   current_player=0, turn_number=7)
        used = apply_command(H.with_coin_results(under(state, tr(108)), TL), UseAttack(0, 0))
        self.assertEqual(records(used, self.CONV), [])
        waiting = apply_command(used, UseAttack(1, 1))
        done = apply_command(H.with_coin_results(waiting, HD), ResolveDecision(1, waiting.decision.id, (0,)))
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)

    def test_transformed_ditto_uses_it_once(self):
        start = ditto(tr(108))
        done = apply_command(H.with_coin_results(start, HD), leek(start))
        (record,) = records(done, self.CONV)
        self.assertEqual((record["source"], record["copied"], record["pokemon_id"]), (LEEK, LEEK, start.players[0].active.pokemon_id))
        self.assertEqual([x for x in damages(done) if x], [30])
        self.audited(done)
        later = apply_command(done, EndTurn(1))
        with self.assertRaises(IllegalActionError) as caught:
            apply_command(later, leek(later))
        self.assertEqual(caught.exception.code, "ATTACK_ALREADY_USED")

    def test_other_cards_and_versions(self):
        """ひっさつばり・りゅうのきおく・ほかの版の「ネギでたたく」も同じ。数えるのは同じ版のカードのワザごと。"""
        for card in ("PMCG6-018", "PMCG6-037", "PR1-033"):
            with self.subTest(card=card):
                state = clefairy(tr(108), card, **({"evolved_from": ["PMCG6-001", "PMCG6-011"]} if card == "PMCG6-018" else {}))
                attacks = state.definitions[card].attacks
                index = next(i for i, a in enumerate(attacks) if "1回しか使えない" in (a.text_ja or ""))
                done = choose(state, index, TL)
                self.assertEqual([e["copied"] for e in records(done, self.CONV)], [f"{card}#{index}"])
                self.audited(done)
                later = apply_command(done, EndTurn(1))
                if len(attacks) > 1:
                    self.assertNotIn(index, apply_command(later, UseAttack(0, 1)).decision.options)

    def test_mirror_move(self):
        """ピジョンの「オウムがえし」: 受けた「ネギでたたく」を 1 回だけ出せる。"""
        state = H.build_test_state([{"active": {"card": H.PIDGEOTTO, "evolved_from": H.PIDGEY, "energy": [W, W, W]}, "bench": [H.CHANSEY]}, {"active": {"card": FARFETCHD, "energy": [W]}, "bench": [H.CHANSEY]}],
                                   current_player=1, turn_number=8)
        hit = {n: apply_command(H.with_coin_results(under(state, tr(n)), HD), UseAttack(1, 0)) for n in (107, 108)}
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(hit[107], UseAttack(0, 1))
        self.assertEqual(caught.exception.code, MIRROR)
        done = apply_command(H.with_coin_results(hit[108], HD), UseAttack(0, 1))
        (record,) = records(done, self.CONV)
        self.assertEqual((record["source"], record["copied"]), (f"{H.PIDGEOTTO}#1", LEEK))
        self.audited(done)

    def test_own_attack_and_earlier_scenes_are_the_same(self):
        logs = []
        for n in (107, 108):
            state = H.build_test_state([{"active": {"card": FARFETCHD, "energy": [W]}, "bench": [H.RATTATA]}, {"active": H.CHANSEY, "bench": [H.CHANSEY]}], current_player=0, turn_number=7)
            logs.append([dict(e) for e in apply_command(H.with_coin_results(under(state, tr(n)), HD), UseAttack(0, 0)).log])
        self.assertEqual(*logs)
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        done = [T87.again(T87.choose(T87.waiting(tr(n)), 0), 1) for n in (107, 108)]
        self.assertEqual(name(done[0]), name(done[1]))
        self.assertTrue(records(done[1], self.CONV))
        self.assertEqual(s2a_problems(done[1]), [])

    def test_an_attack_that_may_lock_another_attack_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            T87.choose(T87.waiting(tr(108), T87.MACHOP), 0, HD)
        self.assertEqual(caught.exception.code, COPY)

    def test_from_the_start(self):
        g = Game((deck({H.CLEFAIRY: 4}), deck({FARFETCHD: 4})), ((H.CLEFAIRY, W, W, W), (FARFETCHD, W)), conventions="CS-KYUURA-PLAY-TR108@1")
        g.place(0, H.CLEFAIRY).place(1, FARFETCHD).start()
        for _ in range(2):
            g.attach(0).end().end()
        g.attach(0)
        g.do(UseAttack(0, 1))
        g.state = choose(g.state, 0, TL)
        done = g.answer_all().end().do(UseAttack(0, 1)).state
        self.assertEqual(done.decision.options, (1,))
        done = g.answer_all().state
        self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        start = ditto(tr(108))
        at = lambda log: position(log, convention=self.CONV)
        for label, done in (("copy", choose(clefairy(tr(108)), 0, HD)), ("ditto", apply_command(H.with_coin_results(start, HD), leek(start)))):
            self.assertEqual(s2a_problems(done), [])
            for name, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(copied=f"{FARFETCHD}#1")),
                                 ("no_record", lambda log: log.pop(at(log))), ("twice", lambda log: log.extend(dict(e) for e in log[at(log) - 1:at(log) + 1]))):
                with self.subTest(label=label, name=name):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
