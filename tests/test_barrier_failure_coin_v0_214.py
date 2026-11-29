"""v0.214: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、コインでワザの成否を決める 5 つのワザ（［からではさむ］2 版・［とげでつつく］・［でんじほう］・
［ヘッドプレス］）を使うとき、宣言を受け付けて通常どおりコインを投げる（v0.31〜v0.213 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。失敗の面ならワザは文面どおり失敗し、
成功の面ならバリアーがダメージと特殊状態を防ぐ（docs/barrier-failure-coin-v0.214.md。``FailOnTails.barrier_failure_coin_path``。カード文面に基づく処理。当時の直接裁定は未確認）。

- 範囲: 成否のコインのほかの要素がどれも、相手の対戦ポケモンへのダメージ（目安の数字）と特殊状態（と、マヒの再付与の確かめ）だけで、失敗しても処理する要素がないワザ
- 範囲の外: ダメージだけの成否のコイン（［ゴッドバード］など。``UNRESOLVED_PREVENTED_COIN_DAMAGE``）、自分・控え・エネルギーへの要素を含む成否のコイン、［ベトベトハンド］（HC3）
"""
from __future__ import annotations

import json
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
P, G, W, L, R, C = "PMCG1-101", "PMCG1-097", "PMCG1-099", "PMCG1-100", "PMCG1-098", "PMCG1-096"
MEWTWO = "PMCG1-050"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
CARDS = {c["id"]: c for c in json.loads((ROOT / "kyuura_engine" / "data" / "kyuura_cards.json").read_text(encoding="utf-8"))["cards"]}
BYNAME = {}
for _cid, _c in CARDS.items():
    if _c.get("pokemon"):
        BYNAME.setdefault(_c["name"]["ja"], _cid)


def evolved(card, energy):
    chain, c = [], CARDS[card]
    while c["pokemon"].get("evolves_from"):
        below = BYNAME[c["pokemon"]["evolves_from"]["ja"]]
        chain.insert(0, below)
        c = CARDS[below]
    spec = {"card": card, "energy": energy}
    if chain:
        spec["evolved_from"] = chain if len(chain) > 1 else chain[0]
    return spec


# (攻撃側, ワザ, 成功の面, 失敗の面, バリアーなしの成功の面のダメージ, 特殊状態)
TARGETS = (
    ({"card": "GD2-006", "energy": [W, C]}, 1, (H,), (T,), 20, "paralysis"),
    (evolved("PMCG3-018", [W, W]), 0, (H,), (T,), 30, "paralysis"),
    ({"card": "neo2-002", "energy": [G]}, 0, (H,), (T,), 20, "poison"),
    ({"card": "neo2-043", "energy": [L, C]}, 1, (H, H), (H, T), 50, "paralysis"),
    (evolved("neo2-051", [C, C]), 0, (H,), (T,), 20, "paralysis"),
)
KOGA_GRIMER = {"card": "neo1-061", "energy": [G]}  # v0.215（docs/barrier-switch-coin-v0.215.md）: ベトベトハンドもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、コインが入れ替えだけを決めるブルーのほえる（neo1-061）（名前は前の版のまま）
MOLTRES = {"card": "PMCG3-009", "energy": [R] * 4}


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


def kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class BarrierFailureCoinTest(unittest.TestCase):
    def test_success_side_is_prevented_by_barrier(self):
        for attacker, index, success, _, _, _ in TARGETS:
            with self.subTest(card=attacker["card"]):
                st, after = attack(board(attacker), index, *success)
                ks = kinds(st, after)
                self.assertEqual(ks[:3 + len(success)], ["attack"] + ["coin_flip"] * len(success) + ["damage_prevented", "effect_prevented"])
                self.assertNotIn("attack_failed", ks)
                mewtwo = after.players[1].active
                self.assertEqual((mewtwo.damage, mewtwo.conditions.names()), (20, ()))
                self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_failure_side_fails_as_printed(self):
        for attacker, index, _, failure, _, _ in TARGETS:
            for barrier in (True, False):
                with self.subTest(card=attacker["card"], barrier=barrier):
                    st, after = attack(board(attacker, barrier=barrier), index, *failure)
                    ks = kinds(st, after)
                    self.assertEqual(ks[:2 + len(failure)], ["attack"] + ["coin_flip"] * len(failure) + ["attack_failed"])
                    self.assertNotIn("damage_prevented", ks)
                    self.assertEqual([k for k in ks if k in ("damage", "special_condition", "effect_prevented")], [])
                    self.assertEqual(after.current_player, 1)

    def test_without_barrier_success_as_printed(self):
        for attacker, index, success, _, damage, condition in TARGETS:
            with self.subTest(card=attacker["card"]):
                st, after = attack(board(attacker, barrier=False), index, *success)
                ev = [dict(e) for e in after.log[len(st.log):]]
                self.assertEqual([e["amount"] for e in ev if e["kind"] == "damage"], [damage])
                self.assertEqual([e["condition"] for e in ev if e["kind"] == "special_condition"], [condition])

    def test_every_preflight_mode_matches_the_direct_command(self):
        for attacker, index, success, failure, _, _ in TARGETS:
            for sides in (success, failure):
                state = board(attacker)
                _, direct = attack(state, index, *sides)
                for mode in PREFLIGHT_MODES:
                    with self.subTest(card=attacker["card"], sides=sides, mode=mode):
                        self.assertEqual(full(attack(state, index, *sides, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_damage_only_failure_coin_and_switch_coin_still_stop(self):
        # v0.216（docs/barrier-forced-switch-coin-v0.216.md）: ほえる（入れ替えだけのコイン）もバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、バリアーでない無効（わるいペルシアンのゆうわくを、ミュウの［ニュートラルシールド］に。tests.helpers.neutral_shield_hc3_board）
        for (state, command), code in (((board(MOLTRES), UseAttack(0, 1)), "UNRESOLVED_PREVENTED_COIN_DAMAGE"), (neutral_shield_hc3_board(0), HC3)):
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(code=code, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, code)
            self.assertEqual(full(state), before)

    def test_covered_registrations_and_registration_side(self):
        found = {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for coin in (x for x in elements if isinstance(x, PR.FailOnTails)):
                others = [x for x in elements if x is not coin]
                if all(PR._whole_coin_barrier_element(x, coin.name) and not x.after_failure for x in others) and any(isinstance(x, PR.Status) for x in others):
                    found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
                    self.assertEqual(tuple(type(effect).opponent_effect_elements), tuple(x.condition for x in others if isinstance(x, PR.Status)))
        self.assertEqual(found, {"DamageAndParalyzeOnHeadsElseFail": 3, "FailOnTailsDamageThenPoison": 1, "CoinsFailThenDamageParalyze": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, "GD2-006", "PMCG3-018", "neo2-002", "neo2-043", "neo2-051"):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
