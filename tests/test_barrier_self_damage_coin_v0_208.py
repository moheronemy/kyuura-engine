"""v0.208: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、サカキのニドリーナ（PMCG6-012）の［どくばりタックル］（30・「自分にも20ダメージ。コインを投げて「おもて」
なら、相手を「どく」状態にする。」）を使うとき、宣言を受け付け、文面の順（相手へのダメージ → 自分に 20 → コイン → どく）で処理する。バリアーは相手へのダメージとどくを防ぎ、
相手がダメージを受けることを条件にしない自分へのダメージは、相手へのダメージが 0 でも与える（v0.38〜v0.207 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。v0.204〜v0.207 と同じ、
カード文面に基づく処理（docs/barrier-self-damage-coin-v0.208.md。当時の直接裁定は未確認）。

- 範囲: ``Status.barrier_effect_coin_path`` に並んでよいのは、相手へのダメージと、条件のない決まった量の自分へのダメージだけ
- 範囲の外（今までどおり止める）: 相手にダメージを与えたことを自分への効果の条件にするワザ（［ねころぶ］「ダメージを与えた後、自分を「ねむり」」）、成否のコイン、バリアーでない無効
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
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, G, C = "PMCG1-101", "PMCG1-097", "PMCG1-096"
MEWTWO, NIDORINA, SNORLAX, KOFFING = "PMCG1-050", "PMCG6-012", "ES1-034", "PMCG1-006"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"


def nidorina(**extra):
    return {"card": NIDORINA, "energy": [G, C], "evolved_from": "PMCG6-003", **extra}


def board(attacker, *, barrier=True):
    st = build_test_state([{"active": attacker, "bench": [RATTATA]}, {"active": {"card": MEWTWO, "energy": [P, P, P], "damage": 20}, "bench": [RATTATA]}],
                          current_player=1, turn_number=6)
    if not barrier:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))  # バリアー
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def attack(state, *sides):
    st = with_coin_results(state, *sides)
    return st, apply_command(st, UseAttack(0, 0))


def events(before, after):
    return [dict(e) for e in after.log[len(before.log):]]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log]


class BarrierSelfDamageCoinTest(unittest.TestCase):
    def test_accepted_in_printed_order_and_self_damage_is_dealt(self):
        for side in (H, T):
            with self.subTest(side=side):
                st, after = attack(board(nidorina()), side)
                ev = events(st, after)
                expected = ["attack", "damage_prevented", "damage", "coin_flip"] + (["effect_prevented"] if side is H else [])
                self.assertEqual([e["kind"] for e in ev][:len(expected)], expected)
                self.assertEqual([(e["source"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [("attack", side.value)])
                self.assertEqual(after.players[0].active.damage, 20)  # 自分にも 20（相手へのダメージは 0）
                mewtwo = after.players[1].active
                self.assertEqual((mewtwo.damage, mewtwo.conditions.poison), (20, None))
                self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_self_damage_knock_out_goes_to_the_existing_knock_out(self):
        st, after = attack(board(nidorina(damage=60)), H)  # HP 80
        ev = events(st, after)
        self.assertEqual([e["kind"] for e in ev][:6], ["attack", "damage_prevented", "damage", "coin_flip", "effect_prevented", "knock_out"])
        self.assertEqual([e["player"] for e in ev if e["kind"] == "knock_out"], [0])
        self.assertIsNone(after.players[1].active.conditions.poison)

    def test_without_barrier_as_printed(self):
        for side, poisoned in ((H, True), (T, False)):
            with self.subTest(side=side):
                st, after = attack(board(nidorina(), barrier=False), side)
                self.assertEqual([e["amount"] for e in events(st, after) if e["kind"] == "damage"], [30, 20])
                self.assertEqual(after.players[0].active.damage, 20)
                if after.players[1].active is not None:
                    self.assertEqual(after.players[1].active.conditions.poison is not None, poisoned)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for attacker, side in ((nidorina(), H), (nidorina(), T), (nidorina(damage=60), H)):
            st = with_coin_results(board(attacker), side)
            direct = full(apply_command(st, UseAttack(0, 0)))
            for mode in PREFLIGHT_MODES:
                with self.subTest(damage=attacker.get("damage", 0), side=side, mode=mode):
                    self.assertEqual(full(apply_kernel(st, UseAttack(0, 0), preflight=mode)), direct)


class ScopeTest(unittest.TestCase):
    def test_foul_gas_accepted_and_rest_still_stops(self):
        st, after = attack(board({"card": KOFFING, "energy": [G, G]}), T)  # v0.207
        self.assertFalse(after.players[1].active.conditions.confused)
        snorlax = board({"card": SNORLAX, "energy": [C, C, C, C]})  # ねころぶ（ダメージを与えた後、自分をねむり）
        before = full(snorlax)
        with self.assertRaises(EngineError) as caught:
            attack(snorlax, H)
        self.assertEqual(caught.exception.code, "UNRESOLVED_EFFECT_AFTER_NO_DAMAGE")  # 「ダメージを与えた後」の自分への効果は、前からの別の停止のまま
        self.assertEqual(full(snorlax), before)  # 拒否は状態・ログを変えない

    def test_affected_registrations(self):
        found = {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            if any(isinstance(x, PR.Damage) and x.target == PR.SELF for x in elements) and any(isinstance(x, PR.Status) and x.target == PR.OPP and x.local_coin is not None for x in elements) \
                    and all(isinstance(x, (PR.Damage, PR.Status)) for x in elements) and not any(isinstance(x, PR.Status) and x.target != PR.OPP for x in elements):
                found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
        self.assertEqual(found, {"DamageAndSelfDamageThenPoisonOnHeads": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, NIDORINA):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
