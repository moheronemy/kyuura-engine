"""v0.240（docs/destiny-bond-confusion-effect-v0.240.md）: ゴース（PMCG1-044）の［みちづれ］（ワザ 1）の「超」エネルギーカードのトラッシュは、ワザの効果として
こんらんのコイン（と p.309 の手順 4 までのコイン）のあとに行う（既存の ``TIMING_EFFECT``。プレイ用のエンジンの実装解釈で、当時の公式の裁定ではない。kyuura の
UQ-DISCARD-ENERGY-TIMING-CONFUSION は未解決のまま）。それまではこんらん状態で使うと HC1（UNRESOLVED_DISCARD_ENERGY_TIMING）で止めていた。

- 「おもて」: コインのあとに、ゴースのプレイヤーへトラッシュの決定（``discard_energy``。ついている「超」の基本エネルギーカードから 1 枚）を出し、選んだ 1 枚だけを
  トラッシュして［みちづれ］の効果を与える
- 「うら」: ワザは失敗し、トラッシュの決定は出ない。生き残ればエネルギーはすべて残る。自分へのダメージできぜつすれば、ワザの効果のトラッシュはなく、ついている
  カードはきぜつの処理でトラッシュする
- 変えないもの: こんらんでないときの処理、ミュウツーの［バリアー］ほかの HC1 の登録（こんらん状態なら止める）、レインボーエネルギーの扱い（RB 系の停止）、
  トラッシュできない場合の扱い、カードの文面
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.effects import AttackKey
from kyuura_engine.persistent import destiny_bond
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PG
from tests.helpers import BASE_GASTLY, LIGHTNING, MEWTWO, PSYCHIC, RAINBOW_ENERGY, RATTATA, H, T, apply_kernel, with_coin_results
from tests.test_held_cards_v0_31 import mon
from tests.test_held_cards_v0_31_mechanisms import snapshot
from tests.test_held_cards_v0_31_stops import StopTestCase, board
from tests.test_prize_order_hc1_fix_v0_139 import sand_attacked

HC1 = "UNRESOLVED_DISCARD_ENERGY_TIMING"
DESTINY_BOND = UseAttack(0, 1)
SAVED_ENERGY = (LIGHTNING, PSYCHIC, LIGHTNING, PSYCHIC)  # 0.239.0 の監査の C70 対 E31 第2局 番38 のゴースのエネルギー（雷・超・雷・超）
PICHU = "neo1-042"


def gastly(damage=10, energy=SAVED_ENERGY, *, confused=True):
    spec = mon(BASE_GASTLY, energy, damage=damage)
    if confused:
        spec["confusion"] = True
    return board(spec, bench=(RATTATA,))


def new_events(before, after, kind=None):
    return [dict(e) for e in after.log[len(before.log):] if kind is None or e["kind"] == kind]


def card(state, uid):
    return state.cards[uid].card_id


def play(state, command, *, pick=0, mode=None):
    """宣言のあと、トラッシュ（選べるものの ``pick`` 番）・サイド・バトル場に出す決定に答える。答えた決定の (種類, プレイヤー, 宣言からその決定までのコインの数, 選べるもの) と最後の状態。"""
    def apply(st, cmd):
        return apply_command(st, cmd) if mode is None else apply_kernel(st, cmd, preflight=mode)

    new = apply(state, command)
    answered = []
    while new.decision is not None and new.result is None and new.decision.kind in ("discard_energy", "take_prize", "promote_active"):
        d = new.decision
        value = (d.options[pick],) if d.kind == "discard_energy" else tuple(d.options[:max(1, d.min_choices)])
        answered.append((d.kind, d.player, len(new_events(state, new, "coin_flip")), tuple(d.options)))
        new = apply(new, ResolveDecision(d.player, d.id, value))
    return answered, new


class RegistrationTest(unittest.TestCase):
    def test_only_destiny_bond_uses_the_effect_timing(self):
        gastly_entry = E.DEFAULT_EFFECTS._attacks[AttackKey(BASE_GASTLY, 1)]
        barrier_entry = E.DEFAULT_EFFECTS._attacks[AttackKey(MEWTWO, 1)]
        self.assertEqual(gastly_entry.effect, E.DiscardEnergyThenSelfEffect(E.EnergyType.PSYCHIC, "destiny_bond", timing="effect"))
        self.assertEqual(barrier_entry.effect, E.DiscardEnergyThenSelfEffect(E.EnergyType.PSYCHIC, "attack_barrier"))
        self.assertEqual(barrier_entry.effect.timing, PG.TIMING_UNRESOLVED)
        discard, persistent = PG.BUILDERS[E.DiscardEnergyThenSelfEffect](gastly_entry.effect)
        self.assertEqual((discard.timing, discard.when_lacking, discard.energy_type, discard.count), (PG.TIMING_EFFECT, PG.LACKING_CONDITION, E.EnergyType.PSYCHIC, 1))
        self.assertEqual((persistent.kind, persistent.requires), ("destiny_bond", "discard"))
        self.assertEqual(PG.BUILDERS[E.DiscardEnergyThenSelfEffect](barrier_entry.effect)[0].timing, PG.TIMING_UNRESOLVED)

    def test_card_text_is_unchanged(self):
        entry = E.DEFAULT_EFFECTS._attacks[AttackKey(BASE_GASTLY, 1)]
        text = "「超」エネルギーカードを1枚はがしてすてる。次の相手の番で自分が「きぜつ」したときには、相手の対戦ポケモンも「きぜつ」する。"
        self.assertEqual((entry.text_ja, entry.play_text_ja), (text, text))


class ConfusedDestinyBondTest(StopTestCase):
    def test_heads_chooses_after_the_coin_and_discards_only_the_chosen_card(self):
        state = with_coin_results(gastly(), H)
        options = tuple(E.attached_basic_energy(state, state.players[0].active, E.EnergyType.PSYCHIC))
        self.assertEqual(len(options), 2)
        for pick in (0, 1):
            for mode in (None,) + PREFLIGHT_MODES:
                with self.subTest(pick=pick, mode=mode):
                    answered, new = play(state, DESTINY_BOND, pick=pick, mode=mode)
                    self.assertEqual(answered, [("discard_energy", 0, 1, options)])  # コイン 1 枚のあとに、ゴースのプレイヤーが選ぶ
                    coin = new_events(state, new, "coin_flip")
                    self.assertEqual([(e["source"], e["result"]) for e in coin], [("confusion", "heads")])
                    self.assertEqual([e["energy"] for e in new_events(state, new, "discard_energy")], [options[pick]])
                    active = new.players[0].active
                    self.assertEqual(active.energy, [u for u in state.players[0].active.energy if u != options[pick]])
                    self.assertEqual(new.players[0].discard, [options[pick]])
                    self.assertIsNotNone(destiny_bond(new, active))
                    self.assertEqual(active.damage, 10)
                    self.assertEqual(new.current_player, 1)

    def test_tails_survives_keeps_all_energy(self):
        state = with_coin_results(gastly(damage=0), T)
        for mode in (None,) + PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                answered, new = play(state, DESTINY_BOND, mode=mode)
                self.assertEqual(answered, [])  # トラッシュの決定は出ない
                self.assertEqual([(e["source"], e["result"]) for e in new_events(state, new, "coin_flip")], [("confusion", "tails")])
                self.assertEqual(new_events(state, new, "discard_energy"), [])
                active = new.players[0].active
                self.assertEqual(active.energy, state.players[0].active.energy)
                self.assertEqual(active.damage, 20)
                self.assertIsNone(destiny_bond(new, active))
                self.assertEqual(new.players[0].discard, [])
                self.assertEqual(new.current_player, 1)

    def test_tails_self_knock_out_discards_by_the_knock_out(self):
        """HP 30・ダメージ 10（保存記録の形）: 自分へのダメージ 20 できぜつ。ワザの効果の discard_energy はなく、ついている 4 枚は knock_out（discarded_energy）でトラッシュ。"""
        state = with_coin_results(gastly(), T)
        attached = tuple(state.players[0].active.energy)
        for mode in (None,) + PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                answered, new = play(state, DESTINY_BOND, mode=mode)
                self.assertEqual([a[:2] for a in answered], [("take_prize", 1), ("promote_active", 0)])
                self.assertEqual(new_events(state, new, "discard_energy"), [])
                knock_out = new_events(state, new, "knock_out")
                self.assertEqual(len(knock_out), 1)
                self.assertEqual((knock_out[0]["player"], card(new, knock_out[0]["pokemon"])), (0, BASE_GASTLY))
                self.assertEqual(tuple(knock_out[0]["discarded_energy"]), attached)
                self.assertTrue(set(attached) <= set(new.players[0].discard))
                self.assertEqual(len(new.players[1].prizes), 5)
                self.assertEqual(card(new, new.players[0].active.card), RATTATA)

    def test_direct_matches_preflight(self):
        for coin, damage in ((H, 10), (T, 0), (T, 10)):
            state = with_coin_results(gastly(damage=damage), coin)
            before = snapshot(state)
            direct = play(state, DESTINY_BOND)
            for mode in PREFLIGHT_MODES:
                with self.subTest(coin=coin, damage=damage, mode=mode):
                    other = play(state, DESTINY_BOND, mode=mode)
                    self.assertEqual(other[0], direct[0])
                    self.assertEqual(snapshot(other[1]), snapshot(direct[1]))
            self.assertEqual(snapshot(state), before)

    def test_one_psychic_card(self):
        state = gastly(damage=0, energy=(PSYCHIC, LIGHTNING))
        answered, new = play(with_coin_results(state, H), DESTINY_BOND)
        self.assertEqual([a[:3] for a in answered], [("discard_energy", 0, 1)])  # 1 枚でも決定を出す（K2）
        self.assertEqual([card(new, u) for u in new.players[0].active.energy], [LIGHTNING])
        answered, new = play(with_coin_results(state, T), DESTINY_BOND)
        self.assertEqual(answered, [])
        self.assertEqual(new.players[0].active.energy, state.players[0].active.energy)


class UnchangedTest(StopTestCase):
    def test_not_confused_is_unchanged(self):
        """こんらんでなければコインはなく、今までどおりトラッシュの決定に進む。"""
        state = gastly(confused=False)
        for mode in (None,) + PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                answered, new = play(state, DESTINY_BOND, pick=1, mode=mode)
                self.assertEqual([a[:3] for a in answered], [("discard_energy", 0, 0)])
                self.assertEqual(len(new.players[0].active.energy), 3)
                self.assertIsNotNone(destiny_bond(new, new.players[0].active))

    def test_step4_and_baby_rule_coins_come_first(self):
        """p.309 の手順 4 のコイン（すなかけ）・相手のベイビィポケモンのルールのコインも、こんらんと同じく先に投げる。「うら」なら失敗してトラッシュしない。"""
        sand = sand_attacked(mon(BASE_GASTLY, (PSYCHIC, PSYCHIC)))
        baby = board(mon(BASE_GASTLY, (PSYCHIC, PSYCHIC)), opponent=mon(PICHU))
        for name, state in (("step4", sand), ("baby", baby)):
            with self.subTest(board=name):
                answered, new = play(with_coin_results(state, T), DESTINY_BOND)
                self.assertEqual(answered, [])
                self.assertEqual(new_events(state, new, "discard_energy"), [])
                self.assertEqual(len(new.players[0].active.energy), 2)
                answered, new = play(with_coin_results(state, H), DESTINY_BOND)
                self.assertEqual([a[:3] for a in answered], [("discard_energy", 0, 1)])
                self.assertIsNotNone(destiny_bond(new, new.players[0].active))

    def test_barrier_still_stops_when_confused(self):
        self.assert_stops(board(mon(MEWTWO, (PSYCHIC, PSYCHIC), confusion=True)), UseAttack(0, 1), HC1)

    def test_rainbow_energy_still_stops(self):
        for confused in (False, True):
            with self.subTest(confused=confused):
                self.assert_stops(gastly(damage=0, energy=(RAINBOW_ENERGY, LIGHTNING), confused=confused), DESTINY_BOND, "UNRESOLVED_RAINBOW_ENERGY_TYPE")


if __name__ == "__main__":
    unittest.main()
