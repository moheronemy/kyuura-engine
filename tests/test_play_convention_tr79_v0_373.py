"""v0.373（docs/play-convention-tr79-v0.373.md）: ダメージを受けないポケモンへの、［XXXXX］のコインと「ほのおのかぜ」のコインも、説明どおり投げる（v0.4b）プレイ用の続行規約
PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS@1（開発用の集合 CS-KYUURA-PLAY-TR79@1。v0.328 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr22_v0_269 as T22
from tests import test_play_convention_tr49_v0_328 as T49
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

CODE, HD, TL, P, F = T49.CODE, T49.HD, T49.TL, H.PSYCHIC, H.FIRE
UNOWN_X, QUILAVA, MEW = "neo4-065", "PF1-005", "PR1-012"  # アンノーンX（［XXXXX］）・マグマラシ（1: ほのおのかぜ）・ミュウ（［ニュートラルシールド］）
CHANSEY = H.CHANSEY


def unown(key, *sides, guarded=True):
    """「まるまる」（ラッキー PMCG1-068。次の相手の番、ダメージを受けない）を使った相手に、アンノーンX。"""
    state = H.build_test_state([{"active": {"card": UNOWN_X, "energy": [P]}, "bench": [H.RATTATA]},
                                {"active": {"card": "PMCG1-068", "energy": [P, P, P, P]}, "bench": [H.RATTATA]}], current_player=1, turn_number=6)
    state = H.with_coin_results(state, HD)
    state = apply_command(state, UseAttack(1, 0) if guarded else EndTurn(1))
    return under(H.with_coin_results(state, *(sides or (HD, HD, TL))), key)


def burst(state):
    return UseAttack(0, 0, with_power=state.players[0].active.pokemon_id)


def wind(key, *sides, bench=(MEW, H.RATTATA)):
    state = H.build_test_state([{"active": {"card": QUILAVA, "evolved_from": "PF1-004", "energy": [F, F]}, "bench": [H.RATTATA]}, {"active": CHANSEY, "bench": list(bench)}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD, HD))), key)


def blow(state, pick):
    asked = apply_command(state, UseAttack(0, 1))
    return apply_command(asked, ResolveDecision(0, asked.decision.id, (asked.decision.options[pick],)))


class PowersCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 79, "0.373.0", "PC-NULLIFIED-DAMAGE-COIN-FLIPPED-POWERS", (CODE,), T49.ChosenTargetCoinTest.CONV
    PATHS, DOC, SHEET = ("chosen_target", "chosen_bench_coins", "group_power_coins"), "play-convention-tr79-v0.373", "play-stop-decision-sheet-v0.370.md"
    CARDS = (UNOWN_X, QUILAVA, MEW)

    def stops(self):
        return [("group_power", unown, burst(unown(tr(79))), CODE), ("fire_wind", lambda key: wind(key, bench=(MEW,)), UseAttack(0, 1), CODE)]

    def test_group_power_coins_until_tails(self):
        for heads in range(4):
            with self.subTest(heads=heads):
                state = unown(tr(79), *(HD,) * heads, TL)
                done = apply_command(state, burst(state))
                log = [e for e in done.log[len(state.log):] if e["turn"] == state.turn_number]
                self.assertEqual([(e["source"], e["result"]) for e in log if e["kind"] == "coin_flip"], [("power", "heads")] * heads + [("power", "tails")])
                self.assertEqual((done.players[1].active.damage, [e["kind"] for e in log if e["kind"] in ("damage", "damage_prevented")]), (0, ["damage_prevented"]))
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["source"], record["pokemon_ids"]), (0, f"{UNOWN_X}#0", (state.players[1].active.pokemon_id,)))
                self.audited(done)

    def test_fire_wind_on_the_protected_bench(self):
        for sides in ((HD, HD), (HD, TL), (TL, TL)):
            with self.subTest(sides=sides):
                state = wind(tr(79), *sides)
                done = blow(state, 0)
                self.assertEqual([p.damage for p in done.players[1].bench], [0, 0])
                self.assertEqual(done.players[1].active.damage, 20)
                self.assertEqual([e["result"] for e in done.log if e["kind"] == "coin_flip"], [side.value for side in sides])
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.audited(done)
        other = blow(wind(tr(79)), 1)
        self.assertEqual(([p.damage for p in other.players[1].bench], records(other, self.CONV)), ([0, 20], []))
        self.audited(other)

    def test_unprotected_is_unchanged(self):
        for build, run in ((lambda key: unown(key, guarded=False), lambda s: apply_command(s, burst(s))), (lambda key: wind(key, bench=(H.RATTATA,)), lambda s: blow(s, 0))):
            logs = [[dict(e) for e in run(build(tr(n))).log] for n in (78, 79)]
            self.assertEqual(*logs)

    def test_earlier_sites_are_the_same(self):
        def same(run):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in run(tr(n)).log] for n in (78, 79)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)
        for scene in T22.SCENES:
            with self.subTest(scene=scene):
                same(lambda key, scene=scene: T22.use(scene, T22.board(scene, key)))
        same(lambda key: T49.shoot(T49.board(key))[1])

    def test_audit_detects_tampering(self):
        state = unown(tr(79))
        for done in (apply_command(state, burst(state)), blow(wind(tr(79)), 0)):
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{MEW}#0")),
                                  ("no_pokemon", lambda log: log[at(log)].update(pokemon_ids=())), ("coin_source", lambda log: log[at(log) + 1].update(source="stadium")),
                                  ("damaged", lambda log: log.append({"kind": "damage", "turn": log[at(log)]["turn"], "player": 1, "amount": 10, "effect": log[at(log)]["source"],
                                                                      "pokemon_id": log[at(log)]["pokemon_ids"][0]}))):
                with self.subTest(label=label):
                    bad = rewritten(done, change)
                    if label == "damaged":
                        turn = position(bad.log, convention=self.CONV)
                        log = [dict(e) for e in bad.log]
                        log.insert(turn + 2, log.pop())
                        bad.log = tuple(log)
                    self.assertTrue(s2a_problems(bad))


if __name__ == "__main__":
    unittest.main()
