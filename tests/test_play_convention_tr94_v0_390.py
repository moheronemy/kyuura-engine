"""v0.390（docs/play-convention-tr94-v0.390.md）: ［とうめい］で受けないと決まったあとの、相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げる（T19b）プレイ用の続行規約
PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT@1（開発用の集合 CS-KYUURA-PLAY-TR94@1。v0.372 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr78_v0_372 as T78
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

T19B, HAUNTER, HD, TL, G, C, P = T78.T19B, T78.HAUNTER, T78.HD, T78.TL, H.GRASS, H.WATER, H.PSYCHIC
NIDORAN, NIDORINA, HORSEA = "PMCG6-003", "PMCG6-012", "PMCG5-024"  # サカキのニドラン♀・サカキのニドリーナ・カスミのタッツー
# 場面 → (使うポケモン, ワザの位置, 受けない効果の種類, 受けたときのログ, 自分へのダメージ)
CASES = {"poison_tackle": ({"card": NIDORINA, "evolved_from": NIDORAN, "energy": [G, G]}, 0, "poison", "special_condition", 20),  # どくばりタックル
         "ink": ({"card": HORSEA, "energy": [C, C]}, 0, E.ATTACK_CHECK_ELEMENT, "persistent_effect_added", 0),  # スミをかける
         "freeze": ({"card": "neo1-032", "evolved_from": "neo1-027", "energy": [C, C, C]}, 0, E.ATTACK_LOCK_ELEMENT, "persistent_effect_added", 0),  # こおりつかせる
         "miracle_powder": ({"card": "PMCG5-009", "evolved_from": ["PMCG5-002"], "energy": [G, G, G]}, 1, E.CHOSEN_CONDITION_ELEMENT, "special_condition", 0)}  # ミラクルかふん


def attack_of(name) -> UseAttack:
    return UseAttack(0, CASES[name][1])


def board(name, key, *sides, active=HAUNTER):
    opponent = {"card": active, "energy": [P, P], **({"evolved_from": H.BASE_GASTLY} if active == HAUNTER else {})}
    state = H.build_test_state([{"active": dict(CASES[name][0]), "bench": [H.RATTATA]}, {"active": opponent, "bench": [H.CHANSEY]}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD, HD))), key)


def use(state, name):
    done = apply_command(state, attack_of(name))
    while done.decision is not None:
        done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, (done.decision.options[0],)))
    return done


class OpponentCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 94, "0.390.0", "PC-EVADED-EFFECT-COIN-FLIPPED-OPPONENT", (T19B,), T78.CardsCoinTest.CONV
    PATHS = (*T78.CardsCoinTest.PATHS, "opponent_effect_coin", "whole_attack_effect_coin")
    DOC, SHEET, CARDS = "play-convention-tr94-v0.390", "play-stop-decision-sheet-v0.389.md", (HAUNTER, NIDORINA, HORSEA)

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), attack_of(name), T19B) for name in CASES]

    def test_coins_are_flipped_and_not_used(self):
        for name, (_, _, element, log_kind, own) in CASES.items():
            for side in (HD, TL):
                with self.subTest(name=name, side=side):
                    state = board(name, tr(94), HD, side)
                    done = use(state, name)
                    log = [e for e in done.log[len(state.log):] if e["turn"] == state.turn_number]
                    self.assertEqual([(e["source"], e["result"]) for e in log if e["kind"] == "coin_flip"], [("power", "heads"), ("attack", side.value)])
                    self.assertNotIn(log_kind, [e["kind"] for e in log])
                    self.assertEqual((done.players[0].active.damage, done.players[1].active.damage), (own, 0))
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["target_owner"], record["element"]), (0, 1, element))
                    self.audited(done)

    def test_the_own_damage_comes_before_the_coin(self):
        kinds = [(e["kind"], e.get("target")) for e in use(board("poison_tackle", tr(94)), "poison_tackle").log]
        self.assertLess(kinds.index(("damage", "self")), kinds.index(("convention_applied", None)))

    def test_received_when_transparency_is_tails(self):
        for name, (_, _, _, log_kind, _) in CASES.items():
            with self.subTest(name=name):
                done = use(board(name, tr(94), TL, HD), name)
                self.assertIn(log_kind, [e["kind"] for e in done.log])
                self.assertEqual(records(done, self.CONV), [])
                self.audited(done)

    def test_another_opponent_is_unchanged(self):
        for name in CASES:
            logs = [[dict(e) for e in use(board(name, tr(n), HD, active=H.CHANSEY), name).log] for n in (93, 94)]
            self.assertEqual(*logs)

    def test_earlier_scenes_are_the_same(self):
        for name in T78.CASES:
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T78.use(T78.board(name, tr(n)), name).log] for n in (93, 94)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_from_the_start(self):
        """はじめからの局: 「スミをかける」のあと、ゴーストは次の番にコインを投げずにワザを使う。"""
        g = Game((deck({HORSEA: 4}), deck({H.BASE_GASTLY: 4, HAUNTER: 4, P: 20})), ((HORSEA, C, C), (H.BASE_GASTLY, HAUNTER, P, P)), conventions="CS-KYUURA-PLAY-TR94@1")
        g.place(0, HORSEA).place(1, H.BASE_GASTLY).start().attach(0).end().attach(1, P).end(2).evolve(1, HAUNTER).attach(1, P).end().attach(0)
        g.state = H.with_coin_results(g.state, HD, HD)
        g.do(UseAttack(0, 0)).do(UseAttack(1, 0))
        self.assertNotIn("attack_check", [e["kind"] for e in g.state.log])
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        for name, (_, _, _, log_kind, _) in CASES.items():
            done = use(board(name, tr(94)), name)
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_element", lambda log: log[at(log)].update(element="heal")),
                                  ("not_evaded", lambda log: log[position(log, kind="evade_check")].update(result="tails")), ("no_coin", lambda log: log.pop(at(log) + 1)),
                                  ("applied", lambda log: log.insert(at(log) + 2, {"kind": log_kind, "turn": log[at(log)]["turn"], "player": 1, "pokemon_id": log[at(log)]["pokemon_id"]}))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
