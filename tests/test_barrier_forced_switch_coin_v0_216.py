"""v0.216: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、コインで相手の対戦ポケモンを入れ替えるワザの残り 7 つを使うとき、宣言を受け付けて通常どおりコインを投げる
（v0.38〜v0.215 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。入れ替えになる面でも、バリアーが入れ替えを防ぐので入れ替えの決定を出さず、相手の対戦ポケモンはそのまま。
（docs/barrier-forced-switch-coin-v0.216.md。``ForceSwitch.barrier_effect_coin_path``・``Coin.barrier_whole_coin_path``。カード文面に基づく処理。当時の直接裁定は未確認）

- この要素のコインが入れ替えだけを決める: ブルー（neo1-061）の［ほえる］（選ぶのは相手）・わるいペルシアン（PMCG4-048・PR1-019）の［ゆうわく］（選ぶのはワザを使ったプレイヤー。
  相手に控えがいなければ使えない）・アーボック（PMCG3-004）の［いかくこうげき］（先にダメージ 10。バリアーが防ぐ今までの処理のあとにコイン。選ぶのは相手）
- ワザ全体のコインの面で、追加のダメージか入れ替え（ケンタロス（ES3-034）の［ふんだりけったり］・スイクン（PF3-006）の［クリスタルウェーブ］）、手札にもどすか入れ替え
  （わるいドンファン（neo4-078）の［すくいなげ］。相手に控えがいなければ失敗する）。どちらの面も相手の対戦ポケモンへの処理なので、バリアーがダメージと効果を防ぐ
- 相手に控えがいないときは今までどおり（［ほえる］・［いかくこうげき］はコインを投げない。［ふんだりけったり］・［クリスタルウェーブ］はバリアーの相手なら、コインが追加のダメージだけを
  決めるので ``UNRESOLVED_PREVENTED_COIN_DAMAGE``）
- バリアーでない無効（ミュウの［ニュートラルシールド］）は HC3 のまま
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, IllegalActionError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, G, W, F = "PMCG1-101", "PMCG1-097", "PMCG1-099", "PMCG1-102"
MEWTWO = "PMCG1-050"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
OPPONENT, ATTACKER = 1, 0
# 名前: (攻撃するポケモン, 入れ替えを選ぶ主体, 入れ替えの面, バリアーの相手への公開の記録（面ごと。attack のあと）)
TARGETS = {
    "roar": ({"card": "neo1-061", "energy": [F]}, OPPONENT, H, {H: ["coin_flip", "effect_prevented"], T: ["coin_flip"]}),
    "fascinate_a": ({"card": "PMCG4-048", "energy": [F], "evolved_from": "PMCG4-047"}, ATTACKER, H, {H: ["coin_flip", "effect_prevented"], T: ["coin_flip"]}),
    "fascinate_b": ({"card": "PR1-019", "energy": [F], "evolved_from": "PMCG4-047"}, ATTACKER, H, {H: ["coin_flip", "effect_prevented"], T: ["coin_flip"]}),
    "terror_strike": ({"card": "PMCG3-004", "energy": [G], "evolved_from": "PMCG3-001"}, OPPONENT, H,
                      {H: ["damage_prevented", "coin_flip", "effect_prevented"], T: ["damage_prevented", "coin_flip"]}),
    "stomp_kick": ({"card": "ES3-034", "energy": [F, F]}, OPPONENT, T,
                   {H: ["coin_flip", "damage_prevented"], T: ["coin_flip", "damage_prevented", "effect_prevented"]}),
    "crystal_wave": ({"card": "PF3-006", "energy": [W, W, W]}, OPPONENT, T,
                     {H: ["coin_flip", "damage_prevented"], T: ["coin_flip", "damage_prevented", "effect_prevented"]}),
    "tusk_toss": ({"card": "neo4-078", "energy": [F, F], "evolved_from": "neo4-072"}, OPPONENT, T,
                  {H: ["coin_flip", "effect_prevented"], T: ["coin_flip", "effect_prevented"]}),
}


def board(attacker, *, barrier=True, bench=True):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]},
                           {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20 if barrier else 0}, "bench": [RATTATA] if bench else []}],
                          current_player=1, turn_number=6)
    if not barrier:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def attack(state, side, apply=apply_command, **kw):
    """ワザを使い、入れ替えの決定（選ぶ主体はエンジンが出すとおり）に最初の選択肢で答える（同じ適用の関数で）。答えた主体の並びも返す。"""
    st = with_coin_results(state, side, side)
    new = apply(st, UseAttack(0, 0), **kw)
    choosers = []
    while new.decision is not None and new.decision.kind == "forced_switch":
        choosers.append(new.decision.player)
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (new.decision.options[0],)), **kw)
    return st, new, choosers


def card_id(state, pokemon):
    return state.cards[pokemon.card].card_id


def kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class BarrierForcedSwitchCoinTest(unittest.TestCase):
    def test_barrier_prevents_the_switch_on_both_sides(self):
        for name, (attacker, _, _, expected) in TARGETS.items():
            for side in (H, T):
                with self.subTest(name=name, side=side):
                    st, after, choosers = attack(board(attacker), side)
                    ks = kinds(st, after)
                    self.assertEqual(ks[:1 + len(expected[side])], ["attack", *expected[side]])
                    self.assertEqual(ks.count("coin_flip"), 1)
                    self.assertEqual(choosers, [])
                    for kind in ("forced_switch", "damage", "return_in_play_to_hand", "attack_failed"):
                        self.assertNotIn(kind, ks)
                    self.assertEqual((card_id(after, after.players[1].active), after.players[1].active.damage), (MEWTWO, 20))
                    self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_without_barrier_the_printed_player_chooses(self):
        for name, (attacker, chooser, switch_side, _) in TARGETS.items():
            for side in (H, T):
                with self.subTest(name=name, side=side):
                    st, after, choosers = attack(board(attacker, barrier=False), side)
                    ks = kinds(st, after)
                    if side is switch_side:
                        self.assertEqual(choosers, [chooser])
                        self.assertIn("forced_switch", ks)
                        self.assertEqual(card_id(after, after.players[1].active), RATTATA)
                    else:
                        self.assertEqual(choosers, [])
                        self.assertNotIn("forced_switch", ks)
                    if name == "tusk_toss" and side is H:
                        self.assertIn("return_in_play_to_hand", ks)
                    if name in ("terror_strike", "stomp_kick", "crystal_wave"):
                        damage = [e["amount"] for e in after.log[len(st.log):] if e["kind"] == "damage"]
                        self.assertEqual(damage, [{"terror_strike": 10, "stomp_kick": 20, "crystal_wave": 30}[name] + (10 if side is H and name != "terror_strike" else 0)])
                        before_switch = ks.index("forced_switch") if "forced_switch" in ks else len(ks)
                        self.assertLess(ks.index("damage"), before_switch)  # ダメージのあとに入れ替え

    def test_without_a_bench_is_unchanged(self):
        expected = {"roar": ("accepted", False), "terror_strike": ("accepted", False), "tusk_toss": ("failed", False),
                    "fascinate_a": ("NO_OPPONENT_BENCH", None), "fascinate_b": ("NO_OPPONENT_BENCH", None)}
        for name, (attacker, _, _, _) in TARGETS.items():
            for barrier in (True, False):
                with self.subTest(name=name, barrier=barrier):
                    state = board(attacker, barrier=barrier, bench=False)
                    try:
                        st, after, _ = attack(state, H)
                    except (EngineError, IllegalActionError) as ex:
                        code = getattr(ex, "code", None)
                        if name in ("stomp_kick", "crystal_wave"):
                            self.assertTrue(barrier)
                            self.assertEqual(code, "UNRESOLVED_PREVENTED_COIN_DAMAGE")  # コインが追加のダメージだけを決める（今までどおり）
                        else:
                            self.assertEqual(code, expected[name][0])
                        continue
                    ks = kinds(st, after)
                    self.assertNotIn("forced_switch", ks)
                    if name in ("stomp_kick", "crystal_wave"):
                        self.assertFalse(barrier)
                        self.assertEqual(ks[:3], ["attack", "coin_flip", "damage"])
                    else:
                        self.assertNotIn("coin_flip", ks)
                        self.assertEqual("attack_failed" in ks, expected[name][0] == "failed")

    def test_every_preflight_mode_matches_the_direct_command(self):
        for name, (attacker, _, _, _) in TARGETS.items():
            for barrier in (True, False):
                state = board(attacker, barrier=barrier)
                for side in (H, T):
                    _, direct, _ = attack(state, side)
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(name=name, barrier=barrier, side=side, mode=mode):
                            self.assertEqual(full(attack(state, side, apply=apply_kernel, preflight=mode)[1]), full(direct))

    def test_sticky_hand_regression(self):
        """［ベトベトハンド］（v0.215）: 入れ替えを防がれればどくにしない。入れ替えたら、出たポケモンだけをどくにする。"""
        grimer = {"card": "PMCG6-007", "energy": [G]}
        _, after, _ = attack(board(grimer), H)
        self.assertFalse(any(p.conditions.poison is not None for p in after.players[1].in_play()))
        st, after, choosers = attack(board(grimer, barrier=False), H)
        self.assertEqual(choosers, [ATTACKER])
        self.assertEqual({card_id(after, p): p.conditions.poison is not None for p in after.players[1].in_play()}, {RATTATA: True, MEWTWO: False})


class ScopeTest(unittest.TestCase):
    def test_other_void_still_hc3_without_changing_the_state(self):
        state, command = neutral_shield_hc3_board(0)
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode), self.assertRaises(EngineError) as caught:
                apply_kernel(with_coin_results(state, H), command, preflight=mode)
            self.assertEqual(caught.exception.code, HC3)
        self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        local, whole = {}, {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            name = type(effect).__name__
            for switch in (x for x in elements if isinstance(x, PR.ForceSwitch) and x.local_coin is not None):
                local[name] = local.get(name, 0) + 1
            coins = [x for x in elements if isinstance(x, PR.Coin)]
            others = [x for x in elements if coins and x is not coins[0]]
            if (coins and all(PR._whole_coin_barrier_element(x, coins[0].name) or PR._whole_coin_barrier_move(x, coins[0].name) for x in others)
                    and any(isinstance(x, (PR.ForceSwitch, PR.ReturnOpponentToHand)) for x in others)):
                whole[name] = whole.get(name, 0) + 1
        self.assertEqual(local, {"ForceSwitchOnHeadsWithoutDamage": 1, "SwitchOpponentActiveOnHeads": 2, "DamageThenForceSwitchOnHeads": 1,
                                 "CoinSwitchOpponentThenStatus": 1})
        self.assertEqual(whole, {"CoinBonusDamageElseForceSwitch": 2, "CoinReturnOpponentToHandElseForceSwitch": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        cards = [MEWTWO, *(attacker["card"] for attacker, _, _, _ in TARGETS.values())]
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in cards:
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
