"""v0.242（docs/power-damage-weakness-resistance-v0.242.md）: 説明に「弱点・抵抗力」に関係なく、と書かれていない特殊能力のダメージのうち、わるいギャラドス（PMCG4-025）の
［ファイナルビーム］・エレキッド（neo1-044）の［わんぱくパンチ］・R団のカビゴン（PMCG6-073）の［わるいねぞう］で、弱点・抵抗力を計算しない（v0.241 の［ショックボム］と同じ
プレイ用のエンジンの実装解釈。当時の直接の裁定は確認していない）。Z9（UNRESOLVED_POWER_DAMAGE_WEAKNESS_RESISTANCE）で止めない。

根拠は p.321 の弱点・抵抗力の計算がワザのダメージの計算の手順であることと、3 つのダメージが特殊能力のダメージであること（［わるいねぞう］は p.245 の解説「このダメージは特殊能力に
よるダメージなので「ディフェンダー」ではふせげません」。［ファイナルビーム］・［わんぱくパンチ］は印刷の文面だけで、解説の記録はない）。

変えないもの: ［ファイナルビーム］のエネルギーの数え方（RB1・BZ2）・使う機会・コイン・C18、［わんぱくパンチ］のコイン・番の終わり・相手のバトル場がうらのカードのときの
停止（Z9。別の論点）、［わるいねぞう］のねむりの条件・C18。

［わるいねぞう］で計算するかが量を変える盤面は、ドーブル（PRN-029）の「ペイント」の色マーカー（v0.90）で R団のカビゴンが無色でなくなるときに今のカードで起こる。
"""

from __future__ import annotations

import dataclasses
import unittest

from kyuura_engine import EnergyType, ResolveDecision, UseAttack, UsePokemonPower
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.decisions import KNOCK_OUT_POWER
from kyuura_engine.state import MARKER_COLOR
from tests import helpers as H
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests import test_variable_coins_search_attachments_v0_113 as V113
from tests.helpers import apply_kernel, build_test_state, with_coin_results
from tests.helpers import with_last_prizes  # v0.244・v0.245（双方のサイドが 1 枚の盤面）
from tests.test_baby_rules_evolution_v0_114 import rejected
from tests.test_neo_trainer_components_v0_80 import audited, new_events

HD, TL = CoinSide.HEADS, CoinSide.TAILS
Z9, C18 = "UNRESOLVED_POWER_DAMAGE_WEAKNESS_RESISTANCE", "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT"
ELEKID, FARFETCHD, DIGLETT = "neo1-044", "PMCG1-063", "PMCG1-052"  # エレキッド（雷）・カモネギ（HP 50・弱点 雷）・ディグダ（HP 30・抵抗力 雷 -30）
F = H.FIGHTING


def settle(state, limit=6):
    while state.decision is not None and state.result is None and limit:
        d = state.decision
        state = apply_kernel(state, ResolveDecision(d.player, d.id, (d.options[0],)))
        limit -= 1
    return state


def mon(card, energy=(), **extra):
    return {"card": card, "energy": list(energy), **extra}


class FlagsTest(unittest.TestCase):
    def test_all_four_power_damages_ignore_weakness_resistance(self):
        for cls in (E.BeamOnKnockOut, E.CoinDamageOpponentActiveThenEndTurn, E.CounterattackDamageWhileAsleep, E.CoinDamageBothActivesOnAttackDamage,
                    E.CounterattackDamage):
            with self.subTest(cls=cls.__name__):
                self.assertTrue(cls.ignores_weakness_resistance)


class FinalBeamTest(unittest.TestCase):
    """ヒトカゲ（HP 50・弱点 水）の［ひっかく］10 で、ダメージ 60 のわるいギャラドス（HP 70・水 2 枚）がきぜつする。"""

    def offered(self, attacker_damage=0, **table):
        state = T61.table(T61.mon(T61.CHARMANDER, (T61.FIRE, T61.FIRE), damage=attacker_damage), opponent_active=T61.gyarados((T61.W, T61.W), damage=60), **table)
        return T61.attack(state, 0)

    def test_heads_puts_forty_and_the_attacker_survives(self):
        """「おもて」で「水」2 枚 × 20 = 40（弱点で 80 にしない）。ヒトカゲは残り、ワザを使ったプレイヤーがサイドを取り、わるいギャラドスの持ち主がバトル場に出す。"""
        offered = self.offered()
        self.assertEqual((offered.decision.kind, offered.decision.player, offered.decision.context_value("unresolved_code")), (KNOCK_OUT_POWER, 1, None))
        used = T61.answer(offered, (offered.decision.options[0],), HD)
        self.assertEqual([(e["amount"], e["energy"], e["knocked_out"]) for e in T61.since(used, offered) if e["kind"] == "knock_out_power_damage"], [(40, 2, False)])
        done = settle(used)
        self.assertEqual(done.players[0].active.damage, 40)
        self.assertEqual([len(p.prizes) for p in done.players], [2, 3])
        T61.audited(self, done)

    def test_tails_and_decline(self):
        offered = self.offered()
        tails = settle(T61.answer(offered, (offered.decision.options[0],), TL))
        self.assertEqual(tails.players[0].active.damage, 0)
        declined = settle(T61.answer(offered, ()))
        self.assertEqual(declined.players[0].active.damage, 0)
        T61.audited(self, tails)
        T61.audited(self, declined)

    def test_c18_and_energy_counting_stops_are_kept(self):
        """40 でヒトカゲ（ダメージ 10）もきぜつし、双方がサイドを取り終える（勝ち負けが決まる）なら C18。レインボーエネルギーは RB1。v0.243: 片方だけ（わるいギャラドスの
        持ち主だけが最後のサイド）なら止めない（docs/c18-one-side-win-v0.243.md。v0.242 ではこの盤面を C18 として確かめていた）。v0.245（docs/both-win-v0.245.md）:
        双方がサイドを取り終える場合も止めない（使う答えに止める印がなく、受け付ける）。"""
        self.assertIsNone(self.offered(attacker_damage=10, opponent_prizes=1).decision.context_value("unresolved_code"))
        offered = self.offered(attacker_damage=10, prizes=1, opponent_prizes=1)
        self.assertIsNone(offered.decision.context_value("unresolved_code"))
        apply_kernel(offered, ResolveDecision(1, offered.decision.id, (offered.decision.options[0],)))
        rainbow = T61.attack(T61.table(T61.mon(H.RATTATA, (F,)), opponent_active=T61.gyarados((T61.W, T61.RAINBOW_ENERGY), damage=50)), 0)
        self.assertEqual(rainbow.decision.context_value("unresolved_code"), "UNRESOLVED_RAINBOW_ENERGY_TYPE")


class BrattyPunchTest(unittest.TestCase):
    """エレキッドの［わんぱくパンチ］で、カモネギ（HP 50・弱点 雷）に 20（弱点で 40 にしない）。"""

    def use(self, state, side):
        return apply_kernel(with_coin_results(state, side), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))

    def test_heads_twenty_and_the_turn_ends(self):
        state = V113.board(mon(ELEKID), opponent=mon(FARFETCHD, damage=20))
        heads = self.use(state, HD)
        self.assertEqual([e["amount"] for e in new_events(state, heads, "power_damage")], [20])
        self.assertEqual((heads.players[1].active.damage, heads.current_player), (40, 1))  # 残る（計算すれば 60 できぜつ）
        audited(self, heads)
        tails = self.use(state, TL)
        self.assertEqual((new_events(state, tails, "power_damage"), tails.players[1].active.damage, tails.current_player), ([], 20, 1))
        audited(self, tails)

    def test_knock_out_prize_and_then_the_turn_ends(self):
        state = V113.board(mon(ELEKID), opponent=mon(FARFETCHD, damage=30))
        heads = self.use(state, HD)
        self.assertEqual(heads.decision.kind, "take_prize")
        done = settle(heads)
        self.assertEqual(([len(p.prizes) for p in done.players], done.current_player), ([5, 6], 1))
        audited(self, done)

    def test_face_down_active_still_stops_with_z9(self):
        """相手のバトル場がうらのカード（マチスの秘策）なら、今までどおり Z9（別の論点。コインの前に止め、状態を変えない）。"""
        state = V113.board(mon(ELEKID), opponent=mon(H.RATTATA))
        face_down = dataclasses.replace(state, face_down_cards=(state.players[1].active.card,))
        rejected(self, face_down, UsePokemonPower(0, face_down.players[0].active.pokemon_id, 0), Z9)


class RestlessSleepTest(unittest.TestCase):
    """ねむりの R団のカビゴン（HP 90・弱点 闘）に色マーカー（ドーブルの「ペイント」でのせるもの）がのり、ワザを使ったポケモンの弱点・抵抗力の色になっている。"""

    def attack(self, attacker, color, snorlax_damage=0):
        snorlax = {"card": H.ROCKETS_SNORLAX, "energy": [H.FIRE] * 3, "sleep": True, "damage": snorlax_damage, "markers": [(MARKER_COLOR, color)]}
        state = build_test_state([{"active": attacker, "bench": [H.RATTATA]}, {"active": snorlax, "bench": [H.RATTATA]}], turn_number=7)
        return state, state.players[0].active.pokemon_id

    def test_weakness_color_gets_twenty(self):
        """ワンリキー（HP 50・弱点 超。ダメージ 20）の［けたぐり］で、超の色マーカーのカビゴンから 20（弱点で 40 にしない）。ワンリキーは 40 で残る。"""
        state, pid = self.attack(mon(H.MACHOP, (F,), damage=20), EnergyType.PSYCHIC)
        after = apply_kernel(state, UseAttack(0, 0))
        self.assertEqual([(e["amount"], e["attacker_pokemon_id"], e["knocked_out"]) for e in new_events(state, after, "counterattack")], [(20, pid, False)])
        self.assertEqual(after.players[0].active.damage, 40)
        audited(self, after)

    def test_resistance_color_still_gets_twenty_and_knocks_out(self):
        """ディグダ（HP 30・抵抗力 雷 -30。ダメージ 10）の［あなをほる］で、雷の色マーカーのカビゴンから 20。ディグダはきぜつし、カビゴンの持ち主がサイドを取る（計算すれば 0 で残る）。"""
        state, pid = self.attack(mon(DIGLETT, (F,), damage=10), EnergyType.LIGHTNING)
        after = settle(apply_kernel(state, UseAttack(0, 0)))
        self.assertEqual([(e["amount"], e["knocked_out"]) for e in new_events(state, after, "counterattack")], [(20, True)])
        self.assertEqual([len(p.prizes) for p in after.players], [len(state.players[0].prizes), len(state.players[1].prizes) - 1])
        audited(self, after)

    def test_double_knock_out(self):
        """ワザでカビゴンがきぜつし、20 でワンリキー（ダメージ 30）もきぜつする。v0.244 までは双方が最後のサイドを取る盤面を C18 で止めた（ワザの宣言の前）。v0.245
        （docs/both-win-v0.245.md）から、双方のきぜつを同時のきぜつとして処理してサドン・デス。同じきぜつの判定で学習装置がはたらくなら C18 のまま。"""
        state, _ = self.attack(mon(H.MACHOP, (F,), damage=30), EnergyType.PSYCHIC, snorlax_damage=80)
        H.assert_both_win_sudden_death(self, with_last_prizes(state), UseAttack(0, 0))
        rejected(self, H.with_exp_all_focus_band(state), UseAttack(0, 0), C18)


if __name__ == "__main__":
    unittest.main()
