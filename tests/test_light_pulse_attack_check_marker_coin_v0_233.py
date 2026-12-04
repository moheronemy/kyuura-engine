"""v0.233: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、この要素のコインで、相手がそれ以後ワザを使うときにコインを投げさせる効果か、相手にのせるマーカーだけを決める 4 登録のワザを使う
（docs/light-pulse-attack-check-marker-coin-v0.233.md。v0.228〜v0.232 と同じ、カード文面に基づく実装解釈。当時の直接裁定は未確認）。0.232.0 ではどれも HC3
（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- ［スミをかける］PMCG5-024#0・［オクタンほう］neo3-019#1: ダメージは今までどおり与え、コインを投げ、「おもて」でも効果を防ぐ。次の番のワザに、この効果に由来するコインはない。
  すでに受けている効果は残り、そのコインは 1 枚だけ投げる
- ［あくまののろい］PR1-035#0・［やきこがす］neo1-020#1: コインを投げ、「おもて」でもマーカーをのせない（ポケモンチェックのくろこげのコインもない）。すでにのっているマーカーは残り、
  ［やきこがす］はコインを投げず、ポケモンチェックのコインは今までどおり
- 守りなしでは今までどおり（効果は番 10 にも残り、入れ替え・進化で消える。のろいマーカーの ×4、くろこげマーカーのポケモンチェック、進化での取りのぞき）。ダメージで相手が
  きぜつするときはコインを投げない。ほかの形（相手のエネルギーのトラッシュ）と［ニュートラルシールド］は HC3 のまま
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import re
import unittest

from kyuura_engine import EndTurn, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.commands import EvolvePokemon, PlayTrainer
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, R, W, P, F, DCE = "PMCG1-097", "PMCG1-098", "PMCG1-099", "PMCG1-101", "PMCG1-102", "PMCG1-096"
DRAGONITE, DRAGONAIR, NIDORAN_F, NIDORINA, MEW, SWITCH = "neo4-094", "neo4-093", "PMCG2-001", "PMCG2-008", "PR1-005", "PMCG1-073"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"

# 登録: (ワザを使うポケモン, ワザの番号, ダメージ)
CHECKS = {"PMCG5-024#0": ({"card": "PMCG5-024", "energy": [W, W]}, 0, 20),  # ［スミをかける］
          "neo3-019#1": ({"card": "neo3-019", "energy": [W, W, W], "evolved_from": "neo3-016"}, 1, 40)}  # ［オクタンほう］
CURSE = ({"card": "PR1-035", "energy": [P, W]}, 0, 0)  # ［あくまののろい］（ルージュラ。［つららパンチ］は 10・超タイプ）
CHAR = ({"card": "neo1-020", "energy": [R, R, R], "evolved_from": "neo1-018"}, 1, 30)  # ［やきこがす］
MARKERS = {"PR1-035#0": CURSE, "neo1-020#1": CHAR}


def defender(kind, damage, marker):
    light = {"card": DRAGONITE, "energy": [F, F, F], "evolved_from": ["PMCG1-065", DRAGONAIR], "damage": damage}
    active = {"guard": light, "none_light": light, "none": {"card": NIDORAN_F, "energy": [G, DCE], "damage": damage},
              "neutral": {"card": MEW, "energy": [P, DCE]}}[kind]
    return {**active, "markers": [marker]} if marker else active


def board(spec, kind="guard", coins=(H,), damage=20, marker=None, prior=False):
    """主体 1 の対戦ポケモン（guard: 番 6 に［ひかりのはどう］を使うやさしいカイリュー（闘エネルギー 3）、none_light: 使わずに番を終えるやさしいカイリュー、none: ニドラン♀（弱点 超。
    手札にニドリーナ）、neutral: ミュウ）。控えは闘エネルギー 1 のコラッタ、手札に［ポケモンいれかえ］。主体 0 の控えはコラッタ 3。``prior``: 番 7 に主体 0 が同じワザを「おもて」で
    使い（守りなし）、番 8 に主体 1 がワザを使うときのコインの「おもて」のあとに［ひかりのはどう］を使い、番 9 に主体 0 がワザを使う。コインは ``coins`` の順（準備のコインを含む）。"""
    attacker, index, _ = spec
    st = build_test_state([{"active": attacker, "bench": [RATTATA] * 3, "deck": [RATTATA] * 6},
                           {"active": defender(kind, damage, marker), "bench": [{"card": RATTATA, "energy": [F]}], "hand": [NIDORINA, SWITCH],
                            "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *coins, *([T] * 6))
    if prior:
        st = settle(apply_command(apply_command(st, EndTurn(1)), UseAttack(0, index)))
    return settle(apply_command(st, UseAttack(1, 0)) if kind == "guard" else apply_command(st, EndTurn(1)))


def settle(state, apply=apply_command, **kw):
    while state.decision is not None:
        state = apply(state, ResolveDecision(state.decision.player, state.decision.id, (state.decision.options[0],)), **kw)
    return state


def step(state, command):
    new = settle(apply_command(state, command))
    return new, [dict(e) for e in new.log[len(state.log):]]


def coins(events, source=None):
    return [(e["source"], e["result"]) for e in events if e["kind"] == "coin_flip" and (source is None or e["source"] == source)]


def kinds(events, kind):
    return [e for e in events if e["kind"] == kind]


def checks(pokemon):
    return [e for e in pokemon.persistent_effects if e.kind == "attack_coin_check"]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


def evolve(state):
    return EvolvePokemon(1, next(u for u in state.players[1].hand if state.cards[u].card_id == NIDORINA), state.players[1].active.pokemon_id)


def switch(state):
    return PlayTrainer(1, next(u for u in state.players[1].hand if state.cards[u].card_id == SWITCH))


class GuardedAttackCheckTest(unittest.TestCase):
    def test_damage_coin_and_effect_prevented_then_no_extra_coin(self):
        for rid, spec in CHECKS.items():
            for side in (H, T):
                with self.subTest(rid=rid, side=side):
                    st = board(spec, coins=(side,))
                    done, ev = step(st, UseAttack(0, spec[1]))
                    self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [spec[2]])
                    self.assertEqual(coins(ev), [("attack", side.value)])
                    self.assertEqual([e["element"] for e in kinds(ev, "effect_prevented")], ["attack_check"] if side is H else [])
                    self.assertEqual(checks(done.players[1].active), [])
                    self.assertEqual((done.decision, done.current_player, done.turn_number), (None, 1, 8))
                    for turn in (8, 10):
                        done, ev = step(with_coin_results(done, *([T] * 6)), UseAttack(1, 0))  # ［ひかりのはどう］（コインなし）
                        self.assertEqual(coins(ev, "attack_check"), [])
                        self.assertEqual(kinds(ev, "attack_failed"), [])
                        self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [40])
                        if turn == 8:
                            done, _ = step(done, EndTurn(0))

    def test_existing_effect_keeps_its_one_coin(self):
        for rid, spec in CHECKS.items():
            for check in (H, T):
                with self.subTest(rid=rid, check=check):
                    st = board(spec, coins=(H, H, H, check), damage=0, prior=True)  # 番 7 のワザ・番 8 のワザを使うときのコイン・番 9 のワザ
                    self.assertEqual((st.turn_number, len(checks(st.players[1].active))), (9, 1))
                    done, ev = step(st, UseAttack(0, spec[1]))
                    self.assertEqual(coins(ev), [("attack", "heads")])
                    self.assertEqual([e["element"] for e in kinds(ev, "effect_prevented")], ["attack_check"])
                    self.assertEqual(len(checks(done.players[1].active)), 1)
                    done, ev = step(done, UseAttack(1, 0))
                    self.assertEqual(coins(ev, "attack_check"), [("attack_check", check.value)])
                    self.assertEqual([e["reason"] for e in kinds(ev, "attack_failed")], [] if check is H else ["attack_check"])

    def test_knocked_out_by_the_damage_no_coin(self):
        for rid, spec in {**CHECKS, "neo1-020#1": CHAR}.items():
            with self.subTest(rid=rid):
                done, ev = step(board(spec, damage=100 - spec[2]), UseAttack(0, spec[1]))
                self.assertEqual(coins(ev, "attack"), [])
                self.assertEqual(len(kinds(ev, "knock_out")), 1)
                self.assertEqual(len(done.players[0].prizes), 5)


class GuardedMarkerTest(unittest.TestCase):
    def test_marker_prevented(self):
        for rid, spec in MARKERS.items():
            for side in (H, T):
                with self.subTest(rid=rid, side=side):
                    done, ev = step(board(spec, coins=(side, T, T)), UseAttack(0, spec[1]))
                    self.assertEqual(coins(ev, "attack"), [("attack", side.value)])
                    self.assertEqual(coins(ev, "pokemon_check"), [])
                    self.assertEqual([e["element"] for e in kinds(ev, "effect_prevented")], ["marker"] if side is H else [])
                    self.assertEqual(kinds(ev, "marker_added"), [])
                    self.assertEqual(list(done.players[1].active.markers), [])
                    self.assertEqual(done.players[1].active.damage, 20 + spec[2])
                    self.assertEqual((done.current_player, done.turn_number), (1, 8))
                    done, ev = step(done, EndTurn(1))
                    self.assertEqual((coins(ev, "pokemon_check"), kinds(ev, "char_check")), ([], []))

    def test_existing_markers_stay(self):
        done, ev = step(board(CURSE, marker="curse"), UseAttack(0, 0))
        self.assertEqual(coins(ev), [("attack", "heads")])
        self.assertEqual([m.kind for m in done.players[1].active.markers], ["curse"])
        for side in (H, T):
            with self.subTest(char=side):
                st = board(CHAR, coins=(H, side), marker="char")  # 番 6 のポケモンチェックのくろこげのコイン・番 7 のポケモンチェック
                done, ev = step(st, UseAttack(0, 1))
                self.assertEqual(coins(ev), [("pokemon_check", side.value)])  # ［やきこがす］のコインはない
                self.assertEqual(kinds(ev, "effect_prevented"), [])
                self.assertEqual([m.kind for m in done.players[1].active.markers], ["char"])
                self.assertEqual(done.players[1].active.damage, 20 + 30 + (20 if side is T else 0))


class ModesTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for rid, spec in {**CHECKS, **MARKERS}.items():
            for side in (H, T):
                with self.subTest(rid=rid, side=side):
                    st = board(spec, coins=(side, T, T))
                    direct = settle(apply_command(st, UseAttack(0, spec[1])))
                    for mode in PREFLIGHT_MODES:
                        got = settle(apply_kernel(st, UseAttack(0, spec[1]), preflight=mode), apply_kernel, preflight=mode)
                        self.assertEqual(full(got), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_attack_check_lasts_and_leaves(self):
        for rid, spec in CHECKS.items():
            with self.subTest(rid=rid):
                done, ev = step(board(spec, "none_light", coins=(H, T, H)), UseAttack(0, spec[1]))
                self.assertEqual(len(checks(done.players[1].active)), 1)
                done, ev = step(done, UseAttack(1, 0))
                self.assertEqual((coins(ev, "attack_check"), [e["reason"] for e in kinds(ev, "attack_failed")]), ([("attack_check", "tails")], ["attack_check"]))
                done, _ = step(done, EndTurn(0))
                done, ev = step(done, UseAttack(1, 0))
                self.assertEqual(coins(ev, "attack_check"), [("attack_check", "heads")])
                self.assertEqual(len(kinds(ev, "attack_failed")), 0)
                for leave, reason in ((switch, "switch"), (evolve, "evolve")):
                    st, _ = step(board(spec, "none", coins=(H, T), damage=0), UseAttack(0, spec[1]))
                    st, ev = step(st, leave(st))
                    self.assertEqual([(e["persistent_effect"], e["reason"]) for e in kinds(ev, "persistent_effect_removed")], [("attack_coin_check", reason)])
                    self.assertEqual(checks(st.players[1].active), [])

    def test_markers_and_their_effects(self):
        st, _ = step(board(CURSE, "none", damage=0), UseAttack(0, 0))
        self.assertEqual([m.kind for m in st.players[1].active.markers], ["curse"])
        punched, ev = step(step(st, EndTurn(1))[0], UseAttack(0, 1))
        self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [40])  # ×4
        evolved, ev = step(st, evolve(st))
        self.assertEqual([(e["marker"], e["reason"]) for e in kinds(ev, "marker_removed")], [("curse", "evolve")])
        punched, ev = step(step(evolved, EndTurn(1))[0], UseAttack(0, 1))
        self.assertEqual([e["amount"] for e in kinds(ev, "damage")], [20])  # ×2
        st, ev = step(board(CHAR, "none", coins=(H, T, H), damage=0), UseAttack(0, 1))
        self.assertEqual(coins(ev), [("attack", "heads"), ("pokemon_check", "tails")])
        self.assertEqual(st.players[1].active.damage, 50)
        st, ev = step(st, EndTurn(1))
        self.assertEqual(coins(ev, "pokemon_check"), [("pokemon_check", "heads")])
        done, ev = step(board(CHAR, "none_light", coins=(T, T)), UseAttack(0, 1))
        self.assertEqual((coins(ev), kinds(ev, "marker_added")), ([("attack", "tails")], []))


class ExcludedTest(unittest.TestCase):
    def test_other_shapes_keep_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        # v0.234 から相手のエネルギーのトラッシュ（［サイコブラスト］・［はかいのうず］）も受理するので、選ぶ特殊状態の［デルタビーム］と、ついているカードを手札にもどす
        # ［ツイスター］に変え、v0.235 から［デルタビーム］も受理するので、自分もねむりにする［ねころぶ］に変えた
        for attacker, index in (({"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, 1),  # ［やみのこえ］（相手がきぜつしなかったらコイン 2 枚。v0.237 から［ねころぶ］は受理するので変えた）
                                ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0)):  # ［ツイスター］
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
        for spec in (CHECKS["neo3-019#1"], CHAR):
            with self.subTest(card=spec[0]["card"]):
                st = board(spec, "neutral")
                before = full(st)
                self.assertEqual(code_of(self, lambda: apply_command(st, UseAttack(0, spec[1]))), HC3)
                self.assertEqual(full(st), before)
        state, command = neutral_shield_hc3_board(0)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(code_of(self, lambda: apply_kernel(with_coin_results(state, H), command, preflight=mode)), HC3)

    def test_the_paths_are_shared_code(self):
        for cls in (PR.OpponentAttackCheck, PR.PlaceMarker):
            self.assertIn("allow_light_pulse", inspect.getsource(cls.run))
            source = inspect.getsource(cls.light_pulse_effect_coin_path)
            self.assertIn("_light_pulse_lock_coin_path", source)
            self.assertIsNone(re.search(r'"(?:PMCG|PR|neo|ES|QSG)\d*-\d+"', source))  # カード ID で分けない


if __name__ == "__main__":
    unittest.main()
