"""v0.451（docs/play-convention-tr134-v0.451.md）: ワザの効果を受けない相手に「げんかくおんぱ」を使うとき、コインは 2 枚とも投げ、結果は使わない（HC3）プレイ用の続行規約
PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR134@1。v0.438 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import itertools
import unittest

from kyuura_engine import EndTurn, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from tests import helpers as H
from tests import test_play_convention_tr21_v0_268 as T21
from tests import test_play_convention_tr104_v0_405 as T104
from tests import test_play_convention_tr126_v0_438 as T126
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC3, HD, TL, G, W, P = T21.HC3, H.CoinSide.HEADS, H.CoinSide.TAILS, H.GRASS, H.WATER, "PMCG1-101"
MEW, VENOMOTH, VENONAT, EKANS, SUICUNE = "PR1-005", "PMCG6-022", "PMCG6-006", "PMCG6-002", "neo3-021"
MOTH = {"card": VENOMOTH, "energy": [P, P], "evolved_from": VENONAT}


def board(key, sides=(HD, TL), defender=MEW, attacker=MOTH):
    """プレイヤー 0 のナツメのモルフォンの前に、［ニュートラルシールド］のミュウ。"""
    state = H.build_test_state([{"active": dict(attacker), "bench": [H.RATTATA]}, {"active": defender, "bench": [H.RATTATA]}], current_player=0, turn_number=7)
    return under(H.with_coin_results(state, *sides), key)


def quickened(key, attacker, *sides):
    """［QUICKEN］の「おもて」で守られたアンノーン Q に、プレイヤー 1 がワザを使う。"""
    return H.with_coin_results(T126.board(key, HD, attacker), *sides)


class ProtectedStatusCoinsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 134, "0.451.0", "PC-PREVENTED-EFFECT-STATUS-COINS-FLIPPED", (HC3,), T126.ProtectedStatusCoinTest.CONV
    PATHS = ("whole_attack_marker_coin", "whole_attack_protected_status_coin", "whole_attack_protected_status_coins")
    DOC, SHEET, CARDS = "play-convention-tr134-v0.451", "play-stop-decision-sheet-v0.450.md", (MEW, VENOMOTH, EKANS, SUICUNE)
    OTHERS = {"moth": (MOTH, 1, 2), "ekans": ({"card": EKANS, "energy": [G, G]}, 0, 2), "suicune": ({"card": SUICUNE, "energy": [W] * 4}, 0, 2)}

    def stops(self):
        return [("mew", lambda key: board(key), UseAttack(0, 1), HC3)] + [
            (name, lambda key, mon=mon: quickened(key, mon, HD, HD), UseAttack(1, index), HC3) for name, (mon, index, _) in self.OTHERS.items()]

    def received_nothing(self, state, done, player, count):
        events = [dict(e) for e in done.log[len(state.log):]]
        target = done.players[1 - player].active
        self.assertEqual([e["count"] for e in events if e["kind"] == "coin_flip"][:count], [count] * count)
        self.assertEqual((sum(e["kind"] == "coin_flip" and e["source"] == "attack" for e in events), sum(e["kind"] in ("special_condition", "damage") for e in events)), (count, 0))
        self.assertEqual((target.damage, target.conditions.poison, target.conditions.exclusive), (0, None, None))
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)
        return events

    def test_both_coins_are_flipped_and_nothing_is_received(self):
        for sides in itertools.product((HD, TL), repeat=2):
            with self.subTest(sides=[s.value for s in sides]):
                state = board(tr(134), sides)
                done = apply_command(state, UseAttack(0, 1))
                events = self.received_nothing(state, done, 0, 2)
                self.assertEqual([e["result"] for e in events if e["kind"] == "coin_flip"], [s.value for s in sides])
                self.assertEqual(sum(e["kind"] == "effect_prevented" for e in events), int(HD in sides))
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["target_owner"], record["source"], record["pokemon_id"]), (0, 1, f"{VENOMOTH}#1", done.players[1].active.pokemon_id))

    def test_other_attacks_of_the_same_form(self):
        """［QUICKEN］の相手への、2 枚以上のコインが特殊状態だけを決めるほかのワザ。面の数で起こるはずの特殊状態だけが、受けなかった記録になる。"""
        expected = {"moth": {0: 0, 1: 1, 2: 1}, "ekans": {0: 0, 1: 0, 2: 2}, "suicune": {0: 0, 1: 1, 2: 1}}
        for name, (mon, index, count) in self.OTHERS.items():
            for sides in itertools.product((HD, TL), repeat=count):
                with self.subTest(name=name, sides=[s.value for s in sides]):
                    state = quickened(tr(134), mon, *sides)
                    events = self.received_nothing(state, apply_command(state, UseAttack(1, index)), 1, count)
                    self.assertEqual(sum(e["kind"] == "effect_prevented" for e in events), expected[name][sides.count(HD)])

    def test_a_coin_that_also_decides_the_damage_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(quickened(tr(134), {"card": T126.GRIMER, "energy": [G, G]}, HD), UseAttack(1, 1))
        self.assertEqual(caught.exception.code, HC3)

    def test_other_targets_are_unchanged(self):
        for name, defender in (("plain", H.RATTATA), ("asleep", {"card": MEW, "sleep": True})):
            for sides in ((HD, TL), (TL, TL)):
                with self.subTest(name=name):
                    logs = [[dict(e) for e in apply_command(board(tr(n), sides, defender), UseAttack(0, 1)).log] for n in (133, 134)]
                    self.assertEqual(*logs)

    def test_earlier_sites_are_the_same(self):
        scenes = [(T104.board, UseAttack(0, 0)), (T126.board, UseAttack(1, 0))] + [(lambda key, scene=scene: T21.board(scene, key), UseAttack(0, T21.SCENES[scene][0][1])) for scene in T21.SCENES]
        for make, command in scenes:
            done = [apply_command(make(tr(n)), command) for n in (133, 134)]
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in s.log] for s in done]
            self.assertEqual(*logs)
            self.assertEqual(s2a_problems(done[1]), [])
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def game(self, *sides):
        """正式な対戦開始からの局: ナツメのモルフォンが、ミュウに「げんかくおんぱ」を使う。"""
        g = Game((deck({VENONAT: 4, VENOMOTH: 4, P: 20}), deck({MEW: 4})), ((VENONAT, VENOMOTH, P), (MEW,)), conventions="CS-KYUURA-PLAY-TR134@1")
        g.place(0, VENONAT).place(1, MEW).start().attach(0, P).end(2).evolve(0, VENOMOTH)
        g.state = H.with_coin_results(g.state, *sides)
        return g.do(UseAttack(0, 1)).end().state

    def test_log_audit_from_the_start(self):
        for sides in ((HD, HD), (HD, TL), (TL, TL)):
            done = self.game(*sides)
            self.assertEqual(len(records(done, self.CONV)), 1)
            self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(134)), UseAttack(0, 1))
        self.assertEqual(s2a_problems(done), [])
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        coin = lambda **fields: lambda log: log[position(log, kind="coin_flip")].update(fields)
        confused = {"kind": "special_condition", "player": 1, "pokemon_id": done.players[1].active.pokemon_id, "condition": "confusion", "effect": f"{VENOMOTH}#1"}
        both_tails = lambda log: [e.update(result="tails") for e in log if e["kind"] == "coin_flip"]
        for label, change in (("player", edit(player=1)), ("owner", edit(target_owner=0)), ("source", edit(source=f"{VENOMOTH}#0")), ("one_coin", lambda log: log.pop(position(log, kind="coin_flip"))),
                              ("number", coin(number=1)), ("count", coin(count=3)), ("both_tails", both_tails), ("not_voided", lambda log: log.pop(position(log, kind="effect_prevented"))),
                              ("received", lambda log: log.insert(position(log, kind="effect_prevented") + 1, {**confused, "turn": log[position(log, kind="effect_prevented")]["turn"]}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
