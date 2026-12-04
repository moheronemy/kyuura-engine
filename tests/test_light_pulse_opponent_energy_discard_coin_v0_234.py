"""v0.234: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、この要素のコインで相手のエネルギーカードのトラッシュを決める 6 登録のワザを使う（docs/light-pulse-opponent-energy-discard-coin-v0.234.md。v0.228〜v0.233 と
同じ、カード文面に基づく実装解釈。当時の直接裁定は未確認）。0.233.0 ではどれも HC3（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- 相手の対戦ポケモンだけ（［ようかい］ES3-006#1・［サイコブラスト］ES3-026#1・［はかいのうず］PMCG5-029#0・［はかいのいちげき］neo4-039#0）: ダメージは今までどおり与え、
  コインを投げ、「おもて」でもトラッシュを防ぐ（選ぶ決定を出さない。エネルギーは残り、次の番のワザに使える）
- 相手の場のポケモン全員（［スーパーデストロイ］PMCG5-032#1・［やきつくす］neo3-023#1。ワザの最後の要素）: 守られたカイリューのトラッシュだけを防ぎ、エネルギーのついた控えは
  今までどおり選んでトラッシュする。［やきつくす］の自分の炎エネルギーのトラッシュ・相手へのダメージ・控えへの 10 ダメージはコインの前に今までどおり
- 守りなしでは今までどおり（ワザを使ったプレイヤーが基本・特殊エネルギーから 1 枚選び、そのカードだけをトラッシュ）。ダメージで相手がきぜつする・エネルギーカードがない・
  タケシの保護のときはコインを投げない。［ニュートラルシールド］とほかの形（選ぶ特殊状態・ついているカードを手札にもどす）は HC3 のまま
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import re
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, R, W, P, F, DCE = "PMCG1-097", "PMCG1-098", "PMCG1-099", "PMCG1-101", "PMCG1-102", "PMCG1-096"
DRAGONITE, DRAGONAIR, DRATINI, MEW, ZAPDOS, ONIX, BROCK = "neo4-094", "neo4-093", "PMCG1-065", "PR1-005", "PMCG1-042", "PMCG5-048", "PMCG5-090"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
DISCARD = "discard_opponent_energy"

# 登録: (ワザを使うポケモン, ワザの番号, ダメージ)
ACTIVE_ONLY = {
    "ES3-006#1": ({"card": "ES3-006", "energy": [G, G], "evolved_from": "ES3-005"}, 1, 20),  # ［ようかい］
    "ES3-026#1": ({"card": "ES3-026", "energy": [P, P, DCE]}, 1, 30),  # ［サイコブラスト］
    "PMCG5-029#0": ({"card": "PMCG5-029", "energy": [W, DCE], "evolved_from": "PMCG5-022"}, 0, 20),  # ［はかいのうず］
    "neo4-039#0": ({"card": "neo4-039", "energy": [W, W, W], "evolved_from": ["neo4-028", "neo4-036"]}, 0, 50),  # ［はかいのいちげき］
}
DESTROY = ({"card": "PMCG5-032", "energy": [P, W], "evolved_from": "PMCG5-021"}, 1, 0)  # ［スーパーデストロイ］
BURN = ({"card": "neo3-023", "energy": [W, W, R, R]}, 1, 50)  # ［やきつくす］
EACH = {"PMCG5-032#1": DESTROY, "neo3-023#1": BURN}
BENCHES = {"plain": {"card": RATTATA}, "rich": {"card": RATTATA, "energy": [F], "damage": 10}, "frail": {"card": RATTATA, "energy": [F], "damage": 20}}


def defender(kind, damage):
    light = {"card": DRAGONITE, "energy": [F, F, DCE], "evolved_from": [DRATINI, DRAGONAIR], "damage": damage}
    return {"guard": light, "none_light": light, "noenergy": {"card": ZAPDOS, "energy": [], "damage": damage},
            "brock": {"card": ONIX, "energy": [F, F], "trainers": [(BROCK, None)]}, "neutral": {"card": MEW, "energy": [P, DCE]}}[kind]


def board(spec, kind="guard", coins=(H,), damage=20, bench="plain"):
    """主体 1 の対戦ポケモン（guard: 番 6 に［ひかりのはどう］を使うやさしいカイリュー（闘エネルギー 2・無色2個エネルギー。［きせきのかぜ］で無色2個エネルギーは無色 1 個ぶん）、
    none_light: 使わずに番を終えるやさしいカイリュー、noenergy: エネルギーのないサンダー、brock: タケシの保護のついたタケシのイワーク、neutral: ミュウ）。控えは ``bench``
    のコラッタ（plain: エネルギーなし、rich: 闘エネルギー 1・ダメージ 10、frail: 闘エネルギー 1・ダメージ 20（HP 30））。主体 0 の控えはコラッタ 3。番 7 に主体 0 がワザを使う。"""
    st = build_test_state([{"active": spec[0], "bench": [RATTATA] * 3, "deck": [RATTATA] * 6},
                           {"active": defender(kind, damage), "bench": [BENCHES[bench]], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *coins, *([T] * 6))
    return settle(apply_command(st, UseAttack(1, 0)) if kind == "guard" else apply_command(st, EndTurn(1)))


def settle(state, apply=apply_command, pick=None, **kw):
    """決定に答える（相手のエネルギーのトラッシュで、相手の対戦ポケモンについているカードを選ぶときは ``pick`` のカード ID のカード、ほかは最初の選択肢から選ぶ数だけ）。"""
    while state.decision is not None:
        state = settle_one(state, apply, pick, **kw)
    return state


def attack(state, index, apply=apply_command, pick=None, **kw):
    """ワザを使い、決定に答える。答えた相手のエネルギーのトラッシュの決定（対象のポケモン ID・選択肢のカード ID）も返す。"""
    asked = []
    new = apply(state, UseAttack(0, index), **kw)
    while new.decision is not None:
        d = new.decision
        if d.kind == DISCARD:
            asked.append((d.context_value("target", None), sorted(new.cards[o].card_id for o in d.options)))
        new = settle_one(new, apply, pick, **kw)
    return new, [dict(e) for e in new.log[len(state.log):]], asked


def settle_one(state, apply, pick, **kw):
    """決定 1 つに答える（``settle`` と同じ選び方）。"""
    d = state.decision
    if pick is not None and d.kind == DISCARD and d.context_value("target", None) == state.players[1].active.pokemon_id:
        value = (next(o for o in d.options if state.cards[o].card_id == pick),)
    else:
        value = tuple(d.options[:max(1, d.min_choices)])
    return apply(state, ResolveDecision(d.player, d.id, value), **kw)


def coins(events):
    return [(e["source"], e["result"]) for e in events if e["kind"] == "coin_flip"]


def kinds(events, kind):
    return [e for e in events if e["kind"] == kind]


def energy(state, pokemon):
    return [state.cards[u].card_id for u in pokemon.energy]


def discarded(state, events, player=1):
    return [(e["pokemon_id"], state.cards[e["energy"]].card_id) for e in events if e["kind"] == "discard_attached_energy" and e["player"] == player]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


class GuardedActiveOnlyTest(unittest.TestCase):
    def test_damage_coin_and_discard_prevented_without_choice(self):
        for rid, spec in ACTIVE_ONLY.items():
            for side in (H, T):
                with self.subTest(rid=rid, side=side):
                    st = board(spec, coins=(side,))
                    guard = st.players[1].active
                    done, ev, asked = attack(st, spec[1])
                    self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [spec[2]])
                    self.assertEqual(coins(ev), [("attack", side.value)])
                    self.assertEqual(asked, [])  # トラッシュするカードを選ぶ決定を出さない
                    self.assertEqual([(e["pokemon_id"], e["element"]) for e in kinds(ev, "effect_prevented")],
                                     [(guard.pokemon_id, "energy_discard")] if side is H else [])
                    self.assertEqual(discarded(done, ev), [])
                    self.assertEqual(energy(done, done.players[1].active), [F, F, DCE])
                    self.assertEqual(done.players[1].active.damage, 20 + spec[2])
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                    after, ev8, _ = attack_by_player1(done)  # 残ったエネルギーで番 8 に［ひかりのはどう］を使える
                    self.assertEqual([e["amount"] for e in kinds(ev8, "damage")], [40])

    def test_preflight_modes_match_direct(self):
        for rid, spec in ACTIVE_ONLY.items():
            for side in (H, T):
                with self.subTest(rid=rid, side=side):
                    st = board(spec, coins=(side,))
                    direct, _, _ = attack(st, spec[1])
                    for mode in PREFLIGHT_MODES:
                        done, _, _ = attack(st, spec[1], apply_kernel, preflight=mode)
                        self.assertEqual(full(done), full(direct))

    def test_knocked_out_by_damage_flips_no_coin(self):
        for rid, spec in ACTIVE_ONLY.items():
            with self.subTest(rid=rid):
                done, ev, asked = attack(board(spec, damage=100 - spec[2]), spec[1])
                self.assertEqual((coins(ev), asked, len(kinds(ev, "knock_out"))), ([], [], 1))


def attack_by_player1(state):
    new = settle(apply_command(state, UseAttack(1, 0)))
    return new, [dict(e) for e in new.log[len(state.log):]], []


class GuardedEachBenchTest(unittest.TestCase):
    def test_guarded_active_prevented_bench_still_chosen(self):
        for rid, spec in EACH.items():
            for side in (H, T):
                for bench in ("plain", "rich"):
                    with self.subTest(rid=rid, side=side, bench=bench):
                        st = board(spec, coins=(side,), bench=bench)
                        guard, rat = st.players[1].active, st.players[1].bench[0]
                        done, ev, asked = attack(st, spec[1])
                        self.assertEqual(coins(ev), [("attack", side.value)])
                        self.assertEqual([e["pokemon_id"] for e in kinds(ev, "effect_prevented")], [guard.pokemon_id] if side is H else [])
                        self.assertEqual(asked, [(rat.pokemon_id, [F])] if side is H and bench == "rich" else [])
                        self.assertEqual(discarded(done, ev), [(rat.pokemon_id, F)] if side is H and bench == "rich" else [])
                        self.assertEqual(energy(done, done.players[1].active), [F, F, DCE])
                        self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))

    def test_burn_keeps_its_order(self):
        st = board(BURN, coins=(H,), bench="frail")
        done, ev, asked = attack(st, BURN[1])
        order = [e["kind"] for e in ev if e["kind"] in ("discard_energy", "discard_attached_energy", "damage", "knock_out", "coin_flip", "effect_prevented")]
        # 自分の炎エネルギー 2 枚 → 相手へのダメージ → 控えへの 10 ダメージ（HP 以上になった控えは処理の対象がない）→ コイン → カイリューへのトラッシュを防ぐ → きぜつ
        self.assertEqual(order, ["discard_energy", "discard_energy", "damage", "damage", "coin_flip", "effect_prevented", "knock_out"])
        self.assertEqual([st.cards[e["energy"]].card_id for e in kinds(ev, "discard_energy")], [R, R])
        self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [50, 10])
        self.assertEqual((coins(ev), asked, discarded(done, ev)), ([("attack", "heads")], [], []))
        self.assertEqual(energy(done, done.players[1].active), [F, F, DCE])
        done, ev, asked = attack(board(BURN, damage=50, bench="plain"), BURN[1])  # カイリューもきぜつ: コインを投げない
        self.assertEqual((coins(ev), asked), ([], []))


class UnguardedTest(unittest.TestCase):
    def test_attacker_chooses_one_card_and_only_it_goes(self):
        for rid, spec in {**ACTIVE_ONLY, **EACH}.items():
            for pick in (F, DCE):
                with self.subTest(rid=rid, pick=pick):
                    st = board(spec, "none_light", coins=(H,))
                    light = st.players[1].active
                    done, ev, asked = attack(st, spec[1], pick=pick)
                    self.assertEqual(coins(ev), [("attack", "heads")])
                    self.assertEqual(asked, [(light.pokemon_id, sorted([F, F, DCE]))])  # 基本・特殊エネルギーのどちらも選べる
                    self.assertEqual(discarded(done, ev), [(light.pokemon_id, pick)])
                    self.assertEqual(sorted(energy(done, done.players[1].active)), sorted([F, DCE] if pick == F else [F, F]))
                    self.assertEqual(kinds(ev, "effect_prevented"), [])
            with self.subTest(rid=rid, side=T):
                done, ev, asked = attack(board(spec, "none_light", coins=(T,)), spec[1])
                self.assertEqual((coins(ev), asked, discarded(done, ev)), ([("attack", "tails")], [], []))

    def test_no_target_flips_no_coin(self):
        for rid, spec in {**ACTIVE_ONLY, **EACH}.items():
            for kind in ("noenergy", "brock"):
                with self.subTest(rid=rid, kind=kind):
                    st = board(spec, kind, coins=(H,))
                    done, ev, asked = attack(st, spec[1])
                    self.assertEqual((coins(ev), asked, discarded(done, ev)), ([], [], []))
                    self.assertEqual(energy(done, done.players[1].active), energy(st, st.players[1].active))


class ExcludedTest(unittest.TestCase):
    def test_other_shapes_keep_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        for attacker, index in (({"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, 1),  # ［やみのこえ］（相手がきぜつしなかったらコイン 2 枚。v0.237 から［ねころぶ］は受理するので変えた）
                                ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0)):  # ［ツイスター］（ついているカードを手札にもどす）
            for side in (H, T):
                with self.subTest(card=attacker["card"], side=side):
                    st = board((attacker, index, 0), coins=(side,))
                    before = full(st)
                    direct = apply_command(st, UseAttack(0, index))
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(full(apply_kernel(st, UseAttack(0, index), preflight=mode)), full(direct))
                    guarded = st.players[1].active
                    self.assertEqual((direct.decision, direct.players[1].active.pokemon_id, direct.players[1].active.energy), (None, guarded.pokemon_id, guarded.energy))
                    self.assertEqual(full(st), before)

    def test_neutral_shield_hc3_unchanged(self):
        for spec in (ACTIVE_ONLY["ES3-006#1"], ACTIVE_ONLY["PMCG5-029#0"], ACTIVE_ONLY["neo4-039#0"], DESTROY):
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
        self.assertIn("light_pulse_effect_coin_path", inspect.getsource(PR.DiscardOpponentEnergy.run))
        source = inspect.getsource(PR.DiscardOpponentEnergy.light_pulse_effect_coin_path)
        self.assertIn("_light_pulse_lock_coin_path", source)
        self.assertIn("_last_own_coin", source)
        self.assertIsNone(re.search(r'"(?:PMCG|PR|neo|ES|QSG)\d*-\d+"', source))  # カード ID で分けない


if __name__ == "__main__":
    unittest.main()
