"""v0.230: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、コインで相手の対戦ポケモンへの効果を決める 5 つのワザを使う（docs/light-pulse-whole-coin-effects-v0.230.md。v0.228・v0.229 と同じ、カード文面に基づく実装解釈。
当時の直接裁定は未確認）。0.229.0 ではどれも HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- キョウのベトベター（PMCG6-007）の［ベトベトハンド］: コインを投げ、「おもて」でも［ひかりのはどう］が入れ替えを防ぐ（入れ替えの決定を出さない）。その場に残ったポケモンも「どく」にしない。
  守りなしでは「おもて」でワザを使った側が控えを選び、出てきたポケモンだけが「どく」。相手に控えがいなければ、今までどおりコインを投げない
- ナツメのモルフォン（PMCG6-022）の［げんかくおんぱ］: 2 枚の「おもて」が 1 枚以上なら「こんらん」を防ぐ
- わるいアリアドス（neo4-011）の［どくしばり］: コインによらない「どく」と、「おもて」のバトル場をはなれられない効果の両方を防ぐ
- わるいオクタン（neo4-037）の［しめつづける］: 「おもて」のマヒ、「うら」の「にげる」のエネルギーの増加をそれぞれ防ぐ
- わるいゴースト（neo4-055）の［とりかこむ］: 「おもて」のねむり、「うら」の「にげる」の禁止をそれぞれ防ぐ
- ダメージで相手がきぜつするときは、今までどおりコインを投げない。守りのある盤面では、次の相手の番に、印刷の数のエネルギーで「にげる」ことができる
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import unittest

from kyuura_engine import EndTurn, ResolveDecision, Retreat, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.persistent import attack_effect_guard
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, W, P, F = "PMCG1-097", "PMCG1-099", "PMCG1-101", "PMCG1-102"

GRIMER = {"card": "PMCG6-007", "energy": [G]}  # ［ベトベトハンド］（0 番目。ダメージなし）
VENOMOTH = {"card": "PMCG6-022", "energy": [P], "evolved_from": "PMCG6-006"}  # ［げんかくおんぱ］（1 番目。10）
ARIADOS = {"card": "neo4-011", "energy": [G, G, G], "evolved_from": "neo2-003"}  # ［どくしばり］（1 番目。30）
OCTILLERY = {"card": "neo4-037", "energy": [W, F], "evolved_from": "NIP2-010"}  # ［しめつづける］（1 番目。20）
HAUNTER = {"card": "neo4-055", "energy": [P, P], "evolved_from": "PMCG3-029"}  # ［とりかこむ］（1 番目。20）

# (ワザを使うポケモン, ワザの番号, ダメージ, {コインの面: (［ひかりのはどう］が防ぐ要素, 守りなしの特殊状態, 守りなしの持続する効果)})
CASES = {
    "PMCG6-022#1": (VENOMOTH, 1, 10, {"HH": (("confusion",), ("confusion",), ()), "HT": (("confusion",), ("confusion",), ()),
                                      "TH": (("confusion",), ("confusion",), ()), "TT": ((), (), ())}),
    "neo4-011#1": (ARIADOS, 1, 30, {"H": (("poison", "leave_lock"), ("poison",), ("PeriodLeaveLock",)), "T": (("poison",), ("poison",), ())}),
    "neo4-037#1": (OCTILLERY, 1, 20, {"H": (("paralysis",), ("paralysis",), ()), "T": (("retreat_cost",), (), ("RetreatCostIncrease",))}),
    "neo4-055#1": (HAUNTER, 1, 20, {"H": (("sleep",), ("sleep",), ()), "T": (("retreat_lock",), (), ("CannotRetreat",))}),
}


def sides(text):
    return [H if x == "H" else T for x in text]


def board(attacker, defender="guard", coins="H", damage=20, bench=True):
    """主体 1 のやさしいカイリュー（にげる 2・闘エネルギー 3）が番 6 に［ひかりのはどう］を使い（guard）、または使わずに番を終え（none）、主体 0 の番 7。主体 0 のワザのコインは
    ``coins`` の順（そのあとは「うら」）。"""
    active = {"card": "neo4-094", "energy": [F, F, F], "damage": damage, "evolved_from": ["PMCG1-065", "neo4-093"]}
    st = build_test_state([{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": active, "bench": [RATTATA] if bench else [], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    if defender == "none":
        st = apply_command(st, EndTurn(1))
    else:
        st = apply_command(with_coin_results(st, H), UseAttack(1, 0))
    return with_coin_results(st, *sides(coins), *([T] * 4))


def run(st, attack, apply=apply_command, **kw):
    new = apply(st, UseAttack(0, attack), **kw)
    while new.decision is not None:
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (new.decision.options[0],)), **kw)
    return new


def attack_events(before, after):
    out = []
    for e in after.log[len(before.log):]:
        if e["kind"] == "turn_end":
            break
        out.append(dict(e))
    return out


def retreat(state, count=2):
    active = state.players[1].active
    return apply_command(state, Retreat(1, tuple(active.energy[:count]), state.players[1].bench[0].card))


def next_turn(state):
    """主体 1 の番 8 を終え、主体 0 の番 9 を終えて、主体 1 の番 10 へ。"""
    st = apply_command(with_coin_results(state, *([T] * 6)), EndTurn(1))
    return apply_command(with_coin_results(st, *([T] * 6)), EndTurn(0))


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class GuardedTest(unittest.TestCase):
    def test_damage_coins_and_effects_prevented(self):
        for rid, (attacker, attack, dealt, branches) in CASES.items():
            for coins, (prevented, _conditions, _effects) in branches.items():
                with self.subTest(registration=rid, coins=coins):
                    st = board(attacker, "guard", coins)
                    target = st.players[1].active
                    self.assertIsNotNone(attack_effect_guard(st, target))
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    self.assertEqual([(e["player"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [(0, s.value) for s in sides(coins)])
                    self.assertEqual([e["amount"] for e in ev if e["kind"] == "damage"], [dealt])
                    self.assertEqual(sorted(e["element"] for e in ev if e["kind"] == "effect_prevented" and e["pokemon_id"] == target.pokemon_id), sorted(prevented))
                    self.assertEqual([e for e in ev if e["kind"] in ("special_condition", "persistent_effect_added")], [])
                    active = done.players[1].active
                    self.assertEqual((active.damage, active.conditions.names(), active.persistent_effects), (20 + dealt, (), ()))
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                    moved = retreat(done)  # 印刷の数（2）で「にげる」ことができる（このワザの制限はない）
                    self.assertEqual(moved.card_def(moved.players[1].active.card).id, RATTATA)

    def test_knocked_out_by_the_damage_no_coin(self):
        for rid, (attacker, attack, dealt, branches) in CASES.items():
            for coins in branches:
                with self.subTest(registration=rid, coins=coins):
                    st = board(attacker, "guard", coins, damage=100 - dealt)
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    self.assertEqual([e for e in ev if e["kind"] in ("coin_flip", "effect_prevented", "special_condition", "persistent_effect_added")], [])
                    self.assertEqual(len(done.players[0].prizes), 5)
                    self.assertEqual(done.card_def(done.players[1].active.card).id, RATTATA)

    def test_poison_hand_switch_prevented(self):
        for side in (H, T):
            with self.subTest(side=side):
                st = board(GRIMER, "guard", side.value[0].upper())
                target = st.players[1].active
                done = run(st, 0)
                ev = attack_events(st, done)
                self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip"], [side.value])
                self.assertEqual([e["element"] for e in ev if e["kind"] == "effect_prevented"], ["forced_switch"] if side is H else [])
                self.assertEqual([e for e in ev if e["kind"] in ("forced_switch", "special_condition")], [])
                self.assertIs(done.players[1].active.pokemon_id, target.pokemon_id)
                self.assertEqual(done.players[1].active.conditions.names(), ())
                self.assertEqual([p.conditions.names() for p in done.players[1].bench], [()])
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_every_preflight_mode_matches_the_direct_command(self):
        boards = [(GRIMER, 0, c, d, 20, b) for c in ("H", "T") for d in ("guard", "none") for b in (True, False)]
        for _rid, (attacker, attack, dealt, branches) in CASES.items():
            boards += [(attacker, attack, c, d, dmg, True) for c in branches for d, dmg in (("guard", 20), ("guard", 100 - dealt), ("none", 20))]
        for attacker, attack, coins, defender, damage, bench in boards:
            st = board(attacker, defender, coins, damage, bench)
            direct = run(st, attack)
            for mode in PREFLIGHT_MODES:
                with self.subTest(card=attacker["card"], coins=coins, defender=defender, damage=damage, bench=bench, mode=mode):
                    self.assertEqual(full(run(st, attack, apply_kernel, preflight=mode)), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_without_the_guard_the_text_applies_and_expires(self):
        for rid, (attacker, attack, dealt, branches) in CASES.items():
            for coins, (_prevented, conditions, effects) in branches.items():
                with self.subTest(registration=rid, coins=coins):
                    done = run(board(attacker, "none", coins), attack)
                    active = done.players[1].active
                    self.assertEqual(active.conditions.names(), conditions)
                    self.assertEqual(sorted(type(x).__name__ for x in active.persistent_effects), list(effects))
                    if effects == ("PeriodLeaveLock",) or effects == ("CannotRetreat",):
                        with self.assertRaises(IllegalActionError):
                            retreat(done, 3)
                    if effects == ("RetreatCostIncrease",):
                        with self.assertRaises(IllegalActionError):
                            retreat(done, 2)
                        self.assertEqual(done.card_def(retreat(done, 3).players[1].active.card).id, RATTATA)
                    if effects:
                        later = next_turn(done)
                        self.assertEqual(later.players[1].active.persistent_effects, ())
                        self.assertEqual(later.card_def(retreat(later).players[1].active.card).id, RATTATA)  # 次の相手の番が終わると消える

    def test_poison_hand_attacker_chooses_and_only_the_new_active_is_poisoned(self):
        st = board(GRIMER, "none", "H")
        new = apply_command(st, UseAttack(0, 0))
        self.assertEqual((new.decision.kind, new.decision.player), ("forced_switch", 0))  # 選ぶのはワザを使った側
        done = apply_command(new, ResolveDecision(0, new.decision.id, (new.decision.options[0],)))
        self.assertEqual(done.card_def(done.players[1].active.card).id, RATTATA)
        self.assertEqual(done.players[1].active.conditions.names(), ("poison",))
        self.assertEqual([(done.card_def(p.card).id, p.conditions.names()) for p in done.players[1].bench], [("neo4-094", ())])
        tails = run(board(GRIMER, "none", "T"), 0)
        self.assertEqual((tails.card_def(tails.players[1].active.card).id, tails.players[1].active.conditions.names()), ("neo4-094", ()))

    def test_poison_hand_without_a_bench_no_coin(self):
        for defender in ("guard", "none"):
            with self.subTest(defender=defender):
                st = board(GRIMER, defender, "H", bench=False)
                done = run(st, 0)
                ev = attack_events(st, done)
                self.assertEqual([e for e in ev if e["kind"] == "coin_flip"], [])
                self.assertEqual([e["kind"] for e in ev if e["kind"] == "forced_switch_skipped"], ["forced_switch_skipped"])
                self.assertEqual(done.players[1].active.conditions.names(), ())


class ExcludedTest(unittest.TestCase):
    def test_other_shapes_keep_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        # ［やみのこえ］（相手がきぜつしなかったらコイン 2 枚。v0.237 から［ねころぶ］は受理するので変えた）
        for attacker, attack in (({"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, 1), ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0)):  # v0.234 から［はかいのうず］も受理するので［ツイスター］に変えた。v0.231 から［からまるいと］（ES1-002）は受理するので［クリスタルビーム］に、v0.232 から［クリスタルビーム］も受理するので［スミをかける］に、v0.233 から［スミをかける］も受理するので［はかいのうず］に変えた
            for coins in ("H", "T"):
                with self.subTest(card=attacker["card"], coins=coins):
                    st = board(attacker, "guard", coins)
                    before = full(st)
                    direct = apply_command(st, UseAttack(0, attack))
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(full(apply_kernel(st, UseAttack(0, attack), preflight=mode)), full(direct))
                    guarded = st.players[1].active
                    self.assertEqual((direct.decision, direct.players[1].active.pokemon_id, direct.players[1].active.energy), (None, guarded.pokemon_id, guarded.energy))
                    self.assertEqual(full(st), before)

    def test_neutral_shield_hc3_unchanged(self):
        state, command = neutral_shield_hc3_board(0)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                with self.assertRaises(EngineError) as raised:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(raised.exception.code, "UNRESOLVED_PREVENTED_EFFECT_COIN")

    def test_the_paths_are_shared_code(self):
        self.assertIn("allow_light_pulse", inspect.getsource(PR.ForceSwitch.run))
        self.assertIn("allow_light_pulse", inspect.getsource(PR.OpponentPeriodLock.run))
        self.assertIn("allow_light_pulse", inspect.getsource(PR.effect_coin_questions))
        self.assertIn("OpponentRetreatCostIncrease", inspect.getsource(PR.Coin.light_pulse_whole_coin_path))


if __name__ == "__main__":
    unittest.main()
