"""v0.224: 「ワザをうけない」状態（ミュウツーの［バリアー］・やさしいハクリューの［まもりのはどう］。同じ持続する効果 ``AttackBarrier``）の相手に、0.223.0 で HC3
（``UNRESOLVED_PREVENTED_EFFECT_COIN``）のまま残った 7 登録を使うとき、宣言を受け付けて文面どおりにコインを投げ、守られたポケモンへの効果はバリアーが防ぐ
（docs/barrier-last-hc3-v0.224.md。カード文面に基づく実装解釈。当時の直接裁定は未確認）。

- ［ライフダウン］（GD6-003・PMCG6-047）・［サイキックダメージ］（neo3-036）・［ツイスター］（ES3-032）: この要素のコイン（［サイキックダメージ］は 3 枚）を投げ、「おもて」ならバリアーが
  ダメージカウンター・手札にもどす効果を防ぐ（v0.217 の経路。``_barrier_own_coin_path``）
- ［スーパーデストロイ］（PMCG5-032）・［やきつくす］（neo3-023）: 相手の場の全員へのエネルギーのトラッシュ。守られた対戦ポケモンは選ぶ決定を出さずに防ぎ、守られていない控えは
  今までどおり選んでトラッシュする。［やきつくす］の自分の炎エネルギーのトラッシュと控えへの 10 はコインの前に処理する（控えは守られない）
- ［ふしぎなかおり］（SI-008）: お互いのプレイヤーがコインを投げる。相手の場でとりのぞける先がどれも守られていれば、相手の「おもて」は配分の決定を出さずにバリアーが防ぐ。ワザを使った
  プレイヤーの「おもて」は今までどおり自分の場からとりのぞく
- 範囲の外（HC3 のまま）: バリアーでない無効（ミュウの［ニュートラルシールド］。進化ポケモンのワザだけを防ぐ）
"""
from __future__ import annotations

import pathlib
import re
import unittest

from kyuura_engine import EndTurn, EngineError, ResolveDecision, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

ROOT = pathlib.Path(__file__).resolve().parents[1]
H, T = CoinSide.HEADS, CoinSide.TAILS
G, R, W, P, F, DCE = "PMCG1-097", "PMCG1-098", "PMCG1-099", "PMCG1-101", "PMCG1-102", "PMCG1-096"
MEWTWO, DRAGONAIR, DRATINI, MEW = "PMCG1-050", "neo4-093", "PMCG1-065", "PR1-005"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"
# 登録: (攻撃するポケモン, ワザの位置, 守られた相手への「おもて」で防がれる効果の要素)
ATTACKS = {
    "PMCG5-032#1": ({"card": "PMCG5-032", "energy": [P, W], "evolved_from": "PMCG5-021"}, 1, E.ENERGY_DISCARD_ELEMENT),
    "neo3-023#1": ({"card": "neo3-023", "energy": [W, W, R, R]}, 1, E.ENERGY_DISCARD_ELEMENT),
    "GD6-003#0": ({"card": "GD6-003", "energy": [P], "evolved_from": "PMCG6-043"}, 0, E.COUNTERS_ELEMENT),
    "PMCG6-047#0": ({"card": "PMCG6-047", "energy": [P], "evolved_from": "PMCG6-043"}, 0, E.COUNTERS_ELEMENT),
    "ES3-032#0": ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0, E.ATTACHED_RETURN_ELEMENT),
    "neo3-036#0": ({"card": "neo3-036", "energy": [P]}, 0, E.COUNTERS_ELEMENT),
    "SI-008#0": ({"card": "SI-008", "energy": [G], "evolved_from": "PMCG1-001", "damage": 20}, 0, E.HEAL_ELEMENT),
}
COINS = {"neo3-036#0": 3, "SI-008#0": 2}
DEFENDERS = {
    "barrier": {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 20},  # ［バリアー］（超エネルギーを 1 枚トラッシュ）。HP 60
    "mamori": {"card": DRAGONAIR, "energy": [F, F, DCE], "evolved_from": DRATINI, "damage": 20},  # ［まもりのはどう］（「おもて」）。HP 80
}
PLAIN, RICH, FRAIL = {"card": RATTATA}, {"card": RATTATA, "energy": [F], "damage": 10}, {"card": RATTATA, "energy": [F], "damage": 20}


def board(key, defender, bench=PLAIN, *coins, protect=True):
    attacker = ATTACKS[key][0]
    st = build_test_state([{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": defender, "bench": [bench], "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *(((H,) if protect and defender["card"] == DRAGONAIR else ()) + coins))
    if not protect:
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def answer_all(state, apply=apply_command, **kw):
    """決定に、はじめの選べるもの（選ぶ数の下限ぶん）で答える。答えた決定の (プレイヤー, 種類)。"""
    seen = []
    while state.decision is not None and state.decision.kind not in ("take_prize", "promote_active"):
        d = state.decision
        seen.append((d.player, d.kind))
        state = apply(state, ResolveDecision(d.player, d.id, tuple(d.options[:max(1, d.min_choices)])), **kw)
    return state, seen


def events(before, after, kind):
    return [e for e in after.log[len(before.log):] if e["kind"] == kind]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class ProtectedTest(unittest.TestCase):
    def test_flip_as_printed_and_barrier_prevents_the_protected_effect(self):
        for key, (_, index, element) in ATTACKS.items():
            for protection, defender in DEFENDERS.items():
                for side in (H, T):
                    with self.subTest(key=key, protection=protection, side=side):
                        coins = (side,) * COINS.get(key, 1)
                        st = board(key, defender, PLAIN, *coins)
                        before = st.players[1].active
                        after, seen = answer_all(apply_command(st, UseAttack(0, index)))
                        flips = events(st, after, "coin_flip")
                        self.assertEqual([e["result"] for e in flips], [side.value] * COINS.get(key, 1))
                        prevented = [(e["pokemon_id"], e["element"]) for e in events(st, after, "effect_prevented")]
                        self.assertEqual(prevented, [(before.pokemon_id, element)] if side is H else [])
                        mon = after.players[1].active
                        self.assertEqual((mon.damage, len(mon.energy)), (before.damage, len(before.energy)))  # ダメージ・カウンター・トラッシュ・手札にもどすはない
                        self.assertNotIn(1, [player for player, _ in seen])  # 相手の配分・相手に選ばせる決定はない
                        self.assertNotIn("discard_opponent_energy", [kind for _, kind in seen])  # 守られた対戦ポケモンのトラッシュを選ぶ決定はない
                        self.assertEqual((after.decision, after.current_player), (None, 1))  # 番が進む

    def test_unprotected_bench_still_chosen_and_attacker_side_continues(self):
        # ［スーパーデストロイ］: 守られていない控えは、今までどおり選んでトラッシュする（守られた対戦ポケモンは選ばない）
        st = board("PMCG5-032#1", DEFENDERS["barrier"], RICH, H)
        after, seen = answer_all(apply_command(st, UseAttack(0, 1)))
        self.assertEqual(seen, [(0, "discard_opponent_energy")])
        self.assertEqual((len(after.players[1].bench[0].energy), len(after.players[1].active.energy)), (0, 3))
        # ［やきつくす］: 自分の炎 2 枚のトラッシュと控えへの 10 はコインの前。控えが 10 できぜつすれば、残る対象は守られた対戦ポケモンだけ（「おもて」でも選ばない）
        for bench, ko in ((PLAIN, 0), (RICH, 0), (FRAIL, 1)):
            with self.subTest(bench=bench):
                st = board("neo3-023#1", DEFENDERS["barrier"], bench, H)
                after, seen = answer_all(apply_command(st, UseAttack(0, 1)))
                log = [dict(e) for e in after.log[len(st.log):]]
                bench_pid = st.players[1].bench[0].pokemon_id
                hit = next(i for i, e in enumerate(log) if e["kind"] == "damage" and e.get("pokemon_id") == bench_pid)
                self.assertLess(hit, next(i for i, e in enumerate(log) if e["kind"] == "coin_flip"))  # 控えへの 10 はコインの前
                self.assertEqual(len(after.players[0].active.energy), 2)  # 自分の炎エネルギー 2 枚をトラッシュ
                self.assertEqual(len(events(st, after, "knock_out")), ko)
                self.assertEqual(seen, [(0, "discard_energy")] + ([(0, "discard_opponent_energy")] if bench is RICH else []))
        # ［ふしぎなかおり］: ワザを使ったプレイヤーの「おもて」は自分の場から配分する。相手の「おもて」は守られた先だけなので決定なし
        st = board("SI-008#0", DEFENDERS["barrier"], PLAIN, H, H)
        after, seen = answer_all(apply_command(st, UseAttack(0, 0)))
        self.assertEqual(seen, [(0, "heal_allocation")])
        self.assertEqual(after.players[0].active.damage, 0)

    def test_unprotected_targets_unchanged(self):
        """守られていなければ今までどおり（ダメージカウンター・トラッシュ・手札にもどす・回復の配分）。"""
        none = {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 20}
        expected = {"GD6-003#0": 50, "PMCG6-047#0": 50, "neo3-036#0": 50}
        for key, damage in expected.items():
            st = board(key, none, PLAIN, *(H,) * COINS.get(key, 1), protect=False)
            after, _ = answer_all(apply_command(st, UseAttack(0, ATTACKS[key][1])))
            self.assertEqual(after.players[1].active.damage, damage)
        st = board("ES3-032#0", none, PLAIN, H, protect=False)
        after, _ = answer_all(apply_command(st, UseAttack(0, 0)))
        self.assertEqual((after.players[1].active.energy, len(events(st, after, "attached_cards_to_hand"))), ([], 1))
        st = board("SI-008#0", none, PLAIN, T, H, protect=False)
        after, seen = answer_all(apply_command(st, UseAttack(0, 0)))
        self.assertEqual((seen, after.players[1].active.damage), ([(1, "heal_allocation")], 0))


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for key, (_, index, _) in ATTACKS.items():
            for protection, defender in DEFENDERS.items():
                for side in (H, T):
                    st = board(key, defender, RICH if key in ("PMCG5-032#1", "neo3-023#1") else PLAIN, *(side,) * COINS.get(key, 1))
                    direct, _ = answer_all(apply_command(st, UseAttack(0, index)))
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(key=key, protection=protection, side=side, mode=mode):
                            kernel, _ = answer_all(apply_kernel(st, UseAttack(0, index), preflight=mode), apply_kernel, preflight=mode)
                            self.assertEqual(full(kernel), full(direct))


class ScopeTest(unittest.TestCase):
    def test_neutral_shield_still_hc3_without_changing_the_state(self):
        mew = {"card": MEW, "energy": [P, DCE], "damage": 10}
        boards = [neutral_shield_hc3_board(0)] + [(board(key, mew, PLAIN, protect=False), UseAttack(0, ATTACKS[key][1]))
                                                  for key in ("PMCG5-032#1", "GD6-003#0", "PMCG6-047#0", "ES3-032#0", "SI-008#0")]  # 進化ポケモンのワザ
        for state, command in boards:
            before = full(state)
            for mode in PREFLIGHT_MODES:
                with self.subTest(command=command, mode=mode), self.assertRaises(EngineError) as caught:
                    apply_kernel(with_coin_results(state, H, H, H), command, preflight=mode)
                self.assertEqual(caught.exception.code, HC3)
            self.assertEqual(full(state), before)

    def test_no_card_id_branch_in_engine_or_resolution(self):
        for path in [ROOT / "kyuura_engine" / "engine.py", *sorted((ROOT / "kyuura_engine" / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            for key in ATTACKS:
                card = key.split("#")[0]
                self.assertIsNone(re.search(rf"[\"']{card}[\"']", text), (path.name, card))


if __name__ == "__main__":
    unittest.main()
