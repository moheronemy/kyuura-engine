"""v0.231: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、この要素のコインで相手の対戦ポケモンの移動の禁止か入れ替えだけを決め、ほかの要素が同じ相手への通常のダメージだけ（かダメージなし）の 12 登録のワザを使う
（docs/light-pulse-move-lock-switch-coin-v0.231.md。v0.228〜v0.230 と同じ、カード文面に基づく実装解釈。当時の直接裁定は未確認）。0.230.0 ではどれも HC3
（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- バトル場をはなれられない（［からまるいと］ES1-002・QSG-002、［からみつく］ES2-004）・「にげる」ことができない（［クモのす］neo1-011。以後、バトル場をはなれるまで）・次の相手の番に
  「にげる」ことができない（［いわふうじ］ES2-024・QSG-037、［ようかいえき］PMCG2-016、［だきつく］PMCG6-052）: ダメージは今までどおり与え、コインを投げ、「おもて」でも禁止を防ぐ
- 入れ替え（［いかくこうげき］PMCG3-004・［ほえる］neo1-061 は相手が選ぶ。［ゆうわく］PMCG4-048・PR1-019 はワザを使った側が選ぶ）: コインを投げ、「おもて」でも入れ替えを防ぎ、選ぶ
  決定を出さない。相手に控えがいなければ、今までどおり［いかくこうげき］・［ほえる］はコインを投げず、［ゆうわく］は使えない
- 守りなしでは、バトル場をはなれられない効果は「にげる」と［ポケモンいれかえ］の両方を止め（［ポケモンいれかえ］は今までどおり UNRESOLVED_LEAVE_LOCK_NO_EFFECT）、「にげる」の禁止は
  「にげる」だけを止める（［ポケモンいれかえ］で入れ替わり、はなれたポケモンの効果は消える）。次の相手の番の効果は番 10 に消え、［クモのす］は番 10 にも残る
- ダメージで相手がきぜつするときは、今までどおりコインを投げない
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, Retreat, UseAttack, apply_command, state_to_dict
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
DRAGONITE, SWITCH = "neo4-094", "PMCG1-073"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"

# 登録: (ワザを使うポケモン, ワザの番号, やさしいカイリューへのダメージ, ［ひかりのはどう］が防ぐ要素, 守りなしの持続する効果)
LOCKS = {
    "ES1-002#1": ({"card": "ES1-002", "energy": [G]}, 1, 10, "leave_lock", "PeriodLeaveLock"),  # ［からまるいと］
    "QSG-002#1": ({"card": "QSG-002", "energy": [G]}, 1, 10, "leave_lock", "PeriodLeaveLock"),
    "ES2-004#0": ({"card": "ES2-004", "energy": [G]}, 0, 10, "leave_lock", "PeriodLeaveLock"),  # ［からみつく］（きぜつのときをのぞく）
    "neo1-011#0": ({"card": "neo1-011", "energy": [G], "evolved_from": "neo2-003"}, 0, 0, "retreat_lock", "PeriodRetreatLock"),  # ［クモのす］（ダメージなし）
    "ES2-024#1": ({"card": "ES2-024", "energy": [F, F]}, 1, 0, "retreat_lock", "CannotRetreat"),  # ［いわふうじ］（闘の 20。抵抗力で 0）
    "QSG-037#1": ({"card": "QSG-037", "energy": [F, F]}, 1, 0, "retreat_lock", "CannotRetreat"),
    "PMCG2-016#1": ({"card": "PMCG2-016", "energy": [G, G], "evolved_from": ["PMCG2-005", "PMCG2-011"]}, 1, 20, "retreat_lock", "CannotRetreat"),  # ［ようかいえき］
    "PMCG6-052#1": ({"card": "PMCG6-052", "energy": [P, P]}, 1, 20, "retreat_lock", "CannotRetreat"),  # ［だきつく］
}
# 登録: (ワザを使うポケモン, ワザの番号, ダメージ, 選ぶプレイヤー, 控えがいないと使えない)
SWITCHES = {
    "PMCG3-004#0": ({"card": "PMCG3-004", "energy": [G], "evolved_from": "PMCG4-001"}, 0, 10, 1, False),  # ［いかくこうげき］
    "PMCG4-048#0": ({"card": "PMCG4-048", "energy": [F], "evolved_from": "PMCG2-036"}, 0, 0, 0, True),  # ［ゆうわく］
    "PR1-019#0": ({"card": "PR1-019", "energy": [F], "evolved_from": "PMCG2-036"}, 0, 0, 0, True),
    "neo1-061#0": ({"card": "neo1-061", "energy": [F]}, 0, 0, 1, False),  # ［ほえる］
}
KO = [(rid, LOCKS[rid][:3]) for rid in ("ES1-002#1", "ES2-004#0", "PMCG2-016#1", "PMCG6-052#1")] + [("PMCG3-004#0", SWITCHES["PMCG3-004#0"][:3])]


def board(attacker, defender="guard", coin=H, damage=20, bench=True):
    """主体 1 のやさしいカイリュー（HP 100・にげる 2・闘エネルギー 3・手札に［ポケモンいれかえ］）が番 6 に［ひかりのはどう］を使い（guard）、または使わずに番を終え（none）、主体 0 の
    番 7。主体 0 のワザのコインは ``coin``（そのあとは「うら」）。"""
    active = {"card": DRAGONITE, "energy": [F, F, F], "damage": damage, "evolved_from": ["PMCG1-065", "neo4-093"]}
    st = build_test_state([{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": active, "bench": [RATTATA] if bench else [], "hand": [SWITCH], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    if defender == "none":
        st = apply_command(st, EndTurn(1))
    else:
        st = apply_command(with_coin_results(st, H), UseAttack(1, 0))
    return with_coin_results(st, coin, *([T] * 4))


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


def play_switch(state):
    uid = next(u for u in state.players[1].hand if state.cards[u].card_id == SWITCH)
    new = apply_command(state, PlayTrainer(1, uid))
    while new.decision is not None:
        new = apply_command(new, ResolveDecision(new.decision.player, new.decision.id, (new.decision.options[0],)))
    return new


def next_turn(state):
    """主体 1 の番 8 を終え、主体 0 の番 9 を終えて、主体 1 の番 10 へ。"""
    st = apply_command(with_coin_results(state, *([T] * 6)), EndTurn(1))
    return apply_command(with_coin_results(st, *([T] * 6)), EndTurn(0))


def effects(pokemon):
    return sorted(type(x).__name__ for x in pokemon.persistent_effects)


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


class GuardedTest(unittest.TestCase):
    def test_locks_damage_coin_and_lock_prevented(self):
        for rid, (attacker, attack, dealt, element, _effect) in LOCKS.items():
            for side in (H, T):
                with self.subTest(registration=rid, side=side):
                    st = board(attacker, "guard", side)
                    target = st.players[1].active
                    self.assertIsNotNone(attack_effect_guard(st, target))
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    self.assertEqual([(e["player"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [(0, side.value)])
                    self.assertEqual([e["element"] for e in ev if e["kind"] == "effect_prevented" and e["pokemon_id"] == target.pokemon_id],
                                     [element] if side is H else [])
                    self.assertEqual([e for e in ev if e["kind"] == "persistent_effect_added"], [])
                    active = done.players[1].active
                    self.assertEqual((active.pokemon_id, active.damage, active.persistent_effects), (target.pokemon_id, 20 + dealt, ()))
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                    self.assertEqual(done.card_def(retreat(done).players[1].active.card).id, RATTATA)  # 印刷の数（2）で「にげる」ことができる
                    self.assertEqual(done.card_def(play_switch(done).players[1].active.card).id, RATTATA)

    def test_switches_prevented_without_a_choice(self):
        for rid, (attacker, attack, dealt, _chooser, _required) in SWITCHES.items():
            for side in (H, T):
                with self.subTest(registration=rid, side=side):
                    st = board(attacker, "guard", side)
                    target = st.players[1].active
                    done = apply_command(st, UseAttack(0, attack))
                    self.assertIsNone(done.decision)  # 入れ替えの決定を出さない
                    ev = attack_events(st, done)
                    self.assertEqual([e["result"] for e in ev if e["kind"] == "coin_flip"], [side.value])
                    self.assertEqual([e["element"] for e in ev if e["kind"] == "effect_prevented"], ["forced_switch"] if side is H else [])
                    self.assertEqual([e for e in ev if e["kind"] in ("forced_switch", "switch")], [])
                    active = done.players[1].active
                    self.assertEqual((active.pokemon_id, active.damage), (target.pokemon_id, 20 + dealt))
                    self.assertEqual((done.current_player, done.turn_number), (1, 8))
                    self.assertEqual(done.card_def(retreat(done).players[1].active.card).id, RATTATA)

    def test_knocked_out_by_the_damage_no_coin(self):
        for rid, (attacker, attack, dealt) in KO:
            with self.subTest(registration=rid):
                st = board(attacker, "guard", H, damage=100 - dealt)
                done = run(st, attack)
                ev = attack_events(st, done)
                self.assertEqual([e for e in ev if e["kind"] in ("coin_flip", "effect_prevented", "persistent_effect_added", "forced_switch")], [])
                self.assertEqual(len(done.players[0].prizes), 5)
                self.assertEqual(done.card_def(done.players[1].active.card).id, RATTATA)

    def test_without_a_bench(self):
        for rid, (attacker, attack, dealt, _chooser, required) in SWITCHES.items():
            for defender in ("guard", "none"):
                with self.subTest(registration=rid, defender=defender):
                    st = board(attacker, defender, H, bench=False)
                    if required:
                        before = full(st)
                        self.assertEqual(code_of(self, lambda: apply_command(st, UseAttack(0, attack))), "NO_OPPONENT_BENCH")
                        self.assertEqual(full(st), before)
                        continue
                    done = run(st, attack)
                    ev = attack_events(st, done)
                    self.assertEqual([e for e in ev if e["kind"] == "coin_flip"], [])
                    self.assertEqual([e["kind"] for e in ev if e["kind"] == "forced_switch_skipped"], ["forced_switch_skipped"])
                    self.assertEqual(done.players[1].active.damage, 20 + dealt)

    def test_every_preflight_mode_matches_the_direct_command(self):
        boards = [(a, i, s, d, 20, True) for a, i, *_ in [*LOCKS.values(), *SWITCHES.values()] for s in (H, T) for d in ("guard", "none")]
        boards += [(a, i, H, "guard", 100 - dealt, True) for _rid, (a, i, dealt) in KO]
        boards += [(a, i, H, d, 20, False) for a, i, _x, _c, required in SWITCHES.values() if not required for d in ("guard", "none")]
        for attacker, attack, side, defender, damage, bench in boards:
            st = board(attacker, defender, side, damage, bench)
            direct = run(st, attack)
            for mode in PREFLIGHT_MODES:
                with self.subTest(card=attacker["card"], side=side, defender=defender, damage=damage, bench=bench, mode=mode):
                    self.assertEqual(full(run(st, attack, apply_kernel, preflight=mode)), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_leave_locks_stop_retreat_and_switch_until_they_expire(self):
        for rid, (attacker, attack, _dealt, _element, effect) in LOCKS.items():
            if effect != "PeriodLeaveLock":
                continue
            with self.subTest(registration=rid):
                done = run(board(attacker, "none", H), attack)
                self.assertEqual(effects(done.players[1].active), [effect])
                self.assertEqual(code_of(self, lambda: retreat(done, 3)), "LEAVE_ACTIVE_PREVENTED")
                self.assertEqual(code_of(self, lambda: play_switch(done)), "UNRESOLVED_LEAVE_LOCK_NO_EFFECT")  # v0.93 の今までの止め方
                later = next_turn(done)
                self.assertEqual(later.players[1].active.persistent_effects, ())
                self.assertEqual(later.card_def(retreat(later).players[1].active.card).id, RATTATA)

    def test_retreat_locks_stop_only_retreat(self):
        for rid, (attacker, attack, _dealt, _element, effect) in LOCKS.items():
            if effect == "PeriodLeaveLock":
                continue
            with self.subTest(registration=rid):
                done = run(board(attacker, "none", H), attack)
                locked = done.players[1].active
                self.assertEqual(effects(locked), [effect])
                self.assertEqual(code_of(self, lambda: retreat(done, 3)), "RETREAT_PREVENTED")
                switched = play_switch(done)  # 「にげる」以外の入れ替えはできる。はなれたポケモンの効果は消える
                self.assertEqual(switched.card_def(switched.players[1].active.card).id, RATTATA)
                self.assertEqual([p.persistent_effects for p in switched.players[1].bench if p.pokemon_id == locked.pokemon_id], [()])
                later = next_turn(done)
                if effect == "PeriodRetreatLock":  # ［クモのす］: 以後（バトル場をはなれるまで）
                    self.assertEqual(effects(later.players[1].active), [effect])
                    self.assertEqual(code_of(self, lambda: retreat(later, 3)), "RETREAT_PREVENTED")
                else:  # 次の相手の番が終わると消える
                    self.assertEqual(later.players[1].active.persistent_effects, ())
                    self.assertEqual(later.card_def(retreat(later).players[1].active.card).id, RATTATA)

    def test_tails_no_lock(self):
        for rid, (attacker, attack, *_rest) in LOCKS.items():
            with self.subTest(registration=rid):
                done = run(board(attacker, "none", T), attack)
                self.assertEqual(done.players[1].active.persistent_effects, ())
                self.assertEqual(done.card_def(retreat(done).players[1].active.card).id, RATTATA)

    def test_switches_the_text_chooser_answers(self):
        for rid, (attacker, attack, dealt, chooser, _required) in SWITCHES.items():
            with self.subTest(registration=rid):
                st = board(attacker, "none", H)
                new = apply_command(st, UseAttack(0, attack))
                self.assertEqual((new.decision.kind, new.decision.player), ("forced_switch", chooser))
                done = apply_command(new, ResolveDecision(chooser, new.decision.id, (new.decision.options[0],)))
                self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                self.assertEqual(done.card_def(done.players[1].active.card).id, RATTATA)
                self.assertEqual([(done.card_def(p.card).id, p.damage) for p in done.players[1].bench], [(DRAGONITE, 20 + dealt)])
                tails = run(board(attacker, "none", T), attack)
                self.assertEqual(tails.card_def(tails.players[1].active.card).id, DRAGONITE)


class ExcludedTest(unittest.TestCase):
    def test_other_shapes_keep_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        # v0.232 から［こおりつかせる］（ワザの禁止）・［クリスタルビーム］（エネルギーをつける禁止）は受理するので、それ以後ワザを使うときのコインの［スミをかける］・［オクタンほう］に変え、
        # v0.233 からそれも受理するので、相手のエネルギーのトラッシュの［サイコブラスト］・［はかいのうず］に変え、v0.234 からそれも受理するので、選ぶ特殊状態の
        # ［デルタビーム］と、ついているカードを手札にもどす［ツイスター］に変え、v0.235 から［デルタビーム］も受理するので、自分もねむりにする［ねころぶ］に変えた
        for attacker, attack in (({"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, 1),  # ［やみのこえ］（相手がきぜつしなかったらコイン 2 枚。v0.237 から［ねころぶ］は受理するので変えた）
                                 ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0),  # ［ツイスター］
                                 ({"card": "neo4-078", "energy": [F, F], "evolved_from": "neo4-072"}, 0)):  # ［すくいなげ］（手札にもどす・入れ替え）
            for side in (H, T):
                with self.subTest(card=attacker["card"], side=side):
                    st = board(attacker, "guard", side)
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
                self.assertEqual(code_of(self, lambda: apply_kernel(with_coin_results(state, H), command, preflight=mode)), HC3)

    def test_the_paths_are_shared_code(self):
        self.assertIn("allow_light_pulse", inspect.getsource(PR.OpponentRetreatLock.run))
        self.assertIn("allow_light_pulse", inspect.getsource(PR.OpponentPeriodLock.run))
        self.assertIn("allow_light_pulse", inspect.getsource(PR.ForceSwitch.run))
        # v0.232 から、エネルギーをつける禁止（［クリスタルビーム］）も［ひかりのはどう］の経路（``OpponentAttachLock.light_pulse_effect_coin_path``）。特殊能力・進化の禁止は偽のまま
        self.assertIn("allow_light_pulse", inspect.getsource(PR._opponent_lock))


if __name__ == "__main__":
    unittest.main()
