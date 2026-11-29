"""v0.207: ［バリアー］（「次の相手の番の「ワザ」をうけない」）の相手に、「おもて」と「うら」で効果の違うコインのワザ（ドガースの［くさいガス］: 10・「おもて」ならどく・「うら」なら
こんらん）を使うとき、宣言を受け付け、コインを 1 回投げ、選ばれた枝の効果と対象へのダメージをバリアーで防いで番を進める（v0.34〜v0.206 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。
v0.204〜v0.206 と同じ、カード文面に基づく処理（docs/barrier-either-status-coin-v0.207.md。当時の直接裁定は未確認）。

- 範囲: どちらの枝も相手の対戦ポケモンへの効果で、ワザのほかの要素がどれも相手の対戦ポケモンへのダメージのとき（``Status.barrier_effect_coin_path``）
- 範囲の外（今までどおり止める）: 自分や別のポケモンへの効果を含むワザ（［どくばりタックル］・［ふしぎなほのお］）、成否のコイン、バリアーでない無効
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
P, G, C, W = "PMCG1-101", "PMCG1-097", "PMCG1-096", "PMCG1-099"
MEWTWO, KOFFING, KOFFING_PR1, POLIWHIRL, LICK = "PMCG1-050", "PMCG1-006", "PR1-086", "ES1-017", "ES1-030"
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


class BarrierEitherStatusCoinTest(unittest.TestCase):
    def test_foul_gas_is_accepted_and_barrier_prevents_damage_and_effect(self):
        for card in (KOFFING, KOFFING_PR1):
            for side in (H, T):
                with self.subTest(card=card, side=side):
                    st, after = attack(board({"card": card, "energy": [G, G]}), side)
                    ev = events(st, after)
                    self.assertEqual([(e["source"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [("attack", side.value)])
                    self.assertEqual([e["kind"] for e in ev][:4], ["attack", "damage_prevented", "coin_flip", "effect_prevented"])
                    mewtwo = after.players[1].active
                    self.assertEqual((mewtwo.damage, mewtwo.conditions.poison, mewtwo.conditions.confused), (20, None, False))
                    self.assertEqual((after.decision, after.current_player), (None, 1))

    def test_without_barrier_heads_poisons_and_tails_confuses(self):
        for side, poisoned, confused in ((H, True, False), (T, False, True)):
            with self.subTest(side=side):
                st, after = attack(board({"card": KOFFING, "energy": [G, G]}, barrier=False), side)
                self.assertEqual([e["amount"] for e in events(st, after) if e["kind"] == "damage"], [10])
                mewtwo = after.players[1].active
                self.assertEqual((mewtwo.conditions.poison is not None, mewtwo.conditions.confused), (poisoned, confused))

    def test_same_shape_without_damage(self):
        st, after = attack(board({"card": POLIWHIRL, "energy": [W, W], "evolved_from": "ES1-016"}), T)
        self.assertFalse(after.players[1].active.conditions.asleep or after.players[1].active.conditions.confused)

    def test_every_preflight_mode_matches_the_direct_command(self):
        for side in (H, T):
            st = with_coin_results(board({"card": KOFFING, "energy": [G, G]}), side)
            direct = full(apply_command(st, UseAttack(0, 0)))
            for mode in PREFLIGHT_MODES:
                with self.subTest(side=side, mode=mode):
                    self.assertEqual(full(apply_kernel(st, UseAttack(0, 0), preflight=mode)), direct)


class ScopeTest(unittest.TestCase):
    def test_lick_still_accepted_and_poison_tackle_still_stops(self):
        st, after = attack(board({"card": LICK, "energy": [C]}), H)  # v0.206
        self.assertFalse(after.players[1].active.conditions.paralyzed)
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
            for i, x in enumerate(elements):
                if (isinstance(x, PR.Status) and x.target == PR.OPP and x.local_coin is not None and x.otherwise is not None and x.gate is None
                        and x.if_result is None and x.after_switch is None and x.after_damage is None and x.poison_damage is None and x.poison_multiplier == 1
                        and all(isinstance(y, PR.Damage) and y.target == PR.OPP for j, y in enumerate(elements) if j != i)):
                    found[type(effect).__name__] = found.get(type(effect).__name__, 0) + 1
        self.assertEqual(found, {"StatusByCoinWithoutDamage": 4, "DamageThenStatusByCoin": 9, "DamageThenPoisonOrConfuse": 4, "DamageThenPoisonOrParalyze": 2})

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, KOFFING, KOFFING_PR1):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
