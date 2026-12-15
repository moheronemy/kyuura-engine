"""v0.237: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、ワザを使ったポケモン自身への処理もある 4 登録のワザを使う（docs/light-pulse-self-side-coin-v0.237.md。v0.228〜v0.236 と同じ、カード文面に基づく実装解釈。
当時の直接裁定は未確認）。0.236.0 ではどれも HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- ［ねころぶ］ES1-034#0・QSG-046#0: 相手に 30 → ダメージを与えた後、自分をねむり → コイン 1 枚。ダメージは通り、自分はねむりになり、「おもて」の相手のねむりは防ぐ。
  ダメージが 0 なら、守りなしと同じく自分のねむりの要素が ``UNRESOLVED_EFFECT_AFTER_NO_DAMAGE`` で止める（変えない）
- ［どくばりタックル］PMCG6-012#0: 相手に 30 → 自分に 20 → コイン 1 枚。自分への 20 は与え（それできぜつしても）、「おもて」のどくは防ぐ
- ［ふしぎなほのお］PRN-044#1: 自分の炎エネルギーカード 1 枚をトラッシュ（選ぶ決定はそのまま）→ 相手に 20 → コイン 1 枚。トラッシュは行い、こんらん・ねむりは防ぐ
- 守りなしでは今までどおり。［ニュートラルシールド］は進化ポケモンの［どくばりタックル］で HC3 のまま、［バリアー］の［ねころぶ］は ``UNRESOLVED_EFFECT_AFTER_NO_DAMAGE`` のまま
"""
from __future__ import annotations

import dataclasses
import inspect
import re
import unittest
from types import SimpleNamespace

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
P, F, G, R, DCE, DEFENDER = "PMCG1-101", "PMCG1-102", "PMCG1-097", "PMCG1-098", "PMCG1-096", "PMCG1-079"
DRAGONITE, DRAGONAIR, DRATINI, MEW, MEWTWO = "neo4-094", "neo4-093", "PMCG1-065", "PR1-005", "PMCG1-050"
HC3, Z23 = "UNRESOLVED_PREVENTED_EFFECT_COIN", "UNRESOLVED_EFFECT_AFTER_NO_DAMAGE"

ROLL_OVER = {  # ［ねころぶ］（カビゴン。たね。［きせきのかぜ］で無色2個エネルギーは 1 個なので基本エネルギー 4 枚）
    "ES1-034#0": {"card": "ES1-034", "energy": [P, P, P, P]},
    "QSG-046#0": {"card": "QSG-046", "energy": [P, P, P, P]},
}
NIDORINA = {"card": "PMCG6-012", "energy": [G, G], "evolved_from": "PMCG6-003"}  # ［どくばりタックル］（サカキのニドリーナ。1 進化。HP 80）
SHINING_MEW = {"card": "PRN-044", "energy": [P, R]}  # ［ふしぎなほのお］（ひかるミュウ。ワザ 1。HP 50）


def board(attacker, kind="guard", coins=(H,), damage=20, defenders=0):
    """主体 1 の対戦ポケモン（guard: 番 6 に［ひかりのはどう］（主体 0 に 40）を使うやさしいカイリュー（HP 100）、none: 使わずに番を終えるカイリュー、
    neutral: ミュウ、barrier: 番 6 に［バリアー］を使うミュウツー）のダメージは ``damage``、ついているディフェンダーは ``defenders`` 枚。番 7 に主体 0 がワザを使う。
    コインは ``coins``、そのあとは「うら」。"""
    if kind == "neutral":
        defender = {"card": MEW, "energy": [P, DCE]}
    elif kind == "barrier":
        defender = {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": damage}
    else:
        defender = {"card": DRAGONITE, "energy": [F, F, DCE], "evolved_from": [DRATINI, DRAGONAIR], "damage": damage,
                    "trainers": [(DEFENDER, 7)] * defenders}
    st = build_test_state([{"active": attacker, "bench": [RATTATA, RATTATA], "deck": [RATTATA] * 6},
                           {"active": defender, "bench": [RATTATA], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *coins, *([T] * 6))
    if kind in ("guard", "barrier"):
        return settle(apply_command(st, UseAttack(1, 0 if kind == "guard" else 1)))
    return apply_command(st, EndTurn(1))


def settle(state, apply=apply_command, pick=0, **kw):
    """決定に答える（ワザを使ったプレイヤーのトラッシュの決定は ``pick`` 番目、ほかは最初の選択肢）。"""
    while state.decision is not None:
        d = state.decision
        i = pick if d.kind == "discard_energy" else 0
        state = apply(state, ResolveDecision(d.player, d.id, tuple(d.options[i:i + max(1, d.min_choices)])), **kw)
    return state


def attack(state, index=0, apply=apply_command, pick=0, **kw):
    new = settle(apply(state, UseAttack(0, index), **kw), apply, pick, **kw)
    return new, [dict(e) for e in new.log[len(state.log):]]


def coins(events):
    return [e["result"] for e in events if e["kind"] == "coin_flip" and e["source"] == "attack"]


def kinds(events, kind):
    return [e for e in events if e["kind"] == kind]


def prevented(events):
    return [(e["pokemon_id"], e["element"]) for e in kinds(events, "effect_prevented")]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


def every_way_stops(test, state, index, code):
    before = full(state)
    test.assertEqual(code_of(test, lambda: apply_command(state, UseAttack(0, index))), code)
    for mode in PREFLIGHT_MODES:
        test.assertEqual(code_of(test, lambda: apply_kernel(state, UseAttack(0, index), preflight=mode)), code)
    test.assertEqual(full(state), before)


class GuardedTest(unittest.TestCase):
    def test_roll_over_self_sleep_kept_and_opponent_sleep_prevented(self):
        for rid, attacker in ROLL_OVER.items():
            for side in (H, T):
                with self.subTest(rid=rid, side=side):
                    st = board(attacker, coins=(side,))
                    guard, me = st.players[1].active, st.players[0].active
                    done, ev = attack(st)
                    self.assertEqual(coins(ev), [side.value])
                    self.assertEqual([(e["player"], e["amount"]) for e in kinds(ev, "damage")], [(1, 30)])
                    self.assertEqual(prevented(ev), [(guard.pokemon_id, "sleep")] if side is H else [])
                    self.assertEqual(done.players[1].active.damage, 50)
                    self.assertFalse(done.players[1].active.conditions.names())
                    self.assertEqual(sorted(done.players[0].active.conditions.names()), ["sleep"])  # 番の終わりのコインも「うら」
                    self.assertEqual(done.players[0].active.pokemon_id, me.pokemon_id)
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_roll_over_with_no_damage_still_stops_as_unguarded(self):
        for attacker in ROLL_OVER.values():
            for kind in ("guard", "none"):
                with self.subTest(card=attacker["card"], kind=kind):
                    st = board(attacker, kind, defenders=2)  # 30 − 20 − 20 = 0
                    every_way_stops(self, st, 0, Z23)

    def test_poison_sting_tackle_self_damage_kept_and_poison_prevented(self):
        for side in (H, T):
            with self.subTest(side=side):
                st = board(NIDORINA, coins=(side,))
                guard, me = st.players[1].active, st.players[0].active
                done, ev = attack(st)
                self.assertEqual(coins(ev), [side.value])
                self.assertEqual([(e["player"], e["amount"], e.get("target")) for e in kinds(ev, "damage")], [(1, 30, None), (0, 20, "self")])
                self.assertEqual(prevented(ev), [(guard.pokemon_id, "poison")] if side is H else [])
                self.assertEqual((done.players[1].active.damage, done.players[0].active.damage), (50, 60))
                self.assertFalse(done.players[1].active.conditions.names())
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_poison_sting_tackle_self_knock_out(self):
        st = board({**NIDORINA, "damage": 20}, coins=(H,))  # ［ひかりのはどう］の 40 で 60。自分への 20 で HP 以上
        guard, me = st.players[1].active, st.players[0].active
        done, ev = attack(st)
        self.assertEqual(coins(ev), ["heads"])
        self.assertEqual(prevented(ev), [(guard.pokemon_id, "poison")])
        self.assertEqual([e["player"] for e in kinds(ev, "knock_out")], [0])
        order = [e["kind"] for e in ev if e["kind"] in ("damage", "coin_flip", "effect_prevented", "knock_out", "take_prize")]
        self.assertEqual(order[:6], ["damage", "damage", "coin_flip", "effect_prevented", "knock_out", "take_prize"])
        self.assertEqual((len(done.players[1].prizes), done.players[1].active.damage), (5, 50))
        self.assertEqual((done.current_player, done.turn_number), (1, 8))

    def test_mystery_fire_discard_kept_and_status_prevented(self):
        for side, condition in ((H, "confusion"), (T, "sleep")):
            with self.subTest(side=side):
                st = board(SHINING_MEW, coins=(side,))
                guard, me = st.players[1].active, st.players[0].active
                done, ev = attack(st, 1)
                self.assertEqual(coins(ev), [side.value])
                self.assertEqual([e["pokemon_id"] for e in kinds(ev, "discard_energy")], [me.pokemon_id])
                self.assertEqual([st.cards[u].card_id for u in done.players[0].active.energy], [P])
                self.assertEqual([(e["player"], e["amount"]) for e in kinds(ev, "damage")], [(1, 20)])
                self.assertEqual(prevented(ev), [(guard.pokemon_id, condition)])
                self.assertFalse(done.players[1].active.conditions.names())
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                order = [e["kind"] for e in ev if e["kind"] in ("discard_energy", "damage", "coin_flip", "effect_prevented")]
                self.assertEqual(order, ["discard_energy", "damage", "coin_flip", "effect_prevented"])

    def test_mystery_fire_choice_between_two_fire_energy_cards(self):
        st = board({**SHINING_MEW, "energy": [P, R, R]}, coins=(T,))
        first, second = st.players[0].active.energy[1:]
        new = apply_command(st, UseAttack(0, 1))
        self.assertEqual((new.decision.kind, new.decision.player, set(new.decision.options)), ("discard_energy", 0, {first, second}))
        for pick, kept in ((0, second), (1, first)):
            with self.subTest(pick=pick):
                done, ev = attack(st, 1, pick=pick)
                self.assertEqual(done.players[0].active.energy[1:], [kept])
                self.assertEqual(len(prevented(ev)), 1)

    def test_preflight_modes_match_direct(self):
        cases = [(a, 0, (H,)) for a in ROLL_OVER.values()] + [(NIDORINA, 0, (H,)), ({**NIDORINA, "damage": 20}, 0, (T,)), (SHINING_MEW, 1, (H,)),
                                                              ({**SHINING_MEW, "energy": [P, R, R]}, 1, (T,))]
        for attacker, index, flips in cases:
            with self.subTest(card=attacker["card"], flips=flips):
                st = board(attacker, coins=flips)
                direct, _ = attack(st, index)
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(full(attack(st, index, apply_kernel, preflight=mode)[0]), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_roll_over_as_printed(self):
        for attacker in ROLL_OVER.values():
            with self.subTest(card=attacker["card"]):
                done, ev = attack(board(attacker, "none", coins=(T,)))
                self.assertEqual((coins(ev), prevented(ev)), (["tails"], []))
                self.assertEqual(sorted(done.players[0].active.conditions.names()), ["sleep"])
                self.assertFalse(done.players[1].active.conditions.names())
                new = apply_command(board(attacker, "none", coins=(H,)), UseAttack(0, 0))
                self.assertEqual((sorted(new.players[0].active.conditions.names()), sorted(new.players[1].active.conditions.names())), (["sleep"], ["sleep"]))

    def test_poison_sting_tackle_as_printed(self):
        done, ev = attack(board(NIDORINA, "none", coins=(H,)))
        self.assertEqual((done.players[1].active.damage, done.players[0].active.damage), (60, 20))  # 50 と、番の終わりのどくの 10
        self.assertEqual(sorted(done.players[1].active.conditions.names()), ["poison"])
        st = board({**NIDORINA, "damage": 60}, "none", coins=(H,))
        done, ev = attack(st)
        self.assertEqual([e["player"] for e in kinds(ev, "knock_out")], [0])
        self.assertEqual(sorted(done.players[1].active.conditions.names()), ["poison"])

    def test_mystery_fire_as_printed(self):
        for side, condition in ((H, "confusion"), (T, "sleep")):
            with self.subTest(side=side):
                new = apply_command(board(SHINING_MEW, "none", coins=(side,)), UseAttack(0, 1))
                new = apply_command(new, ResolveDecision(0, new.decision.id, (new.decision.options[0],)))
                self.assertEqual(sorted(new.players[1].active.conditions.names()), [condition])
                self.assertEqual(len(new.players[0].active.energy), 1)


class ExcludedTest(unittest.TestCase):
    def test_neutral_shield_and_barrier_unchanged(self):
        every_way_stops(self, board(NIDORINA, "neutral"), 0, HC3)  # 進化ポケモンのワザ
        for attacker in ROLL_OVER.values():
            every_way_stops(self, board(attacker, "barrier"), 0, Z23)  # バリアーでダメージ 0

    def test_path_only_for_the_printed_shapes(self):
        def path(program, at=None):
            index = len(program) - 1 if at is None else at
            return program[index].light_pulse_effect_coin_path(SimpleNamespace(program=program, index=index, redirect=None))

        damage = PR.Damage(PR.OPP, PR.Printed())
        coin_sleep = PR.Status(PR.SLEEP, local_coin=H)
        self.assertTrue(path((damage, PR.Status(PR.SLEEP, target=PR.SELF, after_damage="damage"), coin_sleep)))
        self.assertTrue(path((damage, PR.Damage(PR.SELF, PR.Fixed(20), name="self_damage"), PR.Status(PR.POISON, local_coin=H))))
        self.assertTrue(path((PR.DiscardOwnEnergy(None, when_lacking=PR.LACKING_FAIL), damage, PR.Status(PR.CONFUSION, local_coin=H, otherwise=PR.SLEEP))))
        rejected = {
            "self sleep without damage": (PR.Status(PR.SLEEP, target=PR.SELF, after_damage="damage"), coin_sleep),
            "self sleep on a coin": (damage, PR.Status(PR.SLEEP, target=PR.SELF, local_coin=H), coin_sleep),
            "self sleep after another result": (damage, PR.Status(PR.SLEEP, target=PR.SELF, after_damage="other"), coin_sleep),
            "discard without failing": (PR.DiscardOwnEnergy(None), damage, coin_sleep),
            "discard on a coin": (PR.DiscardOwnEnergy(None, local_coin=H, when_lacking=PR.LACKING_FAIL), damage, coin_sleep),
            "self damage only": (PR.Damage(PR.SELF, PR.Fixed(20), name="self_damage"), coin_sleep),
            "self damage on a coin": (damage, PR.Damage(PR.SELF, PR.Fixed(20), name="self_damage", local_gate=H), coin_sleep),
        }
        for name, program in rejected.items():
            with self.subTest(name=name):
                self.assertFalse(path(program))
        self.assertFalse(path((damage, coin_sleep, PR.Damage(PR.SELF, PR.Fixed(20), name="self_damage")), at=1))  # 自分への処理がコインのあと

    def test_the_path_is_shared_code(self):
        self.assertIn("_fixed_own_side_element", inspect.getsource(PR.Status.barrier_effect_coin_path))
        self.assertIn("_light_pulse_own_side_element", inspect.getsource(PR.Status.light_pulse_effect_coin_path))
        self.assertIn("_fixed_own_side_element", inspect.getsource(PR._light_pulse_own_side_element))
        for fn in (PR.Status.light_pulse_effect_coin_path, PR._light_pulse_own_side_element, PR._fixed_own_side_element):
            self.assertIsNone(re.search(r'"(?:PMCG|PR|PRN|neo|ES|QSG|GD)\d*-\d+"', inspect.getsource(fn)))  # カード ID で分けない
        self.assertTrue(dataclasses.is_dataclass(PR.Status))


if __name__ == "__main__":
    unittest.main()
