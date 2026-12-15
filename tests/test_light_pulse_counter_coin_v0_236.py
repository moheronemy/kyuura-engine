"""v0.236: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、コインで相手にダメージカウンターをのせる 3 登録のワザを使う（docs/light-pulse-counter-coin-v0.236.md。v0.228〜v0.235 と同じ、カード文面に基づく実装解釈。
当時の直接裁定は未確認）。0.235.0 ではどれも HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- ［ライフダウン］GD6-003#0・PMCG6-047#0（``CountersToRemainingHp``。この要素のコイン 1 枚）: コインを投げ、「おもて」でも残り HP を 10 にするダメージカウンターを防ぐ。
  すでに残り HP が 10 なら、今までどおりコインを投げ、のせない
- ［サイキックダメージ］neo3-036#0（``OpponentCountersByHeads``。コイン 3 枚）: コインを 3 枚投げ、「おもて」が 1 枚以上でもダメージカウンターを防ぐ
- ダメージカウンターをのせることはワザのダメージではない（「ダメージ以外の効果」）。守りなしでは今までどおり（文面どおりの数をのせ、HP 以上ならきぜつ）。
  ［ニュートラルシールド］は進化ポケモンの［ライフダウン］で HC3 のまま
"""
from __future__ import annotations

import inspect
import re
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
P, F, DCE = "PMCG1-101", "PMCG1-102", "PMCG1-096"
DRAGONITE, DRAGONAIR, DRATINI, MEW = "neo4-094", "neo4-093", "PMCG1-065", "PR1-005"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"

LIFE_DOWN = {  # ［ライフダウン］（ナツメのユンゲラー。1 進化）
    "GD6-003#0": {"card": "GD6-003", "energy": [P], "evolved_from": "PMCG6-043"},
    "PMCG6-047#0": {"card": "PMCG6-047", "energy": [P], "evolved_from": "PMCG6-043"},
}
PSYCHIC = {"card": "neo3-036", "energy": [P]}  # ［サイキックダメージ］（セレビィ。たね）


def board(attacker, kind="guard", coins=(H,), damage=20):
    """主体 1 の対戦ポケモン（guard: 番 6 に［ひかりのはどう］を使うやさしいカイリュー（HP 100）、none: 使わずに番を終えるカイリュー、neutral: ミュウ）のダメージは
    ``damage``。番 7 に主体 0 がワザ 0 を使う。コインは ``coins``、そのあとは「うら」。"""
    defender = {"card": MEW, "energy": [P, DCE]} if kind == "neutral" else {"card": DRAGONITE, "energy": [F, F, DCE], "evolved_from": [DRATINI, DRAGONAIR],
                                                                            "damage": damage}
    st = build_test_state([{"active": attacker, "bench": [RATTATA, RATTATA], "deck": [RATTATA] * 6},
                           {"active": defender, "bench": [RATTATA], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *coins, *([T] * 6))
    return settle(apply_command(st, UseAttack(1, 0)) if kind == "guard" else apply_command(st, EndTurn(1)))


def settle(state, apply=apply_command, **kw):
    while state.decision is not None and state.decision.player == state.current_player:
        d = state.decision
        state = apply(state, ResolveDecision(d.player, d.id, tuple(d.options[:max(1, d.min_choices)])), **kw)
    return state


def attack(state, apply=apply_command, **kw):
    new = settle(apply(state, UseAttack(0, 0), **kw), apply, **kw)
    return new, [dict(e) for e in new.log[len(state.log):]]


def coins(events):
    return [e["result"] for e in events if e["kind"] == "coin_flip" and e["source"] == "attack"]


def kinds(events, kind):
    return [e for e in events if e["kind"] == kind]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


class GuardedTest(unittest.TestCase):
    def test_life_down_coin_and_counters_prevented(self):
        for rid, attacker in LIFE_DOWN.items():
            for damage in (20, 90):  # 90: すでに残り HP 10（コインは投げ、のせない。防ぐ記録もない）
                for side in (H, T):
                    with self.subTest(rid=rid, damage=damage, side=side):
                        st = board(attacker, coins=(side,), damage=damage)
                        guard = st.players[1].active
                        done, ev = attack(st)
                        self.assertEqual(coins(ev), [side.value])
                        self.assertEqual([(e["pokemon_id"], e["element"]) for e in kinds(ev, "effect_prevented")],
                                         [(guard.pokemon_id, "damage_counters")] if side is H and damage == 20 else [])
                        self.assertEqual((kinds(ev, "place_damage_counters"), kinds(ev, "damage")), ([], []))
                        self.assertEqual(done.players[1].active.damage, damage)
                        self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_psychic_damage_three_coins_and_counters_prevented(self):
        for flips in ((H, H, H), (H, T, T), (T, T, T)):
            for damage in (20, 90):  # 90: 3 個のせればきぜつするが、のせない
                with self.subTest(flips=flips, damage=damage):
                    st = board(PSYCHIC, coins=flips, damage=damage)
                    done, ev = attack(st)
                    self.assertEqual(coins(ev), [side.value for side in flips])
                    self.assertEqual(len(kinds(ev, "effect_prevented")), 1 if H in flips else 0)
                    self.assertEqual((kinds(ev, "place_damage_counters"), kinds(ev, "knock_out")), ([], []))
                    self.assertEqual(done.players[1].active.damage, damage)
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_preflight_modes_match_direct(self):
        for attacker, flips in [(a, (H,)) for a in LIFE_DOWN.values()] + [(PSYCHIC, (H, T, H))]:
            with self.subTest(card=attacker["card"]):
                st = board(attacker, coins=flips)
                direct, _ = attack(st)
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(full(attack(st, apply_kernel, preflight=mode)[0]), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_life_down_places_counters_to_ten(self):
        for rid, attacker in LIFE_DOWN.items():
            for damage, counters in ((20, 7), (0, 9), (90, 0)):
                with self.subTest(rid=rid, damage=damage):
                    done, ev = attack(board(attacker, "none", coins=(H,), damage=damage))
                    self.assertEqual(coins(ev), ["heads"])
                    self.assertEqual([e["counters"] for e in kinds(ev, "place_damage_counters")], [counters] if counters else [])
                    self.assertEqual(done.players[1].active.damage, 90)
            with self.subTest(rid=rid, side=T):
                done, ev = attack(board(attacker, "none", coins=(T,)))
                self.assertEqual((coins(ev), kinds(ev, "place_damage_counters")), (["tails"], []))

    def test_psychic_damage_places_heads_and_knocks_out(self):
        for flips, heads in (((H, H, H), 3), ((H, T, T), 1), ((T, T, T), 0)):
            with self.subTest(flips=flips):
                done, ev = attack(board(PSYCHIC, "none", coins=flips))
                self.assertEqual([e["counters"] for e in kinds(ev, "place_damage_counters")], [heads] if heads else [])
                self.assertEqual(done.players[1].active.damage, 20 + 10 * heads)
        done, ev = attack(board(PSYCHIC, "none", coins=(H, H, H), damage=80))  # 3 個で HP 以上: きぜつし、サイドを取る
        order = [e["kind"] for e in ev if e["kind"] in ("coin_flip", "place_damage_counters", "knock_out", "take_prize")]
        self.assertEqual(order, ["coin_flip", "coin_flip", "coin_flip", "place_damage_counters", "knock_out", "take_prize"])
        self.assertIsNone(done.players[1].active)


class ExcludedTest(unittest.TestCase):
    def test_neutral_shield_hc3_unchanged(self):
        for rid, attacker in LIFE_DOWN.items():  # 進化ポケモンのワザ
            with self.subTest(rid=rid):
                st = board(attacker, "neutral")
                before = full(st)
                for mode in (None, *PREFLIGHT_MODES):
                    if mode is None:
                        code = code_of(self, lambda: apply_command(st, UseAttack(0, 0)))
                    else:
                        code = code_of(self, lambda: apply_kernel(st, UseAttack(0, 0), preflight=mode))
                    self.assertEqual(code, HC3)
                self.assertEqual(full(st), before)
        state, command = neutral_shield_hc3_board(0)
        self.assertEqual(code_of(self, lambda: apply_command(with_coin_results(state, H), command)), HC3)

    def test_the_path_is_shared_code(self):
        self.assertIn("light_pulse_effect_coin_path", inspect.getsource(PR.CountersToRemainingHp.run))
        self.assertIn("light_pulse_effect_coin_path", inspect.getsource(PR.OpponentCountersByHeads.run))
        sources = [inspect.getsource(PR.CountersToRemainingHp.light_pulse_effect_coin_path), inspect.getsource(PR.OpponentCountersByHeads.light_pulse_effect_coin_path),
                   inspect.getsource(PR._light_pulse_own_coin_path)]
        self.assertIn("_light_pulse_lock_coin_path", sources[0])
        self.assertIn("_light_pulse_own_coin_path", sources[1])
        self.assertIn("_light_pulse_own_coin_path", inspect.getsource(PR._light_pulse_lock_coin_path))
        for source in sources:
            self.assertIsNone(re.search(r'"(?:PMCG|PR|neo|ES|QSG|GD)\d*-\d+"', source))  # カード ID で分けない


if __name__ == "__main__":
    unittest.main()
