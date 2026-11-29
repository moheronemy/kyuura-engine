"""v0.215: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、キョウのベトベター（PMCG6-007）の［ベトベトハンド］（草・ダメージなし・「コインを投げて「おもて」なら、
相手の控えポケモンを1匹選び、相手と入れ替える。その後、新しい相手の対戦ポケモンを「どく」状態にする。」）を使うとき、宣言を受け付けて通常どおりコインを投げる（v0.45〜v0.214 は HC3
``UNRESOLVED_PREVENTED_EFFECT_COIN``）。「おもて」でも、バリアーが入れ替えを防ぐので入れ替えの決定を出さず、新しく出たポケモンがいないので、場に残ったポケモンをどくにしない。
（docs/barrier-switch-coin-v0.215.md。``ForceSwitch.barrier_effect_coin_path``。カード文面に基づく処理。当時の直接裁定は未確認）

- 選ぶのはワザを使ったプレイヤー。どくの対象は、入れ替えで新しく出た相手の対戦ポケモンだけ（``Status.after_switch``）
- 相手に控えがいなければ、今までどおりコインを投げない（入れ替えの対象がない。p.309）。どくにしない
- 範囲の外（HC3 のまま）: コインが入れ替えだけを決めるワザ（［ほえる］・［ゆうわく］・［いかくこうげき］など）と、ワザ全体のコインで入れ替えるワザ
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
from tests.helpers import RATTATA, apply_kernel, build_test_state, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, G = "PMCG1-101", "PMCG1-097"
MEWTWO, KOGA_GRIMER = "PMCG1-050", "PMCG6-007"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
GRIMER = {"card": KOGA_GRIMER, "energy": [G]}


def board(*, barrier=True, bench=True):
    st = build_test_state([{"active": GRIMER, "bench": [RATTATA]},
                           {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20 if barrier else 0}, "bench": [RATTATA] if bench else []}],
                          current_player=1, turn_number=6)
    if not barrier:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def attack(state, *sides, apply=apply_command, **kw):
    """ワザを使い、入れ替えの決定（選ぶのはワザを使ったプレイヤー）に最初の選択肢で答える（同じ適用の関数で）。"""
    st = with_coin_results(state, *sides)
    new = apply(st, UseAttack(0, 0), **kw)
    while new.decision is not None and new.decision.player == 0 and new.decision.kind == "forced_switch":
        new = apply(new, ResolveDecision(0, new.decision.id, (new.decision.options[0],)), **kw)
    return st, new


def kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


def poisoned(state):
    return {p.card: p.conditions.poison is not None for p in state.players[1].in_play()}


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class BarrierSwitchCoinTest(unittest.TestCase):
    def test_barrier_prevents_the_switch_and_nothing_is_poisoned(self):
        for side in (H, T):
            with self.subTest(side=side):
                st, after = attack(board(), side)
                ks = kinds(st, after)
                self.assertEqual(ks[:3 if side is H else 2], ["attack", "coin_flip"] + (["effect_prevented"] if side is H else []))
                self.assertNotIn("forced_switch", ks)
                self.assertNotIn("special_condition", ks)
                self.assertEqual(after.players[1].active.card, st.players[1].active.card)  # 場に残った
                self.assertFalse(any(poisoned(after).values()))
                self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_without_barrier_the_new_active_is_poisoned(self):
        st, after = attack(board(barrier=False), H)
        self.assertEqual(kinds(st, after)[:4], ["attack", "coin_flip", "forced_switch", "special_condition"])
        new_active = after.players[1].active
        self.assertNotEqual(new_active.card, st.players[1].active.card)
        self.assertEqual(poisoned(after), {new_active.card: True, st.players[1].active.card: False})
        st, after = attack(board(barrier=False), T)
        self.assertFalse(any(poisoned(after).values()))

    def test_without_a_bench_no_coin_and_no_poison(self):
        for barrier in (True, False):
            with self.subTest(barrier=barrier):
                st, after = attack(board(barrier=barrier, bench=False), H)
                ks = kinds(st, after)
                self.assertEqual(ks[:2], ["attack", "forced_switch_skipped"])
                self.assertNotIn("coin_flip", ks[:3])
                self.assertFalse(any(poisoned(after).values()))

    def test_every_preflight_mode_matches_the_direct_command(self):
        for barrier in (True, False):
            for side in (H, T):
                state = board(barrier=barrier)
                _, direct = attack(state, side)
                for mode in PREFLIGHT_MODES:
                    with self.subTest(barrier=barrier, side=side, mode=mode):
                        self.assertEqual(full(attack(state, side, apply=apply_kernel, preflight=mode)[1]), full(direct))


class ScopeTest(unittest.TestCase):
    def test_switch_only_coin_still_hc3_without_changing_the_state(self):
        state = build_test_state([{"active": {"card": "neo1-061", "energy": ["PMCG1-102"]}, "bench": [RATTATA]},  # ほえる（コインが入れ替えだけを決める）
                                  {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20}, "bench": [RATTATA]}], current_player=1, turn_number=6)
        state = apply_command(state, UseAttack(1, 1))
        while state.decision is not None and state.decision.player == 1:
            state = apply_command(state, ResolveDecision(1, state.decision.id, (state.decision.options[0],)))
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode), self.assertRaises(EngineError) as caught:
                apply_kernel(with_coin_results(state, H), UseAttack(0, 0), preflight=mode)
            self.assertEqual(caught.exception.code, HC3)
        self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        found = {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for switch in (x for x in elements if isinstance(x, PR.ForceSwitch)):
                others = [x for x in elements if x is not switch]
                if (switch.local_coin is not None and switch.gate is None and switch.after_damage is None and not switch.optional and not switch.required and others
                        and all(isinstance(x, PR.Status) and x.target == PR.OPP and x.after_switch == switch.name and x.local_coin is None and x.gate is None
                                for x in others)):
                    found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
                    self.assertEqual(switch.chooser, "attacker")
        self.assertEqual(found, {"CoinSwitchOpponentThenStatus": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, KOGA_GRIMER):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
