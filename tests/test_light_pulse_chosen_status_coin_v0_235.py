"""v0.235: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、コインで選ぶ特殊状態を決める 4 登録のワザを使う（docs/light-pulse-chosen-status-coin-v0.235.md。v0.228〜v0.234 と同じ、カード文面に基づく実装解釈。
当時の直接裁定は未確認）。0.234.0 ではどれも HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- この要素のコイン（［ミラクルかふん］PMCG5-009#1・［ミラクルりんぷん］neo2-009#0・［デルタビーム］neo3-051#0）: ダメージは今までどおり与え、コインを 1 回投げ、「おもて」でも
  特殊状態を防ぐ（選ぶ決定を出さない。仮の特殊状態を作らない）
- ワザ全体のコイン（［ミラクルリーフ］neo4-013#1）: 相手についている「エネルギー」の数ぶん投げ（［きせきのかぜ］がはたらけば無色2個エネルギーは 1 個、はたらかなければ 2 個。
  0 なら投げない）、1 枚でも「おもて」でも特殊状態を防ぐ（選ぶ決定を出さない）
- 守りなしでは今までどおり（ワザを使ったプレイヤーが文面の特殊状態から 1 つ選び、相手がその状態になる）。ダメージで相手がきぜつすればコインを投げない。
  ［ニュートラルシールド］（進化ポケモンのワザ）とほかの形（［ねころぶ］・［ツイスター］）は HC3 のまま
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import re
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.commands import PlayTrainer
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, P, F, DCE = "PMCG1-097", "PMCG1-101", "PMCG1-102", "PMCG1-096"
DRAGONITE, DRAGONAIR, DRATINI, MEW, CHANSEY, SUPER_REMOVAL = "neo4-094", "neo4-093", "PMCG1-065", "PR1-005", "PMCG1-068", "PMCG1-088"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
SELECT = "select_special_condition"

# 登録: (ワザを使うポケモン, ワザの番号, ダメージ, 選べる特殊状態)
ELEMENT_COIN = {
    "PMCG5-009#1": ({"card": "PMCG5-009", "energy": [G, G, G], "evolved_from": "PMCG5-002"}, 1, 30, E.CHOSEN_CONDITIONS),  # ［ミラクルかふん］
    "neo2-009#0": ({"card": "neo2-009", "energy": [G, F], "evolved_from": ["neo2-001", "neo2-006"]}, 0, 20, E.MAGIC_DUST_CONDITIONS),  # ［ミラクルりんぷん］
    "neo3-051#0": ({"card": "neo3-051", "energy": [F, F, F], "evolved_from": "PRN-023"}, 0, 20, E.DELTA_BEAM_CONDITIONS),  # ［デルタビーム］
}
LEAF = ({"card": "neo4-013", "energy": [G, P]}, 1, 10, E.MIRACLE_LEAF_CONDITIONS)  # ［ミラクルリーフ］
LIGHT = {"card": DRAGONITE, "evolved_from": [DRATINI, DRAGONAIR]}


def defender(kind, damage):
    return {"guard": {**LIGHT, "energy": [F, F, DCE], "damage": damage}, "none_light": {**LIGHT, "energy": [F, F, DCE], "damage": damage},
            "guard_conf": {**LIGHT, "energy": [F, DCE], "damage": damage, "confusion": True},
            "guard_zero": {**LIGHT, "energy": [DCE, DCE], "damage": damage, "confusion": True},
            "chansey": {"card": CHANSEY, "energy": [F, DCE], "damage": damage}, "chansey0": {"card": CHANSEY, "energy": [], "damage": damage},
            "neutral": {"card": MEW, "energy": [P, DCE]}}[kind]


def board(spec, kind="guard", coins=(H,), damage=20):
    """主体 1 の対戦ポケモン（guard: 番 6 に［ひかりのはどう］を使うやさしいカイリュー（闘エネルギー 2・無色2個エネルギー。［きせきのかぜ］で無色2個エネルギーは無色 1 個ぶん）、
    guard_conf: こんらんのまま「おもて」で［ひかりのはどう］を使うカイリュー（闘エネルギー 1・無色2個エネルギー。こんらんなので［きせきのかぜ］ははたらかず、エネルギーは 3 個）、
    guard_zero: こんらんで無色2個エネルギー 2 枚のカイリューが［ひかりのはどう］を使い、番 7 に主体 0 が超エネルギーリムーブで 2 枚ともトラッシュする（トレーナーなので守りは
    はたらかない）、none_light: 使わずに番を終えるカイリュー、chansey / chansey0: 闘エネルギー・無色2個エネルギーの / エネルギーのないラッキー、neutral: ミュウ）。
    番 7 に主体 0 がワザを使う。"""
    zero = kind == "guard_zero"
    st = build_test_state([{"active": spec[0], "bench": [{"card": RATTATA, "energy": [F]} if zero else RATTATA, RATTATA], "hand": [SUPER_REMOVAL] if zero else [],
                            "deck": [RATTATA] * 6},
                           {"active": defender(kind, damage), "bench": [RATTATA], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *((H,) if kind in ("guard_conf", "guard_zero") else ()), *coins, *([T] * 6))
    st = settle(apply_command(st, UseAttack(1, 0)) if kind.startswith("guard") else apply_command(st, EndTurn(1)))
    if zero:
        mon = st.players[1].active
        st = apply_command(st, PlayTrainer(0, next(u for u in st.players[0].hand if st.cards[u].card_id == SUPER_REMOVAL)))
        while st.decision is not None:
            d = st.decision
            value = (mon.pokemon_id,) if mon.pokemon_id in d.options else tuple(d.options[:d.max_choices]) if set(d.options) <= set(mon.energy) else (d.options[0],)
            st = apply_command(st, ResolveDecision(d.player, d.id, value))
    return st


def settle_one(state, apply=apply_command, pick=None, **kw):
    """決定 1 つに答える（特殊状態を選ぶ決定は ``pick`` の特殊状態、ほかは最初の選択肢から選ぶ数だけ）。"""
    d = state.decision
    value = (E.CHOSEN_CONDITIONS.index(pick),) if d.kind == SELECT and pick is not None else tuple(d.options[:max(1, d.min_choices)])
    return apply(state, ResolveDecision(d.player, d.id, value), **kw)


def settle(state, apply=apply_command, pick=None, **kw):
    while state.decision is not None:
        state = settle_one(state, apply, pick, **kw)
    return state


def attack(state, index, apply=apply_command, pick=None, **kw):
    """ワザを使い、決定に答える。出た特殊状態を選ぶ決定の選択肢（特殊状態の名前）も返す。"""
    asked = []
    new = apply(state, UseAttack(0, index), **kw)
    while new.decision is not None:
        if new.decision.kind == SELECT:
            asked.append([E.CHOSEN_CONDITIONS[o] for o in new.decision.options])
        new = settle_one(new, apply, pick, **kw)
    return new, [dict(e) for e in new.log[len(state.log):]], asked


def coins(events):
    return [(e["source"], e["result"]) for e in events if e["kind"] == "coin_flip" and e["source"] == "attack"]


def kinds(events, kind):
    return [e for e in events if e["kind"] == kind]


def conditions(pokemon):
    return sorted(pokemon.conditions.names())


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


def attack_by_player1(state):
    new = settle(apply_command(state, UseAttack(1, 0)))
    return new, [dict(e) for e in new.log[len(state.log):]]


class GuardedElementCoinTest(unittest.TestCase):
    def test_damage_coin_and_condition_prevented_without_choice(self):
        for rid, spec in ELEMENT_COIN.items():
            for kind in ("guard", "guard_conf"):
                for side in (H, T):
                    with self.subTest(rid=rid, kind=kind, side=side):
                        st = board(spec, kind, coins=(side,))
                        guard = st.players[1].active
                        before = conditions(guard)
                        done, ev, asked = attack(st, spec[1])
                        self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [spec[2]])
                        self.assertEqual(coins(ev), [("attack", side.value)])
                        self.assertEqual(asked, [])  # 特殊状態を選ぶ決定を出さない
                        self.assertEqual([(e["pokemon_id"], e["element"]) for e in kinds(ev, "effect_prevented")],
                                         [(guard.pokemon_id, E.CHOSEN_CONDITION_ELEMENT)] if side is H else [])
                        self.assertEqual(kinds(ev, "special_condition"), [])
                        self.assertEqual(conditions(done.players[1].active), before)
                        self.assertEqual(done.players[1].active.damage, 20 + spec[2])
                        self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                        if kind == "guard":
                            _, ev8 = attack_by_player1(done)  # 特殊状態にならないので、番 8 に［ひかりのはどう］を使える
                            self.assertEqual([e["amount"] for e in kinds(ev8, "damage")], [40])

    def test_preflight_modes_match_direct(self):
        for rid, spec in ELEMENT_COIN.items():
            for side in (H, T):
                with self.subTest(rid=rid, side=side):
                    st = board(spec, coins=(side,))
                    direct, _, _ = attack(st, spec[1])
                    for mode in PREFLIGHT_MODES:
                        done, _, _ = attack(st, spec[1], apply_kernel, preflight=mode)
                        self.assertEqual(full(done), full(direct))

    def test_knocked_out_by_damage_flips_no_coin(self):
        for rid, spec in {**ELEMENT_COIN, "neo4-013#1": LEAF}.items():
            with self.subTest(rid=rid):
                done, ev, asked = attack(board(spec, damage=100 - spec[2], coins=(H, H, H)), spec[1])
                self.assertEqual((coins(ev), asked, len(kinds(ev, "knock_out"))), ([], [], 1))


class GuardedMiracleLeafTest(unittest.TestCase):
    def test_coins_per_energy_and_prevented_without_choice(self):
        # (守り, コイン, 投げる枚数): ［きせきのかぜ］がはたらけば無色2個エネルギーは 1 個（3 枚・3 個）、こんらんで止まれば 2 個（2 枚・3 個）
        for kind, flips in (("guard", (T, T, T)), ("guard", (T, H, T)), ("guard", (H, H, H)), ("guard_conf", (T, T, T)), ("guard_conf", (T, T, H))):
            with self.subTest(kind=kind, flips=flips):
                st = board(LEAF, kind, coins=flips)
                guard = st.players[1].active
                self.assertEqual((len(guard.energy), E.energy_unit_count(st, guard.energy, guard)), (3, 3) if kind == "guard" else (2, 3))
                before = conditions(guard)
                done, ev, asked = attack(st, LEAF[1])
                self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [10])
                self.assertEqual(coins(ev), [("attack", side.value) for side in flips])
                self.assertEqual(asked, [])
                self.assertEqual(len(kinds(ev, "effect_prevented")), 1 if H in flips else 0)
                self.assertEqual(kinds(ev, "special_condition"), [])
                self.assertEqual(conditions(done.players[1].active), before)
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(full(attack(st, LEAF[1], apply_kernel, preflight=mode)[0]), full(done))

    def test_zero_energy_flips_no_coin(self):
        st = board(LEAF, "guard_zero", coins=())
        self.assertEqual(st.players[1].active.energy, [])
        done, ev, asked = attack(st, LEAF[1])
        self.assertEqual((coins(ev), asked, kinds(ev, "effect_prevented")), ([], [], []))
        self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [10])


class UnguardedTest(unittest.TestCase):
    def test_attacker_chooses_and_the_condition_is_given(self):
        for rid, spec in {**ELEMENT_COIN, "neo4-013#1": LEAF}.items():
            flips = (T, H, T) if spec is LEAF else (H,)
            for pick in spec[3]:
                with self.subTest(rid=rid, pick=pick):
                    st = board(spec, "none_light", coins=flips)
                    done, ev, asked = attack(st, spec[1], pick=pick)
                    self.assertEqual(coins(ev), [("attack", side.value) for side in flips])
                    self.assertEqual(asked, [sorted(spec[3], key=E.CHOSEN_CONDITIONS.index)])
                    self.assertEqual([e["condition"] for e in kinds(ev, "special_condition")], [pick])
                    self.assertIn(pick, conditions(done.players[1].active))
                    self.assertEqual(kinds(ev, "effect_prevented"), [])
            with self.subTest(rid=rid, side="tails"):
                tails = (T, T, T) if spec is LEAF else (T,)
                done, ev, asked = attack(board(spec, "none_light", coins=tails), spec[1])
                self.assertEqual((coins(ev), asked, kinds(ev, "special_condition")), ([("attack", "tails")] * len(tails), [], []))

    def test_miracle_leaf_counts_units_not_cards(self):
        st = board(LEAF, "chansey", coins=(T, T, H))
        done, ev, asked = attack(st, LEAF[1], pick=E.MIRACLE_LEAF_CONDITIONS[0])
        self.assertEqual(coins(ev), [("attack", "tails"), ("attack", "tails"), ("attack", "heads")])  # 2 枚・3 個
        self.assertEqual([e["condition"] for e in kinds(ev, "special_condition")], [E.MIRACLE_LEAF_CONDITIONS[0]])
        done, ev, asked = attack(board(LEAF, "chansey0", coins=(H,)), LEAF[1])
        self.assertEqual((coins(ev), asked, kinds(ev, "special_condition")), ([], [], []))


class ExcludedTest(unittest.TestCase):
    def test_other_shapes_keep_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        for attacker, index in (({"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, 1),  # ［やみのこえ］（相手がきぜつしなかったらコイン 2 枚。v0.237 から［ねころぶ］は受理するので変えた）
                                ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0)):  # ［ツイスター］（ついているカードを手札にもどす）
            for side in (H, T):
                with self.subTest(card=attacker["card"], side=side):
                    st = board((attacker, index, 0, ()), coins=(side,))
                    before = full(st)
                    direct = apply_command(st, UseAttack(0, index))
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(full(apply_kernel(st, UseAttack(0, index), preflight=mode)), full(direct))
                    guarded = st.players[1].active
                    self.assertEqual((direct.decision, direct.players[1].active.pokemon_id, direct.players[1].active.energy), (None, guarded.pokemon_id, guarded.energy))
                    self.assertEqual(full(st), before)

    def test_neutral_shield_hc3_unchanged(self):
        for spec in ELEMENT_COIN.values():  # 進化ポケモンのワザ
            with self.subTest(card=spec[0]["card"]):
                st = board(spec, "neutral")
                before = full(st)
                self.assertEqual(code_of(self, lambda: apply_command(st, UseAttack(0, spec[1]))), HC3)
                self.assertEqual(full(st), before)
        state, command = neutral_shield_hc3_board(0)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(code_of(self, lambda: apply_kernel(with_coin_results(state, H), command, preflight=mode)), HC3)

    def test_the_path_is_shared_code(self):
        self.assertIn("light_pulse_effect_coin_path", inspect.getsource(PR.ChosenStatus.run))
        element = inspect.getsource(PR.ChosenStatus.light_pulse_effect_coin_path)
        self.assertIn("_light_pulse_lock_coin_path", element)
        whole = inspect.getsource(PR.Coin.light_pulse_whole_coin_path)
        self.assertIn("ChosenStatus", whole)
        for source in (element, whole):
            self.assertIsNone(re.search(r'"(?:PMCG|PR|neo|ES|QSG)\d*-\d+"', source))  # カード ID で分けない


if __name__ == "__main__":
    unittest.main()
