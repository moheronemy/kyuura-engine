"""v0.461（docs/play-convention-tr138-v0.461.md）: 効果を受けない相手の対戦ポケモンへの効果だけを決めるコインは、どの効果でも説明どおり投げ、結果は使わない（HC3）プレイ用の続行規約
PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT@1（開発用の集合 CS-KYUURA-PLAY-TR138@1。v0.451 の規約と入れかえ）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, Retreat, UnsupportedError, UseAttack, apply_command
from kyuura_engine.effects import retreat_cost
from tests import helpers as H
from tests import test_play_convention_tr21_v0_268 as T21
from tests import test_play_convention_tr104_v0_405 as T104
from tests import test_play_convention_tr126_v0_438 as T126
from tests import test_play_convention_tr134_v0_451 as T134
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC3, HD, TL, W, P = T21.HC3, H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, "PMCG1-101"
SUICUNE, MEW, XATU, HAUNTER = "neo3-021", "PR1-005", "neo2-024", "neo4-055"
CYCLE, SURROUND = (XATU, 0), (HAUNTER, 1)
POOL = H.load_card_pool()
ENERGY = {d.provides.value: i for i, d in POOL.definitions.items() if d.category == "energy" and d.is_basic_energy and i.startswith("PMCG1-")}
DISCARDS = (("ES3-006", 1), ("ES3-026", 1), ("GD3-004", 0), ("NIP2X-003", 1), ("PMCG5-029", 0), ("PMCG5-039", 0), ("PMCG6-006", 1), ("neo4-039", 0))
BOTH = (SURROUND, ("neo4-037", 1), ("neo4-078", 0))  # 「うら」の効果もあるワザ
ONE = (*DISCARDS, *BOTH, CYCLE, ("neo1-004", 0))
TWO = (("PMCG6-054", 1), ("neo4-013", 1))  # やみのこえ（すべて「おもて」）・ミラクルリーフ（1 枚でも「おもて」。相手のエネルギー 2 個）


def below(card):
    name = POOL.get(card).evolves_from
    if name is None or POOL.get(card).stage in ("basic", "baby"):
        return []
    stage = next(i for i, d in sorted(POOL.definitions.items()) if d.name_ja == name and d.supported)
    return below(stage) + [stage]


def mon(card, index):
    stack = below(card)
    cost = [ENERGY.get(t.value, W) for t in POOL.get(card).attacks[index].cost]
    return {"card": card, "energy": cost, **({"evolved_from": stack} if stack else {})}


def board(key, attack, *sides, defender=None, bench=(H.CHANSEY, H.RATTATA)):
    state = H.build_test_state([{"active": mon(*attack), "bench": [H.CHANSEY, H.RATTATA], "deck": [W] * 9}, {"active": defender or {"card": SUICUNE, "energy": [W, H.FIRE]}, "bench": list(bench), "deck": [W] * 9}],
                               current_player=0, turn_number=7)
    return under(H.with_coin_results(state, *sides) if sides else state, key)


class ProtectedEffectCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 138, "0.461.0", "PC-PREVENTED-EFFECT-COIN-FLIPPED-OPPONENT", (HC3,), T134.ProtectedStatusCoinsTest.CONV
    PATHS = ("whole_attack_marker_coin", "whole_attack_protected_status_coin", "whole_attack_protected_status_coins", "whole_attack_protected_effect_coin", "energy_discard_protected_coin")
    DOC, SHEET, CARDS = "play-convention-tr138-v0.461", "play-stop-decision-sheet-v0.460.md", (SUICUNE, XATU, HAUNTER)

    def stops(self):
        return [(f"{card}#{index}", lambda key, attack=(card, index): board(key, attack, HD, HD), UseAttack(0, index), HC3) for card, index in (CYCLE, SURROUND, ("neo4-039", 0), TWO[0])]

    def received_nothing(self, state, done, sides, occurs):
        """相手の対戦ポケモンは、ダメージのほかは何も受けない。選ぶ決定も出ない。"""
        before, after = state.players[1], done.players[1]
        events = [dict(e) for e in done.log[len(state.log):]]
        flips = [e["result"] for e in events if e["kind"] == "coin_flip"]
        self.assertEqual((flips, done.decision, done.current_player), ([s.value for s in sides], None, 1))
        self.assertEqual((after.active.pokemon_id, after.active.energy, [p.pokemon_id for p in after.bench], [p.energy for p in after.bench]),
                         (before.active.pokemon_id, before.active.energy, [p.pokemon_id for p in before.bench], [p.energy for p in before.bench]))
        self.assertEqual((after.active.conditions.poison, after.active.conditions.exclusive, after.active.persistent_effects), (None, None, before.active.persistent_effects))
        self.assertEqual((any(e["kind"] == "effect_prevented" for e in events), len(records(done, self.CONV))), (occurs, 1))
        self.assertEqual(retreat_cost(done, 1), retreat_cost(state, 1))
        self.audited(done)

    def test_all_fifteen_attacks(self):
        scenes = [(attack, (side,), side is HD or attack in BOTH) for attack in ONE for side in (HD, TL)]
        scenes += [(attack, sides, sides == (HD, HD) if attack == TWO[0] else HD in sides) for attack in TWO for sides in ((HD, HD), (HD, TL), (TL, HD), (TL, TL))]
        self.assertEqual(len({attack for attack, _, _ in scenes}), 15)
        for attack, sides, occurs in scenes:
            with self.subTest(attack=attack, sides=[s.value for s in sides]):
                state = board(tr(138), attack, *sides)
                self.received_nothing(state, apply_command(state, UseAttack(0, attack[1])), sides, occurs)

    def test_surround_deals_damage_and_the_pokemon_can_retreat(self):
        for side in (HD, TL):
            state = apply_command(board(tr(138), SURROUND, side), UseAttack(0, 1))
            self.assertEqual(state.players[1].active.damage, 20)
            cost = tuple(state.players[1].active.energy)[:POOL.get(SUICUNE).retreat_cost]
            done = apply_command(state, Retreat(1, cost, state.players[1].bench[0].card))
            self.assertEqual(done.players[1].active.card, state.players[1].bench[0].card)

    def test_other_protection(self):
        """［ニュートラルシールド］のミュウ（進化ポケモンのワザ）。ダメージも受けない。"""
        for attack in (CYCLE, SURROUND, ("neo4-039", 0)):
            for side in (HD, TL):
                with self.subTest(attack=attack, side=side):
                    make = lambda key: board(key, attack, side, defender={"card": MEW, "energy": [P]})
                    with self.assertRaises(UnsupportedError) as raised:
                        apply_command(make(tr(137)), UseAttack(0, attack[1]))
                    self.assertEqual(raised.exception.code, HC3)
                    state = make(tr(138))
                    done = apply_command(state, UseAttack(0, attack[1]))
                    self.assertEqual(done.players[1].active.damage, 0)
                    self.received_nothing(state, done, (side,), side is HD or attack in BOTH)

    def test_coins_that_also_decide_other_things_still_stop(self):
        """控えのエネルギーカード（スーパーデストロイ・やきつくす）・自分の回復（ふしぎなかおり）・ダメージの量もいっしょに決めるコイン。"""
        scenes = [(lambda key: board(key, ("PMCG5-032", 1), HD), UseAttack(0, 1)), (lambda key: board(key, ("neo3-023", 1), HD), UseAttack(0, 1)),
                  (lambda key: board(key, ("SI-008", 0), HD, HD, defender={"card": SUICUNE, "damage": 10}), UseAttack(0, 0)),
                  (lambda key: T134.quickened(key, {"card": T126.GRIMER, "energy": [H.GRASS] * 2}, HD), UseAttack(1, 1))]
        for number, (make, command) in enumerate(scenes):
            with self.subTest(number=number), self.assertRaises(UnsupportedError) as raised:
                apply_command(make(tr(138)), command)
            self.assertEqual(raised.exception.code, HC3)

    def test_unprotected_targets_are_unchanged(self):
        for name, defender in (("plain", {"card": H.CHANSEY, "energy": [W, W]}), ("asleep", {"card": SUICUNE, "energy": [W, W], "sleep": True})):
            for attack in (CYCLE, SURROUND, ("neo4-039", 0)):
                for side in (HD, TL):
                    with self.subTest(name=name, attack=attack, side=side):
                        done = [apply_command(board(tr(n), attack, side, defender=defender), UseAttack(0, attack[1])) for n in (137, 138)]
                        self.assertEqual(*([dict(e) for e in s.log] for s in done))
                        self.assertEqual(*(s.decision and (s.decision.kind, s.decision.options) for s in done))

    def test_earlier_sites_are_the_same(self):
        scenes = [(T104.board, UseAttack(0, 0)), (T126.board, UseAttack(1, 0)), (T134.board, UseAttack(0, 1))]
        scenes += [(lambda key, scene=scene: T21.board(scene, key), UseAttack(0, T21.SCENES[scene][0][1])) for scene in T21.SCENES]
        for make, command in scenes:
            done = [apply_command(make(tr(n)), command) for n in (137, 138)]
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in s.log] for s in done]
            self.assertEqual(*logs)
            self.assertEqual(s2a_problems(done[1]), [])
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def game(self, attack, side):
        """正式な対戦開始からの局: スイクンに「エナジーサイクル」・「とりかこむ」を使う。"""
        card, index = attack
        base, need = below(card)[0], len(POOL.get(card).attacks[index].cost)
        g = Game((deck({base: 4, card: 4, P: 30}), deck({SUICUNE: 4, H.RATTATA: 4})), ((base, card, *(P,) * need), (SUICUNE, H.RATTATA, W)), conventions="CS-KYUURA-PLAY-TR138@1")
        g.place(0, base).place(1, SUICUNE, (H.RATTATA,)).start().attach(0, P).end().attach(1).end().evolve(0, card)
        if need > 1:
            g.attach(0, P)
        g.state = H.with_coin_results(g.state, side)
        return g.do(UseAttack(0, index)).do(EndTurn(1)).state

    def test_log_audit_from_the_start(self):
        for attack in (CYCLE, SURROUND):
            for side in (HD, TL):
                with self.subTest(attack=attack, side=side):
                    done = self.game(attack, side)
                    self.assertEqual(len(records(done, self.CONV)), 1)
                    self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(138), CYCLE, HD), UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        pid, source = done.players[1].active.pokemon_id, f"{XATU}#0"
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        coin = lambda **fields: lambda log: log[position(log, kind="coin_flip")].update(fields)
        moved = lambda log: log.insert(position(log, kind="effect_prevented") + 1, {"kind": "move_energy", "turn": log[position(log, kind="effect_prevented")]["turn"], "player": 1, "effect": source, "from_pokemon_id": pid})
        for label, change in (("player", edit(player=1)), ("owner", edit(target_owner=0)), ("source", edit(source=f"{HAUNTER}#1")), ("pokemon", edit(pokemon_id=99)), ("no_coin", lambda log: log.pop(position(log, kind="coin_flip"))),
                              ("count", coin(count=2)), ("tails", coin(result="tails")), ("not_voided", lambda log: log.pop(position(log, kind="effect_prevented"))), ("moved", moved)):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
