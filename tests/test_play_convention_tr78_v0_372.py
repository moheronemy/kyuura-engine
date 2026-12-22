"""v0.372（docs/play-convention-tr78-v0.372.md）: ［とうめい］で受けないと決まったあとの、エネルギーカードのトラッシュなどを決めるコインも、説明どおり投げる（T19b）プレイ用の続行規約
PC-EVADED-EFFECT-COIN-FLIPPED-CARDS@1（開発用の集合 CS-KYUURA-PLAY-TR78@1。v0.358 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr67_v0_358 as T67
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

T19B, HAUNTER, HD, TL, G, F, C = T67.T19B, T67.HAUNTER, T67.HD, T67.TL, H.GRASS, H.FIGHTING, H.WATER
# 場面 → (カード, 進化元, エネルギー, ワザの位置, 受けない効果の種類, 「おもて」で受けたときのログ)
CASES = {"twister": ("ES3-032", "ES1-024", (C, C), 0, E.ATTACHED_RETURN_ELEMENT, "attached_cards_to_hand"),  # ツイスター
         "digest": ("ES3-006", "ES3-005", (G, G), 1, E.ENERGY_DISCARD_ELEMENT, "discard_attached_energy"),  # ようかい
         "bone_club": ("ES2-025", "PR1-034", (F, F), 1, "paralysis", "special_condition")}  # ほねこんぼう（ほねカウンター）


def board(name, key, *sides, energy=(H.PSYCHIC, H.PSYCHIC), active=HAUNTER):
    card, base, own, index, *_ = CASES[name]
    user = {"card": card, "evolved_from": base, "energy": list(own), **({"markers": ["bone"]} if name == "bone_club" else {})}
    opponent = {"card": active, "energy": list(energy), **({"evolved_from": H.BASE_GASTLY} if active == HAUNTER else {})}
    state = H.build_test_state([{"active": user, "bench": [H.RATTATA]}, {"active": opponent, "bench": [H.CHANSEY]}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD, HD))), key)


def use(state, name):
    """ワザを使い、トラッシュするカードの決定には最初のカードで答える。"""
    done = apply_command(state, UseAttack(0, CASES[name][3]))
    while done.decision is not None:
        done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, (done.decision.options[0],)))
    return done


class CardsCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 78, "0.372.0", "PC-EVADED-EFFECT-COIN-FLIPPED-CARDS", (T19B,), T67.StatusesCoinTest.CONV
    PATHS = (*T67.StatusesCoinTest.PATHS, "energy_discard_element_coin", "attached_cards_element_coin", "own_counter_status_coin")
    DOC, SHEET, CARDS = "play-convention-tr78-v0.372", "play-stop-decision-sheet-v0.370.md", (HAUNTER, *(spec[0] for spec in CASES.values()))

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), UseAttack(0, spec[3]), T19B) for name, spec in CASES.items()]

    def test_coins_are_flipped_and_not_used(self):
        for name, spec in CASES.items():
            for side in (HD, TL):
                with self.subTest(name=name, side=side):
                    state = board(name, tr(78), HD, side)
                    done = use(state, name)
                    log = [e for e in done.log[len(state.log):] if e["turn"] == state.turn_number]
                    self.assertEqual([(e["source"], e["result"]) for e in log if e["kind"] == "coin_flip"], [("power", "heads"), ("attack", side.value)])
                    self.assertNotIn(spec[5], [e["kind"] for e in log])
                    self.assertEqual((done.players[1].active.damage, len(done.players[1].active.energy)), (0, 2))
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["target_owner"], record["element"]), (0, 1, spec[4]))
                    self.audited(done)

    def test_the_bone_counter_is_removed(self):
        done = use(board("bone_club", tr(78), HD, TL), "bone_club")
        self.assertEqual(done.players[0].active.markers, ())
        kinds = [e["kind"] for e in done.log]
        self.assertLess(kinds.index("marker_removed"), kinds.index("convention_applied"))

    def test_received_when_transparency_is_tails(self):
        for name, spec in CASES.items():
            with self.subTest(name=name):
                done = use(board(name, tr(78), TL, HD), name)
                self.assertIn(spec[5], [e["kind"] for e in done.log])
                self.assertEqual(records(done, self.CONV), [])
                self.audited(done)

    def test_nothing_to_move_or_another_opponent_is_unchanged(self):
        for name, options in (("twister", {"energy": ()}), ("digest", {"energy": ()}), *((name, {"active": H.CHANSEY}) for name in CASES)):
            with self.subTest(name=name, options=options):
                logs = [[dict(e) for e in use(board(name, tr(n), HD, HD, **options), name).log] for n in (77, 78)]
                self.assertEqual(*logs)

    def test_earlier_paths_are_the_same(self):
        for name, spec in T67.CASES.items():
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(T67.board(name, tr(n)), UseAttack(0, spec[3])).log] for n in (77, 78)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_audit_detects_tampering(self):
        for name, spec in CASES.items():
            done = use(board(name, tr(78)), name)
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_element", lambda log: log[at(log)].update(element="damage")),
                                  ("not_evaded", lambda log: log[position(log, kind="evade_check")].update(result="tails")),
                                  ("applied", lambda log: log.insert(at(log) + 2, {"kind": spec[5], "turn": log[at(log)]["turn"], "player": 1, "pokemon_id": log[at(log)]["pokemon_id"]}))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
