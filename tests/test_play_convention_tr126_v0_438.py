"""v0.438（docs/play-convention-tr126-v0.438.md）: ワザの効果を受けない相手に「しんけいどく」を使うとき、コインは説明どおり投げ、結果は使わない（HC3）プレイ用の続行規約
PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR126@1。v0.405 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from tests import helpers as H
from tests import test_barrier_chosen_effect_coin_v0_218 as B
from tests import test_play_convention_tr21_v0_268 as T21
from tests import test_play_convention_tr104_v0_405 as T104
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC3, HD, TL, G, F = T21.HC3, H.CoinSide.HEADS, H.CoinSide.TAILS, H.GRASS, "PMCG1-102"
UNOWN_Q, BEEDRILL, WEEDLE, KAKUNA, GLIGAR, GRIMER = "neo4-059", "PMCG6-018", "PMCG6-001", "PMCG6-011", "neo4-071", "PMCG4-004"
KINDS = {"beedrill": {"card": BEEDRILL, "energy": [G, G], "evolved_from": [WEEDLE, KAKUNA]}, "gligar": {"card": GLIGAR, "energy": [F, F]}}


def board(key, side=HD, attacker=KINDS["beedrill"]):
    """7 番のアンノーンQ の［QUICKEN］が「おもて」で、8 番にプレイヤー 1 がワザを使う。"""
    state = H.build_test_state([{"active": UNOWN_Q, "bench": [H.RATTATA]}, {"active": dict(attacker), "bench": [H.RATTATA]}], current_player=0, turn_number=7)
    state = apply_command(under(H.with_coin_results(state, HD), key), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))
    return H.with_coin_results(apply_command(state, EndTurn(0)), side)


class ProtectedStatusCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 126, "0.438.0", "PC-PREVENTED-EFFECT-STATUS-COIN-FLIPPED", (HC3,), T104.PaintCoinTest.CONV
    PATHS, DOC, SHEET = ("whole_attack_marker_coin", "whole_attack_protected_status_coin"), "play-convention-tr126-v0.438", "play-stop-decision-sheet-v0.437.md"
    CARDS = (UNOWN_Q, BEEDRILL, GLIGAR)

    def stops(self):
        return [(name, lambda key, mon=mon: board(key, HD, mon), UseAttack(1, 0), HC3) for name, mon in KINDS.items()]

    def test_flips_once_and_nothing_is_received(self):
        for name, mon in KINDS.items():
            for side in (HD, TL):
                with self.subTest(name=name, side=side.value):
                    state = board(tr(126), side, mon)
                    done = apply_command(state, UseAttack(1, 0))
                    kinds = [e["kind"] for e in done.log[len(state.log):]]
                    self.assertEqual((kinds.count("coin_flip"), kinds.count("special_condition"), kinds.count("effect_prevented")), (1, 0, 2 if side is HD else 0))
                    target = done.players[0].active
                    self.assertEqual((target.damage, target.conditions.poison, target.conditions.exclusive), (0, None, None))
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["target_owner"], record["source"], record["pokemon_id"]), (1, 0, f"{mon['card']}#0", target.pokemon_id))
                    self.audited(done)

    def test_a_coin_that_also_decides_the_damage_still_stops(self):
        """「ねばりつく」のコインは、ダメージの量もいっしょに決める。"""
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(126), HD, {"card": GRIMER, "energy": [G, G]}), UseAttack(1, 1))
        self.assertEqual(caught.exception.code, HC3)

    def test_other_targets_are_unchanged(self):
        spec = KINDS["gligar"]
        for name, make in (("barrier", lambda: B.barrier_board(spec)), ("plain", lambda: B.plain_board(spec, H.RATTATA))):
            with self.subTest(name=name):
                logs = [[dict(e) for e in apply_command(H.with_coin_results(under(make(), tr(n)), HD), UseAttack(0, 0)).log] for n in (125, 126)]
                self.assertEqual(*logs)

    def test_earlier_sites_are_the_same(self):
        scenes = [(T104.board, UseAttack(0, 0))] + [(lambda key, scene=scene: T21.board(scene, key), UseAttack(0, T21.SCENES[scene][0][1])) for scene in T21.SCENES]
        for make, command in scenes:
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(make(tr(n)), command).log] for n in (125, 126)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def game(self, side):
        """正式な対戦開始からの局: アンノーンQ の［QUICKEN］の次の番に、グライガーが「しんけいどく」を使う。"""
        g = Game((deck({UNOWN_Q: 4}), deck({GLIGAR: 4, F: 20})), ((UNOWN_Q,), (GLIGAR, F, F)), conventions="CS-KYUURA-PLAY-TR126@1")
        g.place(0, UNOWN_Q).place(1, GLIGAR).start().end().attach(1, F).end()
        g.state = H.with_coin_results(g.state, HD)
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).end().attach(1, F)
        g.state = H.with_coin_results(g.state, side)
        return g.do(UseAttack(1, 0)).end().state

    def test_log_audit_from_the_start(self):
        for side in (HD, TL):
            done = self.game(side)
            self.assertEqual(len(records(done, self.CONV)), 1)
            self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(126)), UseAttack(1, 0))
        self.assertEqual(s2a_problems(done), [])
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        poisoned = {"kind": "special_condition", "player": 0, "pokemon_id": done.players[0].active.pokemon_id, "condition": "poison", "effect": f"{BEEDRILL}#0"}
        for label, change in (("player", edit(player=0)), ("owner", edit(target_owner=1)), ("source", edit(source="PMCG6-018#1")), ("no_coin", lambda log: log.pop(position(log, kind="coin_flip"))),
                              ("received", lambda log: log.insert(position(log, kind="effect_prevented") + 1, {**poisoned, "turn": log[position(log, kind="effect_prevented")]["turn"]}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
