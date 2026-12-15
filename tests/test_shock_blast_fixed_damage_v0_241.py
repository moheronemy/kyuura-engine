"""v0.241（docs/shock-blast-fixed-damage-v0.241.md）: マチスのマルマイン（GD3-009）の［ショックボム］は、弱点・抵抗力を計算せず、お互いの対戦ポケモンにそれぞれ 20 ダメージ
（プレイ用のエンジンの実装解釈。当時の直接の裁定は確認していない）。この特殊能力のダメージには Z9（UNRESOLVED_POWER_DAMAGE_WEAKNESS_RESISTANCE）で止めない。

根拠は p.321 の弱点・抵抗力の計算がワザのダメージの計算の手順であることと、v0.10 の読取記録（docs/counterattack-v0.10.md 2 章）p.138 の解説が［ショックボム］のダメージを
特殊能力のダメージとしていること。p.138 の解説は弱点・抵抗力の扱いまでは書いていない。元のワザのダメージ・発動の条件・コインの回数と順序・受ける対象・きぜつとサイド・C18・
ほかの Z9 の対象（わるいねぞう・［ファイナルビーム］）は変えない。

v0.242（docs/power-damage-weakness-resistance-v0.242.md）: ［ファイナルビーム］・［わんぱくパンチ］・［わるいねぞう］も弱点・抵抗力を計算しない。``OtherZ9TargetsTest`` は
その値に合わせた（v0.241 では［わるいねぞう］の値は偽、［ファイナルビーム］は Z9 で止めた）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.decisions import KNOCK_OUT_POWER
from kyuura_engine.engine import apply_command_with
from kyuura_engine.resolution.kernel import COUNTERATTACK_TARGET_KNOCKED_OUT
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.helpers import assert_both_win_sudden_death, play_first_options, with_last_prizes  # v0.244・v0.245（双方のサイドが 1 枚の盤面）
from tests.test_neo_trainer_components_v0_80 import audited, new_events, rejects
from tests import test_reactive_powers_trainer_damage_v0_61 as T61

ELECTRODE, VOLTORB, RATTATA, DEFENDER = "GD3-009", "GD3-008", "PMCG1-060", "PMCG1-079"
STARYU, DIGLETT, ONIX = "neo3-013", "PMCG1-052", "ES2-024"  # ヒトデマン（弱点 雷）・ディグダ（抵抗力 雷 -30）・イワーク（闘）
W, F = "PMCG1-099", "PMCG1-102"
HD, TL = CoinSide.HEADS, CoinSide.TAILS
Z9, C18 = "UNRESOLVED_POWER_DAMAGE_WEAKNESS_RESISTANCE", "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT"


def board(attacker, energy, *, attacker_damage=0, electrode_damage=0, defender=False, coin=TL):
    """番 7・プレイヤー 0 の番。プレイヤー 0 のバトル場が ``attacker``、プレイヤー 1 のバトル場がマチスのマルマイン（HP 70・雷・弱点 闘）。ベンチはコラッタ、サイド 6 枚ずつ。"""
    me = {"active": {"card": attacker, "energy": list(energy), "damage": attacker_damage}, "bench": [RATTATA], "deck": [W] * 10, "prizes": 6}
    electrode = {"card": ELECTRODE, "evolved_from": VOLTORB, "damage": electrode_damage, "played_turn": 2, "evolved_turn": 4}
    if defender:
        electrode["trainers"] = [(DEFENDER, 7)]
    them = {"active": electrode, "bench": [RATTATA], "deck": [W] * 10, "prizes": 6}
    return with_coin_results(build_test_state([me, them], current_player=0, turn_number=7), *([coin] * 12))


def settle(state):
    while state.decision is not None and state.result is None:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[0],)))
    return state


def shock(before, after):
    return [(e["target_player"], e["amount"]) for e in new_events(before, after, "shock_blast_damage")]


class FixedTwentyTest(unittest.TestCase):
    def test_lightning_weakness_gets_twenty_on_tails_and_nothing_on_heads(self):
        state = board(STARYU, (W,))
        tails = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(shock(state, tails), [(0, 20), (1, 20)])
        self.assertEqual((tails.players[0].active.damage, tails.players[1].active.damage), (20, 30))
        audited(self, tails)
        heads_state = board(STARYU, (W,), coin=HD)
        heads = apply_kernel(heads_state, UseAttack(0, 0))
        self.assertEqual(shock(heads_state, heads), [])
        self.assertEqual([e["result"] for e in new_events(heads_state, heads, "shock_blast_check")], ["heads"])
        self.assertEqual((heads.players[0].active.damage, heads.players[1].active.damage), (0, 10))

    def test_lightning_resistance_still_gets_twenty(self):
        state = board(DIGLETT, (F,))
        after = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(shock(state, after), [(0, 20), (1, 20)])
        audited(self, after)

    def test_knock_out_and_prize_differ_from_the_calculated_reading(self):
        """抵抗力（-30）を計算すれば 0 で残るディグダ（ダメージ 10・HP 30）が、20 できぜつし、相手がサイドを取る。弱点（x2）を計算すれば 40 できぜつするヒトデマン（HP 40）は、
        20 で残る。"""
        state = board(DIGLETT, (F,), attacker_damage=10)
        after = settle(apply_kernel(state, UseAttack(0, 0)))
        self.assertEqual(shock(state, after), [(0, 20), (1, 20)])
        self.assertEqual([len(p.prizes) for p in after.players], [6, 5])
        self.assertTrue(any(e["kind"] == "knock_out" for e in new_events(state, after)))
        audited(self, after)
        staryu = board(STARYU, (W,))
        survived = settle(apply_kernel(staryu, UseAttack(0, 0)))
        self.assertEqual(survived.players[0].active.damage, 20)
        self.assertEqual([len(p.prizes) for p in survived.players], [6, 6])

    def test_original_attack_keeps_weakness(self):
        """イワークのワザの 10 は、マルマインの弱点（闘）で 20（元のワザのダメージの計算は変えない）。［ショックボム］の 20 はイワークにそのまま。"""
        state = board(ONIX, (F,))
        after = apply_kernel(state, UseAttack(0, 0))
        attack_damage = [e for e in new_events(state, after, "damage") if e.get("pokemon") == state.players[1].active.card]
        self.assertEqual([(e["amount"], bool(e.get("weakness"))) for e in attack_damage], [(20, True)])
        self.assertEqual(shock(state, after), [(0, 20), (1, 20)])

    def test_zero_damage_does_not_trigger(self):
        state = board(STARYU, (W,), defender=True)
        after = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(new_events(state, after, "shock_blast_check"), [])
        self.assertEqual(after.players[1].active.damage, 0)

    def test_attack_knocks_electrode_out_and_the_power_still_works(self):
        state = board(STARYU, (W,), electrode_damage=60)
        after = settle(apply_kernel(state, UseAttack(0, 0)))
        self.assertEqual(shock(state, after), [(0, 20)])
        skipped = new_events(state, after, "shock_blast_skipped")
        self.assertEqual([(e["target_player"], e["reason"]) for e in skipped], [(1, COUNTERATTACK_TARGET_KNOCKED_OUT)])
        self.assertEqual([len(p.prizes) for p in after.players], [5, 6])
        audited(self, after)

    def test_both_knocked_out_by_the_twenty(self):
        """元のワザでマルマインがきぜつし、20 でワザを使ったポケモンもきぜつする（抵抗力のあるディグダ・どちらもないコラッタ）。v0.244 までは、双方が最後のサイドを取る盤面を
        C18 で止めた（コインの前。「おもて」も）。v0.245（docs/both-win-v0.245.md）から止めない: 「うら」は双方のきぜつを同時のきぜつとして処理してサドン・デス、「おもて」は
        マルマインだけがきぜつしてワザを使った側の勝ち。"""
        for attacker, energy in ((DIGLETT, (F,)), (RATTATA, (W,))):
            with self.subTest(attacker=attacker):
                assert_both_win_sudden_death(self, with_last_prizes(board(attacker, energy, attacker_damage=10, electrode_damage=60, coin=TL)), UseAttack(0, 0))
                heads = play_first_options(with_last_prizes(board(attacker, energy, attacker_damage=10, electrode_damage=60, coin=HD)), UseAttack(0, 0))
                self.assertEqual((heads.result.outcome, heads.result.winner, heads.result.conditions), ("win", 0, ((0, "ALL_PRIZES_TAKEN"),)))

    def test_preflight_modes_agree(self):
        fv = max(FORMAT_VERSIONS)
        for attacker, energy in ((STARYU, (W,)), (DIGLETT, (F,))):
            state = board(attacker, energy)
            results = [apply_command_with(state, UseAttack(0, 0), preflight=m) for m in PREFLIGHT_MODES]
            dicts = [state_to_dict(s, format_version=fv) for s in results]
            self.assertTrue(all(d == dicts[0] for d in dicts))
            self.assertTrue(all(s.rng.getstate() == results[0].rng.getstate() for s in results))


class OtherZ9TargetsTest(unittest.TestCase):
    def test_flags(self):
        self.assertTrue(E.CoinDamageBothActivesOnAttackDamage.ignores_weakness_resistance)
        self.assertTrue(E.CounterattackDamageWhileAsleep.ignores_weakness_resistance)  # v0.242（v0.241 は偽）
        self.assertTrue(E.CounterattackDamage.ignores_weakness_resistance)

    def test_final_beam_no_longer_stops_with_z9(self):
        """v0.242: ［ファイナルビーム］も弱点・抵抗力を計算しない（v0.241 は Z9 で止めた）。"""
        state = T61.table(T61.mon(T61.CHARMANDER, (T61.FIRE, T61.FIRE)), opponent_active=T61.gyarados(damage=60))
        offered = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual((offered.decision.kind, offered.decision.context_value("unresolved_code")), (KNOCK_OUT_POWER, None))


if __name__ == "__main__":
    unittest.main()
