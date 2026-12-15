"""v0.211: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に残っていた HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）のうち、v0.204〜v0.210 と同じ解釈（バリアーで守られた
相手へのダメージと効果を防ぎ、ワザのコインと文面上独立した処理は通常どおり進める）で結果が決まる型を、まとめて受理にする（docs/barrier-remaining-hc3-v0.211.md。カード文面に
基づく処理。当時の直接裁定は未確認）。

- A 特別などく: この要素のコインのどくに、どくの量の指定がある（``poison_damage``・``poison_multiplier``。ツボツボの［どくどくエキス］の「ダメージカウンターの数が、2倍」など）。
  ``Status.barrier_effect_coin_path`` が外していた。バリアーはどくそのものを無効にする
- B ワザ全体のコイン（``Coin``）: ほかの要素がどれも、相手の対戦ポケモンへの、条件がないかこのコインの面で決まるダメージ（目安の数字・このコインの「おもて」の追加）と特殊状態
  （と、マヒの再付与の確かめ）だけ（``Coin.barrier_whole_coin_path``）。［しんけいどく］・［ねばりつく］・［とつぜんどく］・［オーロラウェーブ］・［フラッシュアイ］など
- 止まるまま（HC3）: ワザの成否のコイン（``FailOnTails``。［からではさむ］・［とげでつつく］・［でんじほう］）と、コインで入れ替える相手と新しい対戦ポケモンへのどく（［ベトベトハンド］）
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, G, W, L, FG, C = "PMCG1-101", "PMCG1-097", "PMCG1-099", "PMCG1-100", "PMCG1-102", "PMCG1-096"
MEWTWO = "PMCG1-050"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
SHUCKLE = {"card": "neo3-040", "energy": [G, G]}  # どくどくエキス（ダメージなし・「おもて」ならどく（ダメージカウンター 2 倍））
GLIGAR = {"card": "neo4-071", "energy": [FG, C]}  # しんけいどく（10・「おもて」ならどくとマヒ）
GRIMER = {"card": "PMCG4-004", "energy": [G, G]}  # ねばりつく（ワザ 1。10+・「おもて」なら 20 追加とマヒ）
ARBOK = {"card": "PMCG6-002", "energy": [G]}  # とつぜんどく（10・2 枚すべて「おもて」ならどくとこんらん）
SUICUNE = {"card": "neo3-021", "energy": [W, W, W]}  # オーロラウェーブ（30・2 枚すべてならマヒ、1 枚ならねむり）
HOOTHOOT = {"card": "neo4-098", "energy": [P, L, C]}  # フラッシュアイ（30・3 枚の「おもて」の数で 1 ねむり・2 こんらん・3 マヒ）
WEEDLE = {"card": "neo2-002", "energy": [G]}  # とげでつつく（成否のコイン）
KOGA_GRIMER = {"card": "neo1-061", "energy": [G]}  # v0.215（docs/barrier-switch-coin-v0.215.md）: ベトベトハンドもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、コインが入れ替えだけを決めるブルーのほえる（neo1-061）（名前は前の版のまま。ベトベトハンドの受理は tests/test_barrier_switch_coin_v0_215.py）


def board(attacker, *, barrier=True):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]},
                           {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20 if barrier else 0}, "bench": [RATTATA]}], current_player=1, turn_number=6)
    if not barrier:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def attack(state, index, *sides, apply=apply_command, **kw):
    st = with_coin_results(state, *sides)
    return st, apply(st, UseAttack(0, index), **kw)


def events(before, after):
    return [dict(e) for e in after.log[len(before.log):]]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


# (攻撃側, ワザ, コイン, バリアーなしでの相手の特殊状態, バリアーなしでの相手へのダメージ)
CASES = (
    (SHUCKLE, 0, (H,), ["poison"], []), (SHUCKLE, 0, (T,), [], []),
    (GLIGAR, 0, (H,), ["paralysis", "poison"], [10]), (GLIGAR, 0, (T,), [], [10]),
    (GRIMER, 1, (H,), ["paralysis"], [30]), (GRIMER, 1, (T,), [], [10]),
    (ARBOK, 0, (H, H), ["confusion", "poison"], [10]), (ARBOK, 0, (H, T), [], [10]),
    (SUICUNE, 0, (H, H), ["paralysis"], [30]), (SUICUNE, 0, (T, T), [], [30]),
    (HOOTHOOT, 0, (H, H, T), ["confusion"], [30]), (HOOTHOOT, 0, (H, H, H), ["paralysis"], [30]), (HOOTHOOT, 0, (T, T, T), [], [30]),
)


class BarrierRemainingHc3Test(unittest.TestCase):
    def test_coins_flip_and_barrier_prevents_damage_and_statuses(self):
        for attacker, index, sides, _, _ in CASES:
            with self.subTest(card=attacker["card"], sides=sides):
                st, after = attack(board(attacker), index, *sides)
                ev = events(st, after)
                self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip" and e["source"] == "attack"], [s.value for s in sides])
                self.assertEqual([e for e in ev if e["kind"] in ("damage", "special_condition")], [])
                mewtwo = after.players[1].active
                self.assertEqual((mewtwo.damage, mewtwo.conditions.names()), (20, ()))
                self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_without_barrier_as_printed(self):
        for attacker, index, sides, conditions, damage in CASES:
            with self.subTest(card=attacker["card"], sides=sides):
                st, after = attack(board(attacker, barrier=False), index, *sides)
                ev = events(st, after)
                self.assertEqual([e["amount"] for e in ev if e["kind"] == "damage"], damage)
                self.assertEqual(sorted(e["condition"] for e in ev if e["kind"] == "special_condition"), conditions)
        _, after = attack(board(SHUCKLE, barrier=False), 0, H)
        self.assertEqual(after.players[1].active.conditions.poison.multiplier, 2)  # どくのダメージカウンターは 2 倍

    def test_every_preflight_mode_matches_the_direct_command(self):
        for attacker, index, sides, _, _ in CASES:
            state = board(attacker)
            _, direct = attack(state, index, *sides)
            for mode in PREFLIGHT_MODES:
                with self.subTest(card=attacker["card"], sides=sides, mode=mode):
                    self.assertEqual(full(attack(state, index, *sides, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_failure_and_switch_coins_still_hc3_without_changing_the_state(self):
        # v0.214（docs/barrier-failure-coin-v0.214.md）: 成否のコインもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例はキョウのベトベターのベトベトハンド（PMCG6-007）（成否のコインの受理は tests/test_barrier_failure_coin_v0_214.py）
        # v0.216（docs/barrier-forced-switch-coin-v0.216.md）: ほえる（入れ替えだけのコイン）もバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、バリアーでない無効（わるいペルシアンのゆうわくを、ミュウの［ニュートラルシールド］に。tests.helpers.neutral_shield_hc3_board）
        for state, command in (neutral_shield_hc3_board(0),):
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_affected_registrations(self):
        special, whole = {}, {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            name = type(effect).__name__
            if any(isinstance(x, PR.Status) and x.target == PR.OPP and x.local_coin is not None and (x.poison_damage is not None or x.poison_multiplier != 1)
                   for x in elements):
                special[name] = special.get(name, 0) + 1
            for coin in (x for x in elements if isinstance(x, PR.Coin) and x.per_attached is None and not x.per_opponent_energy and x.per_own_typed is None
                         and x.per_pokemon is None):
                others = [x for x in elements if x is not coin]
                if all(PR._whole_coin_barrier_element(x, coin.name) for x in others) and any(isinstance(x, PR.Status) for x in others):
                    whole[name] = whole.get(name, 0) + 1
        self.assertEqual(special, {"SpecialPoisonOnHeadsWithoutDamage": 1, "DamageThenSpecialPoisonOnHeads": 2, "ToxicPoisonOnHeadsWithoutDamage": 1})
        self.assertEqual(whole, {"DamageThenPoisonAndParalyzeOnHeads": 3, "DamageThenPoisonAndConfuseOnHeads": 1, "CoinBonusDamageAndParalyze": 3,
                                 "DamageThenPoisonAndConfuseOnAllHeads": 1, "DamageThenConfuseOnAnyHeads": 1, "DamageThenPoisonAndStatusByTwoCoins": 1,
                                 "CoinBonusDamageAndConfuse": 2, "DamageThenParalyzeOrSleepByTwoCoins": 1, "CoinBonusOnHeadsElseParalyze": 1,
                                 "ThreeCoinsStatusByHeads": 1,
                                 # v0.212（docs/barrier-coin-count-status-v0.212.md）: 「おもて」の数 × 20 のダメージ（HeadsOfCoin）の 2 つも同じ経路
                                 "CoinsTimesDamageThenConfuseIfAtLeast": 1, "CoinsTimesDamageThenParalyzeIfAtLeast": 1,
                                 # v0.213（docs/barrier-retreat-lock-coin-v0.213.md）: 「うら」でにげるの効果のワザ全体のコインの 2 つも同じ経路
                                 "DamageThenParalyzeOnHeadsElseRetreatCost": 1, "DamageThenSleepOnHeadsElseRetreatLock": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, "neo3-040", "neo4-071", "PMCG4-004", "PMCG6-002", "neo3-021", "neo4-098"):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
