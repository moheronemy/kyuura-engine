"""v0.206: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、登録でダメージのない、コインで相手の対戦ポケモンへの特殊状態だけを決めるワザ（ベロリンガの［なめる］など）
を使うとき、宣言を受け付け、コインを通常どおり 1 回投げ、表裏どちらでも効果を与えずに番を進める（v0.31〜v0.205 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN`` で止めた）。
v0.204 の［まきつく］と同じ、カード文面に基づく処理（docs/barrier-effect-only-coin-v0.206.md。当時の直接裁定は未確認）。

- 範囲: ワザ全体がこの要素だけ（``Status.barrier_effect_coin_path`` の、ほかの要素がない場合）。登録の型 ParalyzeOnHeadsWithoutDamage・SleepOnHeadsWithoutDamage・
  ConfuseOnHeadsWithoutDamage・PoisonOnHeadsWithoutDamage
- 範囲の外（今までどおり止める）: 「うら」の効果のある［くさいガス］、自分への効果を含むワザ、成否のコイン、バリアーでない無効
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
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
P, G, C = "PMCG1-101", "PMCG1-097", "PMCG1-096"
MEWTWO, LICK_ES1, LICK_QSG, CHANSEY, KOFFING = "PMCG1-050", "ES1-030", "QSG-042", "ES1-031", "PMCG1-006"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"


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


class BarrierEffectOnlyCoinTest(unittest.TestCase):
    def test_lick_is_accepted_flips_once_and_gives_no_effect(self):
        for card in (LICK_ES1, LICK_QSG):
            for side in (H, T):
                with self.subTest(card=card, side=side):
                    st, after = attack(board({"card": card, "energy": [C]}), side)
                    ev = events(st, after)
                    self.assertEqual([(e["source"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [("attack", side.value)])
                    expected = ["attack", "coin_flip"] + (["effect_prevented"] if side is H else [])
                    self.assertEqual([e["kind"] for e in ev][:len(expected)], expected)
                    mewtwo = after.players[1].active
                    self.assertEqual((mewtwo.damage, mewtwo.conditions.paralyzed), (20, False))
                    self.assertNotIn("special_condition", [e["kind"] for e in ev])
                    self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_without_barrier_heads_paralyses_and_tails_does_not(self):
        for side, paralyzed in ((H, True), (T, False)):
            with self.subTest(side=side):
                st, after = attack(board({"card": LICK_ES1, "energy": [C]}, barrier=False), side)
                self.assertEqual(after.players[1].active.conditions.paralyzed, paralyzed)

    def test_same_shape_sleep_coin(self):
        st, after = attack(board({"card": CHANSEY, "energy": [C]}), H)
        self.assertFalse(after.players[1].active.conditions.asleep)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for side in (H, T):
            st = with_coin_results(board({"card": LICK_ES1, "energy": [C]}), side)
            direct = full(apply_command(st, UseAttack(0, 0)))
            for mode in PREFLIGHT_MODES:
                with self.subTest(side=side, mode=mode):
                    self.assertEqual(full(apply_kernel(st, UseAttack(0, 0), preflight=mode)), direct)


class ScopeTest(unittest.TestCase):
    def test_user_effect_attack_still_stops(self):
        # v0.207（docs/barrier-either-status-coin-v0.207.md）: くさいガス（「うら」の効果）も投げるようになった（tests/test_barrier_either_status_coin_v0_207.py）。止めるままの例はどくばりタックル
        # v0.208（docs/barrier-self-damage-coin-v0.208.md）: どくばりタックル（条件のない自分へのダメージ）も投げるようになったので、止めるままの例はふしぎなほのお（自分のエネルギーをトラッシュ）
        with self.assertRaises(EngineError) as caught:
            # v0.214（docs/barrier-failure-coin-v0.214.md）: 成否のコインもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例はキョウのベトベターのベトベトハンド（PMCG6-007）
            # v0.215（docs/barrier-switch-coin-v0.215.md）: ベトベトハンドもバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、コインが入れ替えだけを決めるブルーのほえる（neo1-061）
            # v0.216（docs/barrier-forced-switch-coin-v0.216.md）: ほえる（入れ替えだけのコイン）もバリアーの相手に投げるようになったので、HC3 のまま残る拒否の例は、バリアーでない無効（わるいペルシアンのゆうわくを、ミュウの［ニュートラルシールド］に。tests.helpers.neutral_shield_hc3_board）
            apply_command(with_coin_results(neutral_shield_hc3_board(0)[0], H), neutral_shield_hc3_board(0)[1])  # v0.210（docs/barrier-bone-club-coin-v0.210.md）: ほねこんぼうも投げるようになったので、止めるままの例は、「どく」のダメージカウンターの数が 2 倍になるどくのコインの、ツボツボのどくどくエキス（HC3 のまま）。v0.211（docs/barrier-remaining-hc3-v0.211.md）: ワザ全体のコイン・特別などくもバリアーの相手に投げるようになった。HC3 のまま残る例は、成否のコインのビードルのとげでつつく
        self.assertEqual(caught.exception.code, HC3)

    def test_affected_registrations(self):
        found = {}
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            if (len(elements) == 1 and isinstance(elements[0], PR.Status) and elements[0].target == PR.OPP and elements[0].local_coin is not None
                    and elements[0].otherwise is None and elements[0].gate is None and elements[0].if_result is None and elements[0].after_switch is None
                    and elements[0].after_damage is None and elements[0].poison_damage is None and elements[0].poison_multiplier == 1):
                found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
        self.assertEqual(found, {"ParalyzeOnHeadsWithoutDamage": 6, "SleepOnHeadsWithoutDamage": 8, "ConfuseOnHeadsWithoutDamage": 12, "PoisonOnHeadsWithoutDamage": 1})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, LICK_ES1, LICK_QSG):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
