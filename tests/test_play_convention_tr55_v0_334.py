"""v0.334（docs/play-convention-tr55-v0.334.md）: ［とうめい］で受けないと決まったあとの、「おもて」と「うら」で別の特殊状態にするコイン（クサイハナの「へんなこな」など）も、説明どおり
投げる（T19b）プレイ用の続行規約 PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED@1（開発用の集合 CS-KYUURA-PLAY-TR55@1。v0.270 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_play_convention_tr23_v0_270 as T23
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

T19B = T23.CODE
HAUNTER = "PMCG3-030"  # ゴースト（［とうめい］）
GLOOM, KOFFING = "neo1-008", H.KOFFING  # クサイハナ（0: へんなこな。「おもて」でこんらん・「うら」でねむり）・ドガース（0: くさいガス。どく・こんらん）
HD, TL = CoinSide.HEADS, CoinSide.TAILS


def board(key, card=GLOOM, sides=(HD, HD), active=HAUNTER, **extra):
    """相手の［とうめい］のコイン → ワザのコインの順に ``sides``。"""
    user = T61.mon(card, (H.GRASS, H.GRASS), **({"evolved_from": "PMCG2-002"} if card == GLOOM else {}))
    return under(H.with_coin_results(T61.table(user, opponent_active=T61.mon(active, **extra, **({"evolved_from": H.BASE_GASTLY} if active == HAUNTER else {}))), *sides), key)


class EitherSideCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 55, "0.334.0", "PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED", (T19B,), T23.CONV_ID
    PATHS, DOC = ("either_side_status_coin", "retreat_lock_element_coin", "whole_attack_status_coin"), "play-convention-tr55-v0.334"
    CARDS = (HAUNTER, GLOOM, KOFFING)

    def stops(self):
        return [("gloom", board, UseAttack(0, 0), T19B), ("koffing", lambda key: board(key, KOFFING), UseAttack(0, 0), T19B)]

    def test_the_coin_is_flipped_and_not_used(self):
        for card, element in ((GLOOM, "confusion"), (KOFFING, "poison")):
            for side in (HD, TL):
                with self.subTest(card=card, side=side):
                    state = board(tr(55), card, (HD, side))
                    done = apply_command(state, UseAttack(0, 0))
                    log = done.log[len(state.log):]
                    self.assertEqual([(e["source"], e["result"]) for e in log if e["kind"] == "coin_flip"][:2], [("power", "heads"), ("attack", side.value)])
                    self.assertNotIn("special_condition", [e["kind"] for e in log])
                    self.assertEqual(done.players[1].active.damage, 0)
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["target_owner"], record["element"]), (0, 1, element))
                    self.audited(done)

    def test_received_when_transparency_is_tails(self):
        """［とうめい］が「うら」なら受ける。「おもて」でこんらん・「うら」でねむり。規約の記録はない。"""
        for side, condition in ((HD, "confusion"), (TL, "sleep")):
            with self.subTest(side=side):
                state = board(tr(55), sides=(TL, side))
                done = apply_command(state, UseAttack(0, 0))
                self.assertEqual([e["condition"] for e in done.log[len(state.log):] if e["kind"] == "special_condition"], [condition])
                self.assertEqual(records(done, self.CONV), [])
                self.audited(done)

    def test_other_opponents_are_unchanged(self):
        logs = [[dict(e) for e in apply_command(board(tr(n), active=H.CHANSEY, sides=(HD,)), UseAttack(0, 0)).log] for n in (54, 55)]
        self.assertEqual(*logs)

    def test_earlier_paths_are_the_same(self):
        for name, spec in {**T23.SCENES, "old": T23.OLD_PATH}.items():
            with self.subTest(name=name):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T23.use(spec, T23.board(spec, tr(n), (HD,) * (1 + spec[3]))).log] for n in (54, 55)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(55)), UseAttack(0, 0))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_element", lambda log: log[at(log)].update(element="damage")),
                              ("no_coin", lambda log: log.pop(at(log) + 1)), ("not_evaded", lambda log: log[position(log, kind="evade_check")].update(result="tails")),
                              ("applied", lambda log: log.insert(at(log) + 2, {"kind": "special_condition", "turn": log[at(log)]["turn"], "player": 1, "condition": "sleep",
                                                                               "pokemon_id": log[at(log)]["pokemon_id"]}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
