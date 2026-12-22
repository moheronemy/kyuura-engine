"""v0.358（docs/play-convention-tr67-v0.358.md）: ［とうめい］で受けないと決まったあとの、2 つの特殊状態や、ダメージの決まった「どく」を決めるコインも、説明どおり投げる（T19b）
プレイ用の続行規約 PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES@1（開発用の集合 CS-KYUURA-PLAY-TR67@1。v0.334 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UseAttack, apply_command
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_play_convention_tr23_v0_270 as T23
from tests import test_play_convention_tr55_v0_334 as T55
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

T19B, HAUNTER, G = T23.CODE, T55.HAUNTER, H.GRASS
HD, TL = CoinSide.HEADS, CoinSide.TAILS
# 場面 → (カード, 進化元, エネルギー, ワザの位置, ワザのコインの枚数, はじめの効果の要素, 効果の出る面での特殊状態)
CASES = {"beedrill": ("PMCG6-018", ["PMCG6-001", "PMCG6-011"], (G, G), 0, 1, "poison", ["poison", "paralysis"]),  # しんけいどく
          "ekans": ("PMCG6-002", None, (G,), 0, 2, "poison", ["poison", "confusion"]),  # とつぜんどく
          "weezing": ("PMCG6-016", "PMCG6-015", (G, G, G), 1, 1, "poison", ["poison"])}  # どくどくガス


def board(name, key, *sides, active=HAUNTER):
    card, base, energy, *_ = CASES[name]
    user = T61.mon(card, energy, **({"evolved_from": base} if base else {}))
    opponent = T61.mon(active, **({"evolved_from": H.BASE_GASTLY} if active == HAUNTER else {}))
    return under(H.with_coin_results(T61.table(user, opponent_active=opponent), *(sides or (HD,) * 3)), key)


class StatusesCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 67, "0.358.0", "PC-EVADED-EFFECT-COIN-FLIPPED-STATUSES", (T19B,), "PC-EVADED-EFFECT-COIN-FLIPPED-EXTENDED"
    PATHS = ("either_side_status_coin", "retreat_lock_element_coin", "whole_attack_status_coin", "whole_attack_statuses_coin", "special_poison_element_coin")
    DOC, SHEET, CARDS = "play-convention-tr67-v0.358", "play-stop-decision-sheet-v0.349.md", (HAUNTER, *(spec[0] for spec in CASES.values()))

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), UseAttack(0, spec[3]), T19B) for name, spec in CASES.items()]

    def test_coins_are_flipped_and_not_used(self):
        for name, spec in CASES.items():
            for side in (HD, TL):
                with self.subTest(name=name, side=side):
                    state = board(name, tr(67), HD, *(side,) * spec[4])
                    done = apply_command(state, UseAttack(0, spec[3]))
                    log = [e for e in done.log[len(state.log):] if e["turn"] == state.turn_number]
                    self.assertEqual([(e["source"], e["result"]) for e in log if e["kind"] == "coin_flip"], [("power", "heads")] + [("attack", side.value)] * spec[4])
                    self.assertNotIn("special_condition", [e["kind"] for e in log])
                    self.assertEqual(done.players[1].active.damage, 0)
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["target_owner"], record["element"]), (0, 1, spec[5]))
                    self.audited(done)

    def test_received_when_transparency_is_tails(self):
        for name, spec in CASES.items():
            with self.subTest(name=name):
                state = board(name, tr(67), TL, *(HD,) * spec[4])
                done = apply_command(state, UseAttack(0, spec[3]))
                self.assertEqual([e["condition"] for e in done.log[len(state.log):] if e["kind"] == "special_condition"], spec[6])
                self.assertEqual(records(done, self.CONV), [])
                self.audited(done)

    def test_other_opponents_are_unchanged(self):
        for name, spec in CASES.items():
            logs = [[dict(e) for e in apply_command(board(name, tr(n), active=H.CHANSEY), UseAttack(0, spec[3])).log] for n in (66, 67)]
            self.assertEqual(*logs)

    def test_earlier_paths_are_the_same(self):
        def same(run):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in run(tr(n)).log] for n in (66, 67)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)
        for name, spec in {**T23.SCENES, "old": T23.OLD_PATH}.items():
            with self.subTest(name=name):
                same(lambda key, spec=spec: T23.use(spec, T23.board(spec, key, (HD,) * (1 + spec[3]))))
        same(lambda key: apply_command(T55.board(key), UseAttack(0, 0)))

    def test_audit_detects_tampering(self):
        for name, spec in CASES.items():
            done = apply_command(board(name, tr(67)), UseAttack(0, spec[3]))
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_element", lambda log: log[at(log)].update(element="damage")),
                                  ("not_evaded", lambda log: log[position(log, kind="evade_check")].update(result="tails")),
                                  ("applied", lambda log: log.insert(at(log) + 2, {"kind": "special_condition", "turn": log[at(log)]["turn"], "player": 1, "condition": "poison",
                                                                                   "pokemon_id": log[at(log)]["pokemon_id"]}))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
