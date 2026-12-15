"""v0.222: 「ワザをうけない」状態（ミュウツーの［バリアー］・やさしいハクリューの［まもりのはどう］。同じ持続する効果 ``AttackBarrier``）の相手に、この要素のコインで相手の対戦ポケモンに
マーカーをのせる 2 つのワザ（ルージュラ PR1-035 の［あくまののろい］: コイン →「おもて」ならのろいマーカー。マグマラシ neo1-020 の［やきこがす］: 30 → のっていなければコイン →
「おもて」ならくろこげマーカー）を使うとき、宣言を受け付けて通常どおりコインを投げる（v0.90・v0.91〜v0.221 は HC3 ``UNRESOLVED_PREVENTED_EFFECT_COIN``）。「おもて」でも、マーカーは
受けたポケモンへの効果なのでバリアーが防ぎ（ログ ``effect_prevented`` の ``marker``）、マーカーはのらない。のらないので、のろいマーカーの弱点の計算（×4）・くろこげマーカーの
ポケモンチェックのコインも起こらない（``PlaceMarker.barrier_coin_path``。v0.217 の ``_barrier_lock_coin_path`` と同じ条件）。（docs/barrier-marker-coin-v0.222.md。カード文面に
基づく実装解釈。当時の直接裁定は未確認）

- すでにのっているマーカーは変えない: のろいマーカーはそのまま残り（バリアーが終わったあとの弱点の計算は ×4）、くろこげマーカーがのっていれば［やきこがす］はコインを投げず、
  ポケモンチェックのコインは今までどおり投げる（ワザのダメージではない）
- 守られていなければ今までどおり: のろいマーカーは次の弱点のタイプのワザで ×4、くろこげマーカーはポケモンチェックの「うら」で 20。どちらも進化で取りのぞく
- 範囲の外（HC3 のまま）: バリアーでない無効（ミュウの［ニュートラルシールド］。進化ポケモンのワザだけを防ぐので、マグマラシ）
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.commands import EvolvePokemon
from kyuura_engine import effects as E
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.state import MARKER_CHAR, MARKER_CURSE
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
F, P, W, R, DCE = "PMCG1-102", "PMCG1-101", "PMCG1-099", "PMCG1-098", "PMCG1-096"
MEWTWO, DRAGONAIR, DRATINI, MEW, NIDORAN_F, NIDORINA = "PMCG1-050", "neo4-093", "PMCG1-065", "PR1-005", "PMCG2-001", "PMCG2-008"
JYNX, QUILAVA, CYNDAQUIL = "PR1-035", "neo1-020", "neo1-018"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
# 種類: (ワザの位置, 攻撃するポケモン, ダメージ, マーカー)
ATTACKS = {
    "curse": (0, {"card": JYNX, "energy": [P, W]}, 0, MARKER_CURSE),
    "char": (1, {"card": QUILAVA, "energy": [R, R, R], "evolved_from": CYNDAQUIL}, 30, MARKER_CHAR),
}
DEFENDERS = {
    "barrier": {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 20},  # ［バリアー］（超エネルギーを 1 枚トラッシュ）。HP 60・弱点 超
    "mamori": {"card": DRAGONAIR, "energy": [F, F, DCE], "evolved_from": DRATINI, "damage": 20},  # ［まもりのはどう］（「おもて」）
}


def players(attacker, defender):
    return [{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 5},
            {"active": defender, "bench": [{"card": RATTATA, "energy": [F]}], "hand": [NIDORINA], "deck": [RATTATA] * 5}]


def protected_board(attacker, protection, marker=None):
    defender = {**DEFENDERS[protection], **({"markers": [marker]} if marker else {})}
    st = build_test_state(players(attacker, defender), current_player=1, turn_number=6)
    st = apply_command(with_coin_results(st, H), UseAttack(1, 1))
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def plain_board(attacker, defender=None):
    defender = defender or {"card": NIDORAN_F, "energy": [F, DCE]}  # ニドラン♀: HP 60・弱点 超（手札にニドリーナ）
    return apply_command(build_test_state(players(attacker, defender), current_player=1, turn_number=6), EndTurn(1))


def events(before, after, kind):
    return [e for e in after.log[len(before.log):] if e["kind"] == kind]


def kinds(before, after):
    return [e["kind"] for e in after.log[len(before.log):]]


def marks(state):
    return [m.kind for m in state.players[1].active.markers]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def punch(state):
    """番 8 を終え、番 9 にルージュラの［つららパンチ］（10。超タイプのワザ）を使う。(前の状態, あとの状態)"""
    after8 = apply_command(state, EndTurn(1))
    return after8, apply_command(after8, UseAttack(0, 1))


def evolve(state):
    card = next(u for u in state.players[1].hand if state.cards[u].card_id == NIDORINA)
    return apply_command(state, EvolvePokemon(1, card, state.players[1].active.pokemon_id))


class ProtectedTest(unittest.TestCase):
    def test_barrier_and_mamori_flip_and_prevent_the_marker(self):
        for kind, (index, attacker, damage, marker) in ATTACKS.items():
            for protection in DEFENDERS:
                for side in (H, T):
                    with self.subTest(kind=kind, protection=protection, side=side):
                        st = with_coin_results(protected_board(attacker, protection), side, T, T)
                        after = apply_command(st, UseAttack(0, index))
                        coins = [e.get("source") for e in events(st, after, "coin_flip")]
                        self.assertEqual(coins, ["attack"])  # ワザのコイン 1 枚だけ（くろこげマーカーのポケモンチェックのコインはない）
                        if damage:
                            seen = kinds(st, after)
                            self.assertLess(seen.index("damage_prevented"), seen.index("coin_flip"))  # ダメージ（バリアーが防ぐ）のあとにコイン
                        self.assertEqual([e["element"] for e in events(st, after, "effect_prevented")], [E.MARKER_ELEMENT] if side is H else [])
                        self.assertEqual((events(st, after, "marker_added"), marks(after), events(st, after, "char_check")), ([], [], []))
                        mon = after.players[1].active
                        self.assertEqual((mon.damage, after.decision, after.current_player), (20, None, 1))  # 番が進む

    def test_curse_follow_up_is_not_executed(self):
        """バリアーが防いだのろいマーカーはのらないので、番 9 の［つららパンチ］の弱点は ×2（すでにのっていれば ×4 のまま）。"""
        index, attacker, _, _ = ATTACKS["curse"]
        for existing, expected in ((None, 20), (MARKER_CURSE, 40)):
            with self.subTest(existing=existing):
                st = with_coin_results(protected_board(attacker, "barrier", existing), H)
                after = apply_command(st, UseAttack(0, index))
                self.assertEqual(marks(after), [MARKER_CURSE] if existing else [])  # すでにのっているものは変えない
                before9, after9 = punch(after)
                self.assertEqual([e["amount"] for e in events(before9, after9, "damage")], [expected])

    def test_existing_char_marker_keeps_its_check(self):
        """くろこげマーカーがのっていれば［やきこがす］はコインを投げず、ポケモンチェックのコインは今までどおり（ワザのダメージではないので、バリアーでも 20）。"""
        index, attacker, _, _ = ATTACKS["char"]
        st = with_coin_results(protected_board(attacker, "barrier", MARKER_CHAR), T)
        after = apply_command(st, UseAttack(0, index))
        self.assertEqual([e.get("source") for e in events(st, after, "coin_flip")], ["pokemon_check"])
        self.assertEqual(([e["amount"] for e in events(st, after, "char_damage")], marks(after), after.players[1].active.damage), ([20], [MARKER_CHAR], 40))


class UnprotectedTest(unittest.TestCase):
    def test_curse_times_four_until_evolution(self):
        index, attacker, _, _ = ATTACKS["curse"]
        st = with_coin_results(plain_board(attacker), H)
        cursed = apply_command(st, UseAttack(0, index))
        self.assertEqual(marks(cursed), [MARKER_CURSE])
        before9, after9 = punch(cursed)
        self.assertEqual([e["amount"] for e in events(before9, after9, "damage")], [40])  # 10 × 4
        evolved = evolve(cursed)
        self.assertEqual([(e["marker"], e["reason"]) for e in events(cursed, evolved, "marker_removed")], [(MARKER_CURSE, "evolve")])
        before9, after9 = punch(evolved)
        self.assertEqual([e["amount"] for e in events(before9, after9, "damage")], [20])  # 進化で取りのぞいたので × 2
        tails = apply_command(with_coin_results(plain_board(attacker), T), UseAttack(0, index))
        self.assertEqual(marks(tails), [])

    def test_char_check_until_evolution(self):
        index, attacker, damage, _ = ATTACKS["char"]
        st = with_coin_results(plain_board(attacker), H, T, T)
        charred = apply_command(st, UseAttack(0, index))
        self.assertEqual([e.get("source") for e in events(st, charred, "coin_flip")], ["attack", "pokemon_check"])
        self.assertEqual((marks(charred), [e["amount"] for e in events(st, charred, "char_damage")], charred.players[1].active.damage), ([MARKER_CHAR], [20], damage + 20))
        evolved = evolve(charred)
        self.assertEqual([(e["marker"], e["reason"]) for e in events(charred, evolved, "marker_removed")], [(MARKER_CHAR, "evolve")])
        ended = apply_command(evolved, EndTurn(1))
        self.assertEqual(events(evolved, ended, "char_check"), [])  # 取りのぞいたので、ポケモンチェックのコインはない
        # 「うら」ならのせない。のっていればコインを投げない。ダメージで HP 以上ならコインを投げない
        tails = apply_command(with_coin_results(plain_board(attacker), T), UseAttack(0, index))
        self.assertEqual((marks(tails), [e.get("source") for e in events(plain_board(attacker), tails, "coin_flip")]), ([], ["attack"]))
        present = plain_board(attacker, {"card": NIDORAN_F, "energy": [F, DCE], "markers": [MARKER_CHAR]})
        again = apply_command(with_coin_results(present, H), UseAttack(0, index))
        self.assertEqual([e.get("source") for e in events(present, again, "coin_flip")], ["pokemon_check"])
        ko = plain_board(attacker, {"card": NIDORAN_F, "energy": [F, DCE], "damage": 60 - damage})
        done = apply_command(with_coin_results(ko, H), UseAttack(0, index))
        self.assertEqual((events(ko, done, "coin_flip"), len(events(ko, done, "knock_out"))), ([], 1))


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for kind, (index, attacker, _, marker) in ATTACKS.items():
            for state in (protected_board(attacker, "barrier"), protected_board(attacker, "mamori"), protected_board(attacker, "barrier", marker), plain_board(attacker)):
                for side in (H, T):
                    st = with_coin_results(state, side, T, T)
                    direct = apply_command(st, UseAttack(0, index))
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(kind=kind, side=side, mode=mode):
                            self.assertEqual(full(apply_kernel(st, UseAttack(0, index), preflight=mode)), full(direct))


class ScopeTest(unittest.TestCase):
    def test_neutral_shield_still_hc3_without_changing_the_state(self):
        boards = [neutral_shield_hc3_board(0), (plain_board(ATTACKS["char"][1], {"card": MEW, "energy": [P, DCE]}), UseAttack(0, ATTACKS["char"][0]))]  # 進化ポケモンのワザ
        for state, command in boards:
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_covered_registrations(self):
        """相手の対戦ポケモンにのせるマーカーをこの要素のコインで決め、バリアーの経路の形（ほかの要素が条件のないダメージと特殊状態だけ）なのは、この 2 登録だけ。"""
        found = []
        for key in E.DEFAULT_EFFECTS.attack_keys():
            effect = E.DEFAULT_EFFECTS.attack_entry(key.card_id, key.attack_index).effect
            builder = PR.BUILDERS.get(type(effect))
            elements = builder(effect) if builder else ()
            for element in elements:
                if (type(element) is PR.PlaceMarker and element.local_coin is not None and element.target == PR.OPP and element.chosen is None
                        and all(PR._whole_coin_barrier_element(x, "") and getattr(x, "gate", None) is None for x in elements if x is not element)):
                    found.append(f"{key.card_id}#{key.attack_index}")
        self.assertEqual(sorted(found), [f"{JYNX}#0", f"{QUILAVA}#1"])

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for card in (MEWTWO, DRAGONAIR, JYNX, QUILAVA):
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
