"""v0.228: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、この要素のコインで相手の対戦ポケモンの特殊状態だけを決めるワザを使う（docs/light-pulse-status-coin-v0.228.md。カード文面に基づく実装解釈。当時の直接裁定は未確認）。

- ラフレシア（SI-011）の［さいあくかふん］（30。「コインを投げて「おもて」なら、相手を「マヒ」状態に、「うら」なら「こんらん」状態にする。」）: 0.227.0 では HC3
  （``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。0.228.0 はダメージを与え、コインを 1 回投げ、マヒもこんらんも［ひかりのはどう］が防ぐ（``effect_prevented``）
- ダメージで相手がきぜつするときは、今までどおりコインを投げない（サイドとバトル場に出すポケモンの決定に進む）
- 特殊状態だけのワザ（ベロリンガ ES1-030 の［なめる］）も同じ。守りなしでは文面どおり特殊状態になる
- 当てはめない形（自分へのダメージのある［どくばりタックル］・自分の「ねむり」のある［ねころぶ］）と［ニュートラルシールド］は今までどおり HC3。
  バリアー（［まもりのはどう］）の処理は変えない（v0.229 から、1 枚のコインで 2 つの特殊状態の［ぜんしんばり］は受理する。tests/test_light_pulse_multi_status_coin_v0_229.py。
  ここの当てはめない形の例は［ねころぶ］に変えた。v0.237 から［どくばりタックル］・［ねころぶ］も受理するので［ツイスター］に変えた。
  tests/test_light_pulse_self_side_coin_v0_237.py）
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError
from kyuura_engine.persistent import attack_barrier, attack_effect_guard
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, F, P = "PMCG1-097", "PMCG1-102", "PMCG1-101"
VILEPLUME = {"card": "SI-011", "energy": [G, G, F], "evolved_from": ["PMCG4-003", "PMCG2-009"]}  # ナゾノクサ → クサイハナ → ラフレシア
LICKITUNG = {"card": "ES1-030", "energy": [F]}
TWISTER = {"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}  # ［ツイスター］（ついているカードを手札にもどす。v0.237 から［どくばりタックル］・［ねころぶ］は受理するので変えた）


def dragonite(damage=20):
    return {"card": "neo4-094", "energy": [F, F, F], "damage": damage, "evolved_from": ["PMCG1-065", "neo4-093"]}


def board(attacker, defender="guard", side=H, damage=20):
    """主体 1 のやさしいカイリューが番 6 に［ひかりのはどう］を使い（guard）、または使わずに番を終え（none）、またはやさしいハクリューが［まもりのはどう］の「おもて」で
    バリアーになり（barrier）、主体 0 の番 7。主体 0 のワザのコインはすべて ``side``。"""
    if defender == "barrier":
        active = {"card": "neo4-093", "energy": [F, F, F], "damage": 20, "evolved_from": "PMCG1-065"}
    else:
        active = dragonite(damage)
    st = build_test_state([{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": active, "bench": [RATTATA], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    if defender == "none":
        st = apply_command(st, EndTurn(1))
    else:
        st = apply_command(with_coin_results(st, H), UseAttack(1, 1 if defender == "barrier" else 0))
    return with_coin_results(st, *([side] * 6))


def run(st, attack, apply=apply_command, **kw):
    new = apply(st, UseAttack(0, attack), **kw)
    while new.decision is not None:
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (new.decision.options[0],)), **kw)
    return new


def events(before, after, kind):
    return [dict(e) for e in after.log[len(before.log):] if e["kind"] == kind]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class WorstPollenTest(unittest.TestCase):
    def test_guarded_damage_one_coin_no_condition(self):
        for side, element in ((H, "paralysis"), (T, "confusion")):
            with self.subTest(side=side):
                st = board(VILEPLUME, "guard", side)
                target = st.players[1].active
                self.assertIsNotNone(attack_effect_guard(st, target))
                done = run(st, 1)
                self.assertEqual([(e["player"], e["result"]) for e in events(st, done, "coin_flip")], [(0, side.value)])
                self.assertEqual([(e["pokemon_id"], e["element"]) for e in events(st, done, "effect_prevented")], [(target.pokemon_id, element)])
                self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.names()), (50, ()))
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_without_the_guard_heads_paralysis_tails_confusion(self):
        for side, condition in ((H, ("paralysis",)), (T, ("confusion",))):
            with self.subTest(side=side):
                st = board(VILEPLUME, "none", side)
                done = run(st, 1)
                self.assertEqual([e["result"] for e in events(st, done, "coin_flip") if e["player"] == 0], [side.value])
                self.assertEqual(events(st, done, "effect_prevented"), [])
                self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.names()), (50, condition))

    def test_knocked_out_by_the_damage_no_coin(self):
        for side in (H, T):
            with self.subTest(side=side):
                st = board(VILEPLUME, "guard", side, damage=80)
                done = run(st, 1)
                self.assertEqual(events(st, done, "coin_flip"), [])
                self.assertEqual(events(st, done, "effect_prevented"), [])
                self.assertEqual(len(done.players[0].prizes), 5)
                self.assertEqual(done.card_def(done.players[1].active.card).id, RATTATA)
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_barrier_unchanged(self):
        for side in (H, T):
            with self.subTest(side=side):
                st = board(VILEPLUME, "barrier", side)
                self.assertIsNotNone(attack_barrier(st, st.players[1].active))
                done = run(st, 1)
                self.assertEqual([e["result"] for e in events(st, done, "coin_flip")], [side.value])
                self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.names()), (20, ()))

    def test_every_preflight_mode_matches_the_direct_command(self):
        for defender, damage in (("guard", 20), ("guard", 80), ("none", 20)):
            for side in (H, T):
                st = board(VILEPLUME, defender, side, damage)
                direct = run(st, 1)
                for mode in PREFLIGHT_MODES:
                    with self.subTest(defender=defender, damage=damage, side=side, mode=mode):
                        self.assertEqual(full(run(st, 1, apply_kernel, preflight=mode)), full(direct))


class StatusOnlyTest(unittest.TestCase):
    def test_lick_against_the_guard(self):
        for side in (H, T):
            with self.subTest(side=side):
                st = board(LICKITUNG, "guard", side)
                target = st.players[1].active
                done = run(st, 0)
                self.assertEqual([e["result"] for e in events(st, done, "coin_flip")], [side.value])
                self.assertEqual([(e["pokemon_id"], e["element"]) for e in events(st, done, "effect_prevented")],
                                 [(target.pokemon_id, "paralysis")] if side is H else [])
                self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.names()), (20, ()))
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(full(run(st, 0, apply_kernel, preflight=mode)), full(done))

    def test_lick_without_the_guard(self):
        st = board(LICKITUNG, "none", H)
        self.assertEqual(run(st, 0).players[1].active.conditions.names(), ("paralysis",))


class ExcludedTest(unittest.TestCase):
    def test_other_shapes_keep_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        for attacker in (TWISTER,):
            with self.subTest(card=attacker["card"]):
                st = board(attacker, "guard", H)
                before = full(st)
                direct = apply_command(st, UseAttack(0, 0))
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(full(apply_kernel(st, UseAttack(0, 0), preflight=mode)), full(direct))
                guarded = st.players[1].active
                self.assertEqual((direct.decision, direct.players[1].active.pokemon_id, direct.players[1].active.energy), (None, guarded.pokemon_id, guarded.energy))
                self.assertEqual(full(st), before)

    def test_neutral_shield_hc3_unchanged(self):
        state, command = neutral_shield_hc3_board(0)
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                with self.assertRaises(EngineError) as raised:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(raised.exception.code, "UNRESOLVED_PREVENTED_EFFECT_COIN")
        self.assertEqual(full(state), before)

    def test_the_path_is_shared_code(self):
        source = inspect.getsource(PR.prevented_effect_coin)
        self.assertIn('"light_pulse"', source)
        self.assertIn("allow_light_pulse", inspect.getsource(PR.Status.run))


if __name__ == "__main__":
    unittest.main()
