"""v0.225: フシギソウ（SI-008）の［ふしぎなかおり］で相手プレイヤーのコインが「おもて」のとき、相手の場のとりのぞく先（配分の決定 ``heal_allocation`` の先）に、バリアー
（ミュウツーの［バリアー］・やさしいハクリューの［まもりのはどう］。同じ持続する効果 ``AttackBarrier``）で「ワザをうけない」状態のポケモンを入れない
（docs/heal-barrier-candidates-v0.225.md。カード文面に基づく実装解釈。当時の直接裁定は未確認）。

- 守られたポケモンと守られていないカウンターののったポケモンがいる（混在）: 先は守られていないものだけ。表・上限・HZ1 の組は残りの先から作る。守られたポケモンへの回復は、決定の前に
  バリアーが防ぐ（``effect_prevented``）。0.224.0 の表（守られたポケモンも入る）の決定に答えても受け付けない（決定の確かめが同じ関数 ``E.heal_barrier_excluded`` を使う）
- 先がどれも守られている: 0.224.0 と同じ（コインを投げ、決定を出さずに防ぐ）。守られていない: 今までどおり。ワザを使ったプレイヤーの「おもて」・コインの順（使ったプレイヤー → 相手）は変えない
- 範囲の外: バリアーでない無効（ミュウの［ニュートラルシールド］）の先は今までどおり表に入る
"""
from __future__ import annotations

import dataclasses
import inspect
import unittest

from kyuura_engine import EndTurn, ResolveDecision, StateIntegrityError, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, P, F, DCE = "PMCG1-097", "PMCG1-101", "PMCG1-102", "PMCG1-096"
MEWTWO, DRAGONAIR, DRATINI, MEW = "PMCG1-050", "neo4-093", "PMCG1-065", "PR1-005"
IVYSAUR = {"card": "SI-008", "energy": [G], "evolved_from": "PMCG1-001", "damage": 20}
ACTIVES = {
    "barrier": {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 20},
    "mamori": {"card": DRAGONAIR, "energy": [F, F, DCE], "evolved_from": DRATINI, "damage": 20},
    "neutral": {"card": MEW, "energy": [P, DCE], "damage": 10},
    "none": {"card": MEWTWO, "energy": [P, P, P, DCE], "damage": 20},
}
DAMAGED = [{"card": RATTATA, "damage": 20}, {"card": RATTATA, "damage": 10}]
CLEAN = [{"card": RATTATA}]


def board(active, bench, *coins):
    st = build_test_state([{"active": IVYSAUR, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": ACTIVES[active], "bench": bench, "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    st = with_coin_results(st, *(((H,) if active == "mamori" else ()) + coins))
    if active not in ("barrier", "mamori"):
        return apply_command(st, EndTurn(1))
    st = apply_command(st, UseAttack(1, 1))
    while st.decision is not None and st.decision.player == 1:
        st = apply_command(st, ResolveDecision(1, st.decision.id, (st.decision.options[0],)))
    return st


def to_opponent(st, apply=apply_command, **kw):
    """ワザを使い、使ったプレイヤーの配分ははじめの組で答え、相手の配分の決定（なければ終わった状態）まで進める。"""
    new = apply(st, UseAttack(0, 0), **kw)
    while new.decision is not None and new.decision.player == 0:
        new = apply(new, ResolveDecision(0, new.decision.id, (new.decision.options[0],)), **kw)
    return new


def events(before, after, kind):
    return [dict(e) for e in after.log[len(before.log):] if e["kind"] == kind]


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


class MixedTest(unittest.TestCase):
    def test_protected_pokemon_is_not_a_target(self):
        for protection in ("barrier", "mamori"):
            for coins in ((T, H), (H, H)):
                with self.subTest(protection=protection, coins=coins):
                    st = board(protection, DAMAGED, *coins)
                    p1 = st.players[1]
                    at = to_opponent(st)
                    self.assertEqual([e["result"] for e in events(st, at, "coin_flip")], [c.value for c in coins])  # 使ったプレイヤー → 相手
                    d = at.decision
                    self.assertEqual((d.kind, d.player), ("heal_allocation", 1))
                    heal = d.context_value("heal")
                    self.assertEqual((tuple(heal[0]), tuple(heal[1])), ((p1.bench[0].pokemon_id, p1.bench[1].pokemon_id), (2, 1)))
                    self.assertEqual(tuple(d.context_value("table")), E.heal_allocations((2, 1), 3))
                    self.assertEqual([(e["pokemon_id"], e["element"]) for e in events(st, at, "effect_prevented")], [(p1.active.pokemon_id, E.HEAL_ELEMENT)])
                    table = tuple(d.context_value("table"))
                    done = apply_command(at, ResolveDecision(1, d.id, (table.index((2, 1)),)))
                    self.assertEqual([p.damage for p in done.players[1].in_play()], [20, 0, 0])
                    self.assertEqual([(e["pokemon_id"], e["counters"]) for e in events(at, done, "attack_heal")],
                                     [(p1.bench[0].pokemon_id, 2), (p1.bench[1].pokemon_id, 1)])
                    self.assertEqual((done.decision, done.current_player), (None, 1))

    def test_an_answer_for_the_protected_pokemon_is_refused(self):
        st = board("barrier", DAMAGED, T, H)
        at = to_opponent(st)
        d = at.decision
        before = full(at)
        with self.assertRaises(Exception):
            apply_command(at, ResolveDecision(1, d.id, (len(d.options),)))  # 表にない組
        # 0.224.0 の表（守られた対戦ポケモンも先に入る）の決定: 決定の確かめが受け付けない
        every = tuple(at.players[1].in_play())
        caps = (2, 2, 1)
        table = E.heal_allocations(caps, 3)
        context = dict(d.context)
        context.update(heal=(tuple(p.pokemon_id for p in every), caps, 3, None), table=table, unresolved_choices=E.heal_zero_rows(table, caps, 3))
        forged = dataclasses.replace(at, decision=dataclasses.replace(d, options=tuple(range(len(table))), context=tuple(context.items())))
        with self.assertRaises(StateIntegrityError):
            apply_command(forged, ResolveDecision(1, d.id, (table.index((2, 1, 0)),)))
        self.assertEqual(full(at), before)

    def test_same_eligibility_for_the_table_and_the_check(self):
        st = board("barrier", DAMAGED, T, H)
        at = to_opponent(st)
        owner = 1
        eligible = tuple(p.pokemon_id for p in at.players[owner].in_play() if p.damage >= 10 and not E.heal_barrier_excluded(at, owner, p))
        self.assertEqual(tuple(at.decision.context_value("heal")[0]), eligible)
        self.assertTrue(E.heal_barrier_excluded(at, owner, at.players[owner].active))
        self.assertFalse(E.heal_barrier_excluded(at, 0, at.players[0].active))  # ワザを使ったプレイヤーの場には当てはめない
        self.assertIn("heal_barrier_excluded", inspect.getsource(E.EachPlayerCoinHealOwnField.decision_problems))
        self.assertIn("heal_barrier_excluded", inspect.getsource(PR.AllocateHeal.targets))

    def test_tails_and_the_attackers_own_heal(self):
        for protection in ("barrier", "mamori"):
            with self.subTest(protection=protection):
                st = board(protection, DAMAGED, H, T)
                done = to_opponent(st)
                self.assertIsNone(done.decision)
                self.assertEqual(events(st, done, "effect_prevented"), [])
                self.assertEqual([p.damage for p in done.players[1].in_play()], [20, 20, 10])
                own = 3 if protection == "mamori" else 2  # まもりのはどうのワザで、ワザを使ったポケモンのダメージは 40（最大 3 つ）
                self.assertEqual([(e["player"], e["counters"]) for e in events(st, done, "attack_heal")], [(0, own)])
                tt = to_opponent(board(protection, DAMAGED, T, T))
                self.assertEqual((tt.decision, [p.damage for p in tt.players[1].in_play()]), (None, [20, 20, 10]))


class OtherBoardsTest(unittest.TestCase):
    def test_all_protected_is_as_in_0_224(self):
        for protection in ("barrier", "mamori"):
            with self.subTest(protection=protection):
                st = board(protection, CLEAN, T, H)
                done = to_opponent(st)
                self.assertEqual([e["result"] for e in events(st, done, "coin_flip")], ["tails", "heads"])
                self.assertEqual((done.decision, done.current_player), (None, 1))
                self.assertEqual([(e["pokemon_id"], e["element"]) for e in events(st, done, "effect_prevented")], [(st.players[1].active.pokemon_id, E.HEAL_ELEMENT)])

    def test_unprotected_and_neutral_shield_keep_every_damaged_pokemon(self):
        for active, caps in (("none", (2, 2, 1)), ("neutral", (1, 2, 1))):
            with self.subTest(active=active):
                st = board(active, DAMAGED, T, H)
                at = to_opponent(st)
                self.assertEqual(tuple(at.decision.context_value("heal")[1]), caps)
                self.assertEqual(len(at.decision.context_value("heal")[0]), 3)
                self.assertEqual(events(st, at, "effect_prevented"), [])

    def test_neutral_shield_hc3_unchanged(self):
        state, command = neutral_shield_hc3_board(0)
        before = full(state)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                with self.assertRaises(Exception) as raised:
                    apply_kernel(with_coin_results(state, H), command, preflight=mode)
                self.assertEqual(getattr(raised.exception, "code", None), "UNRESOLVED_PREVENTED_EFFECT_COIN")
        self.assertEqual(full(state), before)


class AgreementTest(unittest.TestCase):
    def test_every_preflight_mode_matches_the_direct_command(self):
        for protection in ("barrier", "mamori"):
            for coins in ((T, H), (H, H)):
                st = board(protection, DAMAGED, *coins)
                at = to_opponent(st)
                rows = range(len(at.decision.options))
                for row in rows:
                    if row in at.decision.context_value("unresolved_choices", ()):
                        continue
                    direct = apply_command(at, ResolveDecision(1, at.decision.id, (row,)))
                    for mode in PREFLIGHT_MODES:
                        with self.subTest(protection=protection, coins=coins, row=row, mode=mode):
                            k = to_opponent(st, apply_kernel, preflight=mode)
                            k = apply_kernel(k, ResolveDecision(1, k.decision.id, (row,)), preflight=mode)
                            self.assertEqual(full(k), full(direct))


if __name__ == "__main__":
    unittest.main()
