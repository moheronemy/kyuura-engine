"""v0.226: フシギソウ（SI-008）の［ふしぎなかおり］を、やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる
「ダメージ以外の効果」を受けない(ダメージは受ける)。」）で守られたポケモンのいる相手に使う（docs/heal-light-pulse-guard-v0.226.md。カード文面に基づく実装解釈。当時の直接裁定は未確認）。

- とりのぞく先がどれも守られている: 0.225.0 では HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。0.226.0 はバリアーと同じに、コインを投げ（使ったプレイヤー → 相手）、相手の
  「おもて」の回復は決定を出さずに防ぐ（``effect_prevented``）
- 守られたポケモンと守られていないカウンターののったポケモンがいる（混在）: 先は守られていないものだけ（``E.heal_barrier_excluded``。表と決定の確かめが同じ関数）。守られたポケモンを
  先に入れた表の決定に答えても受け付けない
- 守りなし・ワザを使ったプレイヤー自身の回復・［ニュートラルシールド］の HC3 は変えない
"""
from __future__ import annotations

import dataclasses
import inspect
import unittest

from kyuura_engine import EndTurn, ResolveDecision, StateIntegrityError, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError
from kyuura_engine.persistent import attack_effect_guard
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, F = "PMCG1-097", "PMCG1-102"
DRAGONITE = {"card": "neo4-094", "energy": [F, F, F], "damage": 20, "evolved_from": ["PMCG1-065", "neo4-093"]}
DAMAGED = [{"card": RATTATA, "damage": 20}, {"card": RATTATA, "damage": 10}]
CLEAN = [{"card": RATTATA}]
COINS = ((H, H), (H, T), (T, H), (T, T))


def board(guard, bench, *coins):
    """主体 1 のやさしいカイリュー（ダメージ 20）が番 6 に［ひかりのはどう］を使い（guard）、または使わずに番を終え、主体 0 のフシギソウ（ダメージ 40）の番 7。"""
    ivysaur = {"card": "SI-008", "energy": [G], "evolved_from": "PMCG1-001", "damage": 0 if guard else 40}
    st = build_test_state([{"active": ivysaur, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": DRAGONITE, "bench": bench, "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *coins)
    return apply_command(st, UseAttack(1, 0) if guard else EndTurn(1))


def to_opponent(st, apply=apply_command, **kw):
    """ワザを使い、使ったプレイヤーの配分ははじめの組で答え、相手の配分の決定（なければ終わった状態）まで進める。"""
    new = apply(st, UseAttack(0, 0), **kw)
    while new.decision is not None and new.decision.player == 0:
        new = apply(new, ResolveDecision(0, new.decision.id, (new.decision.options[0],)), **kw)
    return new


def events(before, after, kind):
    return [dict(e) for e in after.log[len(before.log):] if e["kind"] == kind]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class AllGuardedTest(unittest.TestCase):
    def test_coins_are_flipped_and_the_heal_is_prevented(self):
        for coins in COINS:
            with self.subTest(coins=coins):
                st = board(True, CLEAN, *coins)
                dragonite = st.players[1].active
                self.assertIsNotNone(attack_effect_guard(st, dragonite))
                done = to_opponent(st)
                self.assertEqual([(e["player"], e["result"]) for e in events(st, done, "coin_flip")], [(0, coins[0].value), (1, coins[1].value)])
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                prevented = [(e["pokemon_id"], e["element"]) for e in events(st, done, "effect_prevented")]
                self.assertEqual(prevented, [(dragonite.pokemon_id, E.HEAL_ELEMENT)] if coins[1] is H else [])
                self.assertEqual(done.players[1].active.damage, 20)
                own = [(e["player"], e["counters"]) for e in events(st, done, "attack_heal")]
                self.assertEqual(own, [(0, 3)] if coins[0] is H else [])
                self.assertEqual(done.players[0].active.damage, 10 if coins[0] is H else 40)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for coins in COINS:
            st = board(True, CLEAN, *coins)
            direct = to_opponent(st)
            for mode in PREFLIGHT_MODES:
                with self.subTest(coins=coins, mode=mode):
                    self.assertEqual(full(to_opponent(st, apply_kernel, preflight=mode)), full(direct))


class MixedTest(unittest.TestCase):
    def test_the_guarded_pokemon_is_not_a_target(self):
        for coins in ((T, H), (H, H)):
            with self.subTest(coins=coins):
                st = board(True, DAMAGED, *coins)
                p1 = st.players[1]
                at = to_opponent(st)
                self.assertEqual([e["result"] for e in events(st, at, "coin_flip")], [c.value for c in coins])  # 使ったプレイヤー → 相手
                d = at.decision
                self.assertEqual((d.kind, d.player), ("heal_allocation", 1))
                heal = d.context_value("heal")
                self.assertEqual((tuple(heal[0]), tuple(heal[1])), ((p1.bench[0].pokemon_id, p1.bench[1].pokemon_id), (2, 1)))
                table = tuple(d.context_value("table"))
                self.assertEqual(table, E.heal_allocations((2, 1), 3))
                self.assertEqual([(e["pokemon_id"], e["element"]) for e in events(st, at, "effect_prevented")], [(p1.active.pokemon_id, E.HEAL_ELEMENT)])
                done = apply_command(at, ResolveDecision(1, d.id, (table.index((2, 1)),)))
                self.assertEqual([p.damage for p in done.players[1].in_play()], [20, 0, 0])
                self.assertEqual([(e["pokemon_id"], e["counters"]) for e in events(at, done, "attack_heal")],
                                 [(p1.bench[0].pokemon_id, 2), (p1.bench[1].pokemon_id, 1)])
                self.assertEqual((done.decision, done.current_player), (None, 1))

    def test_an_answer_for_the_guarded_pokemon_is_refused(self):
        st = board(True, DAMAGED, T, H)
        at = to_opponent(st)
        d = at.decision
        before = full(at)
        with self.assertRaises(EngineError):
            apply_command(at, ResolveDecision(1, d.id, (len(d.options),)))  # 表にない組
        # 守られたやさしいカイリューも先に入る表（0.225.0 の表）の決定: 決定の確かめが受け付けない
        every = tuple(at.players[1].in_play())
        caps = (2, 2, 1)
        table = E.heal_allocations(caps, 3)
        context = dict(d.context)
        context.update(heal=(tuple(p.pokemon_id for p in every), caps, 3, None), table=table, unresolved_choices=E.heal_zero_rows(table, caps, 3))
        forged = dataclasses.replace(at, decision=dataclasses.replace(d, options=tuple(range(len(table))), context=tuple(context.items())))
        with self.assertRaises(StateIntegrityError):
            apply_command(forged, ResolveDecision(1, d.id, (table.index((2, 1, 0)),)))
        self.assertEqual(full(at), before)

    def test_tails_for_the_opponent(self):
        for coins in ((H, T), (T, T)):
            with self.subTest(coins=coins):
                st = board(True, DAMAGED, *coins)
                done = to_opponent(st)
                self.assertIsNone(done.decision)
                self.assertEqual(events(st, done, "effect_prevented"), [])
                self.assertEqual([p.damage for p in done.players[1].in_play()], [20, 20, 10])
                self.assertEqual([(e["player"], e["counters"]) for e in events(st, done, "attack_heal")], [(0, 3)] if coins[0] is H else [])

    def test_every_preflight_mode_matches_the_direct_command(self):
        for coins in ((T, H), (H, H)):
            st = board(True, DAMAGED, *coins)
            at = to_opponent(st)
            for row in range(len(at.decision.options)):
                if row in at.decision.context_value("unresolved_choices", ()):
                    continue
                direct = apply_command(at, ResolveDecision(1, at.decision.id, (row,)))
                for mode in PREFLIGHT_MODES:
                    with self.subTest(coins=coins, row=row, mode=mode):
                        k = to_opponent(st, apply_kernel, preflight=mode)
                        k = apply_kernel(k, ResolveDecision(1, k.decision.id, (row,)), preflight=mode)
                        self.assertEqual(full(k), full(direct))


class EligibilityTest(unittest.TestCase):
    def test_same_eligibility_for_the_table_and_the_check(self):
        st = board(True, DAMAGED, T, H)
        at = to_opponent(st)
        eligible = tuple(p.pokemon_id for p in at.players[1].in_play() if p.damage >= 10 and not E.heal_barrier_excluded(at, 1, p))
        self.assertEqual(tuple(at.decision.context_value("heal")[0]), eligible)
        self.assertTrue(E.heal_barrier_excluded(at, 1, at.players[1].active))
        self.assertFalse(E.heal_barrier_excluded(at, 0, at.players[0].active))  # ワザを使ったプレイヤーの場には当てはめない
        self.assertIn("heal_barrier_excluded", inspect.getsource(E.EachPlayerCoinHealOwnField.decision_problems))
        self.assertIn("heal_barrier_excluded", inspect.getsource(PR.AllocateHeal.targets))
        self.assertEqual(PR.HEAL_EXCLUDED_VOIDS, ("barrier", "light_pulse"))

    def test_the_guard_works_only_on_the_opponents_next_turn(self):
        st = board(True, DAMAGED)
        dragonite = st.players[1].active
        guard = attack_effect_guard(st, dragonite)
        self.assertEqual(guard.active_turn, st.turn_number)
        self.assertTrue(E.heal_barrier_excluded(st, 1, dragonite))
        later = dataclasses.replace(st, turn_number=st.turn_number + 1, current_player=1)
        self.assertFalse(E.heal_barrier_excluded(later, 1, later.players[1].active))


class UnchangedTest(unittest.TestCase):
    def test_without_the_guard_every_damaged_pokemon_is_a_target(self):
        st = board(False, DAMAGED, T, H)
        at = to_opponent(st)
        self.assertEqual(tuple(at.decision.context_value("heal")[1]), (2, 2, 1))
        self.assertEqual(len(at.decision.context_value("heal")[0]), 3)
        self.assertEqual(events(st, at, "effect_prevented"), [])

    def test_neutral_shield_hc3_unchanged(self):
        state, command = neutral_shield_hc3_board(0)
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                with self.assertRaises(EngineError) as raised:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(raised.exception.code, "UNRESOLVED_PREVENTED_EFFECT_COIN")
        self.assertEqual(full(state), before)


if __name__ == "__main__":
    unittest.main()
