"""v0.243（docs/c18-one-side-win-v0.243.md）: ワザによるきぜつと特殊能力のダメージによるきぜつ（C18）で、勝ちの条件を満たすのが片方のプレイヤーだけなら止めない。

v0.239 の「みちづれ」と同じ読み S（プレイ用エンジンの実装解釈で、当時の公式の裁定ではない）: 2 つのきぜつを同じきぜつの処理で扱い、両方のプレイヤーが取るならサイドを取る順番を
番のプレイヤーが選び、負ける側もサイドを取ってから勝ち負けを決める。双方が勝ちの条件を満たす場合は C18 のまま。どちらも満たさない場合は今までどおり（C18 の枠の比べは止める・
［ファイナルビーム］は進む）。C18 の枠の比べ（``kernel.check_simultaneous``）と［ファイナルビーム］の使う答えの確かめ（``kernel.knock_out_beam_problem``）は、同じ
``kernel.win_conditions`` を使う。

v0.245（docs/both-win-v0.245.md）: 双方が勝ちの条件を満たす場合も止めない（勝ち負けは ``judge.decide``。tests/test_both_win_v0_245.py）。この版の双方の C18 を確かめていたテストは、
v0.245 の結果（サドン・デスか、条件の多いほうの勝ち）を確かめる形にした。エンジンの判定は ``kernel.win_conditions`` を使わなくなった（関数はテストが盤面の確かめに使う）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, state_to_dict
from kyuura_engine import legal_actions as L
from kyuura_engine.coins import CoinSide
from kyuura_engine.decisions import KNOCK_OUT_POWER
from kyuura_engine.engine import apply_command_with
from kyuura_engine.resolution import flow, kernel, v013_checks
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests import helpers as TH
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.helpers import build_test_state, with_coin_results
from tests.test_neo_trainer_components_v0_80 import audited, new_events

HD, TL = CoinSide.HEADS, CoinSide.TAILS
C18 = "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT"
ELECTRODE, VOLTORB, DIGLETT = "GD3-009", "GD3-008", "PMCG1-052"
W, F = TH.WATER, TH.FIGHTING


def final_beam(*, prizes=3, opponent_prizes=3, bench=(TH.RATTATA,), opponent_bench=(TH.RATTATA,)):
    """ヒトカゲ（HP 50・ダメージ 10）の［ひっかく］で、わるいギャラドス（水 2 枚・ダメージ 60）がきぜつし、［ファイナルビーム］の 40 でヒトカゲもきぜつする（コインは「おもて」）。"""
    st = T61.table(T61.mon(T61.CHARMANDER, (T61.FIRE, T61.FIRE), damage=10), bench=bench, opponent_active=T61.gyarados((W, W), damage=60),
                   opponent_bench=opponent_bench, prizes=prizes, opponent_prizes=opponent_prizes)
    return with_coin_results(st, *([HD] * 6))


def restless_sleep(*, prizes=6, opponent_prizes=6, bench=True, opponent_bench=True):
    """ワンリキー（HP 50・ダメージ 30）の［けたぐり］で、ねむりの R団のカビゴン（ダメージ 80）がきぜつし、［わるいねぞう］の 20 でワンリキーもきぜつする。"""
    snorlax = {"card": TH.ROCKETS_SNORLAX, "energy": [TH.FIRE] * 3, "damage": 80, "sleep": True}
    me = {"active": {"card": TH.MACHOP, "energy": [F], "damage": 30}, "bench": [TH.RATTATA] if bench else [], "deck": [W] * 10, "prizes": prizes}
    them = {"active": snorlax, "bench": [TH.RATTATA] if opponent_bench else [], "deck": [W] * 10, "prizes": opponent_prizes}
    return with_coin_results(build_test_state([me, them], current_player=0, turn_number=7), *([TL] * 6))


def shock_blast(*, prizes=6, opponent_prizes=6, coin=TL):
    """ディグダ（HP 30・ダメージ 10）の［あなをほる］で、マチスのマルマイン（ダメージ 60・弱点 闘）がきぜつし、「うら」なら［ショックボム］の 20 でディグダもきぜつする。"""
    me = {"active": {"card": DIGLETT, "energy": [F], "damage": 10}, "bench": [TH.RATTATA], "deck": [W] * 10, "prizes": prizes}
    electrode = {"card": ELECTRODE, "evolved_from": VOLTORB, "damage": 60, "played_turn": 2, "evolved_turn": 4}
    them = {"active": electrode, "bench": [TH.RATTATA], "deck": [W] * 10, "prizes": opponent_prizes}
    return with_coin_results(build_test_state([me, them], current_player=0, turn_number=7), *([coin] * 12))


def play(state, use=True, mode=None):
    """宣言と、決定（［ファイナルビーム］は ``use``、ほかは最初の選択肢）に答える。"""
    options = {} if mode is None else {"preflight": mode}
    state = apply_command_with(state, UseAttack(0, 0), **options)
    while state.decision is not None and state.result is None:
        d = state.decision
        answer = () if d.kind == KNOCK_OUT_POWER and not use else (d.options[0],)
        state = apply_command_with(state, ResolveDecision(d.player, d.id, answer), **options)
    return state


def ending(state):
    return state.result.winner, tuple(sorted(c for _, c in state.result.conditions)), [len(p.prizes) for p in state.players]


class SharedConditionTest(unittest.TestCase):
    def test_one_function(self):
        """「みちづれ」・C18 の枠の比べ・［ファイナルビーム］・v0.13 の止める関数の経路が同じ勝ちの条件を使った（v0.243・v0.244）。v0.245 から ``flow`` は使わない
        （``kernel.win_conditions`` の値だけを確かめる）。"""
        self.assertFalse(hasattr(flow, "win_conditions"))
        state = final_beam(opponent_prizes=1)
        gone = [(0, state.players[0].active), (1, state.players[1].active)]
        self.assertEqual(kernel.win_conditions(state, gone), (False, True))
        state = final_beam(prizes=1, opponent_prizes=1)
        self.assertEqual(kernel.win_conditions(state, [(0, state.players[0].active), (1, state.players[1].active)]), (True, True))
        state = final_beam(bench=())
        self.assertEqual(kernel.win_conditions(state, [(0, state.players[0].active), (1, state.players[1].active)]), (False, True))
        state = final_beam()
        self.assertEqual(kernel.win_conditions(state, [(0, state.players[0].active), (1, state.players[1].active)]), (False, False))


class FinalBeamTest(unittest.TestCase):
    def test_one_side_last_prize(self):
        """持ち主（プレイヤー 1）だけが最後のサイド: 両方がサイドを取り（順番の決定）、プレイヤー 1 の勝ち。"""
        state = final_beam(opponent_prizes=1)
        after = play(state)
        self.assertEqual(ending(after), (1, ("ALL_PRIZES_TAKEN",), [2, 0]))
        self.assertEqual([e["amount"] for e in new_events(state, after, "knock_out_power_damage")], [40])
        audited(self, after)

    def test_one_side_attacker_last_prize(self):
        """ワザを使った側（プレイヤー 0）だけが最後のサイド: 負ける側もサイドを取り、プレイヤー 0 の勝ち。"""
        after = play(final_beam(prizes=1))
        self.assertEqual(ending(after), (0, ("ALL_PRIZES_TAKEN",), [0, 2]))

    def test_one_side_no_bench(self):
        """ワザを使った側にベンチがいない: プレイヤー 1 の勝ち（場にポケモンがいない）。プレイヤー 1 もサイドを取る。"""
        after = play(final_beam(bench=()))
        self.assertEqual(ending(after), (1, ("OPPONENT_CANNOT_FIELD_ACTIVE",), [2, 2]))

    def test_both_sides_go_on_and_decline_goes_on(self):
        """双方が勝ちの条件を満たす: v0.244 までは使う答えを C18 で止めた。v0.245 から止める印がなく、使えばサドン・デス（双方が最後のサイド・プレイヤー 0 の最後のサイドと
        プレイヤー 0 のベンチがない。どちらも条件は 1 つずつ）。使わない答えも今までどおり進む。"""
        for kwargs, expected in (({"prizes": 1, "opponent_prizes": 1}, (None, ("ALL_PRIZES_TAKEN", "ALL_PRIZES_TAKEN"), [0, 0])),
                                 ({"prizes": 1, "bench": ()}, (None, ("ALL_PRIZES_TAKEN", "OPPONENT_CANNOT_FIELD_ACTIVE"), [0, 2]))):
            with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
                state = apply_command_with(final_beam(**kwargs), UseAttack(0, 0))
                d = state.decision
                self.assertEqual(d.kind, KNOCK_OUT_POWER)
                self.assertIsNone(d.context_value("unresolved_code"))
                after = play(final_beam(**kwargs))
                self.assertEqual(ending(after), expected)
                self.assertEqual(after.result.outcome, "sudden_death" if expected[0] is None else "win")
                declined = apply_command_with(state, ResolveDecision(d.player, d.id, ()))
                self.assertEqual(new_events(state, declined, "knock_out_power_damage"), [])

    def test_no_win_still_goes_on(self):
        state = final_beam()
        after = play(state)
        self.assertIsNone(after.result)
        self.assertEqual([len(p.prizes) for p in after.players], [2, 2])

    def test_one_side_is_not_marked_unresolved(self):
        state = apply_command_with(final_beam(opponent_prizes=1), UseAttack(0, 0))
        self.assertIsNone(state.decision.context_value("unresolved_code"))


class RestlessSleepTest(unittest.TestCase):
    def test_one_side(self):
        for kwargs, expected in (({"opponent_prizes": 1}, (1, ("ALL_PRIZES_TAKEN",), [5, 0])),
                                 ({"prizes": 1}, (0, ("ALL_PRIZES_TAKEN",), [0, 5])),
                                 ({"bench": False}, (1, ("OPPONENT_CANNOT_FIELD_ACTIVE",), [5, 5])),
                                 ({"opponent_bench": False}, (0, ("OPPONENT_CANNOT_FIELD_ACTIVE",), [5, 5]))):
            with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
                state = restless_sleep(**kwargs)
                after = play(state)
                self.assertEqual(ending(after), expected)
                self.assertEqual([e["amount"] for e in new_events(state, after, "counterattack")], [20])
                audited(self, after)

    def test_both_sides(self):
        """双方が勝ちの条件を満たす: v0.244 までは C18。v0.245 から止めず、どれも条件の数が同じなのでサドン・デス（v0.244: どちらも満たさない盤面は止めない。
        tests/test_c18_no_win_v0_244.py）。"""
        for kwargs in ({"prizes": 1, "opponent_prizes": 1}, {"bench": False, "opponent_bench": False}, {"prizes": 1, "bench": False}):
            with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
                after = play(restless_sleep(**kwargs))
                self.assertEqual((after.result.outcome, after.result.winner), ("sudden_death", None))


class ShockBlastTest(unittest.TestCase):
    def test_one_side_goes_on_with_both_coins(self):
        for coin in (TL, HD):
            with self.subTest(coin=coin.value):
                after = play(shock_blast(opponent_prizes=1, coin=coin))
                if coin is TL:
                    self.assertEqual(ending(after), (1, ("ALL_PRIZES_TAKEN",), [5, 0]))
                else:
                    self.assertIsNone(after.result)
                    self.assertEqual([len(p.prizes) for p in after.players], [5, 1])

    def test_both_sides(self):
        """双方が最後のサイド: v0.244 までは C18（「おもて」も先読みで）。v0.245 から止めず、「うら」はサドン・デス、「おもて」はマルマインだけがきぜつしてプレイヤー 0 の勝ち。"""
        for coin, expected in ((TL, ("sudden_death", None)), (HD, ("win", 0))):
            with self.subTest(coin=coin.value):
                after = play(shock_blast(prizes=1, opponent_prizes=1, coin=coin))
                self.assertEqual((after.result.outcome, after.result.winner), expected)


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree(self):
        fv = max(FORMAT_VERSIONS)
        for state in (final_beam(opponent_prizes=1), restless_sleep(opponent_prizes=1), restless_sleep(prizes=1), shock_blast(opponent_prizes=1)):
            results = [play(state, mode=m) for m in PREFLIGHT_MODES]
            dicts = [state_to_dict(s, format_version=fv) for s in results]
            self.assertTrue(all(d == dicts[0] for d in dicts))
            self.assertTrue(all(s.rng.getstate() == results[0].rng.getstate() for s in results))
            self.assertTrue(all(s.log == results[0].log for s in results))

    def test_legacy_route_uses_all_results(self):
        """比べる方法 legacy でも、片方だけの勝ちの盤面は v0.13 の止める関数で止めない（すべての結果を試す方法で確かめる）。v0.245 から双方の盤面も同じ
        （``v013_checks.counterattack_settled``。v0.243・v0.244 の ``counterattack_settled_unless_both_win`` は双方の盤面を除いた）。"""
        for state in (restless_sleep(opponent_prizes=1), restless_sleep(prizes=1, opponent_prizes=1)):
            self.assertTrue(v013_checks.counterattack_settled(state, kernel_use(state), kernel_effect(state)))

    def test_candidate_api(self):
        """候補 API: 片方だけなら［ファイナルビーム］の使う答えは止める印がなく受け付ける。双方の場合は v0.244 まで check が CANDIDATE_NOT_EXECUTABLE、v0.245 から同じく受け付ける。"""
        for kwargs, executable in (({"opponent_prizes": 1}, True), ({"prizes": 1, "opponent_prizes": 1}, True)):
            with self.subTest(executable=executable):
                host = L.ActionHost.from_state(final_beam(**kwargs))
                s = host.session(0)
                r = s.candidates()
                c = next(x for x in r["candidates"] if x["kind"] == L.KIND_USE_ATTACK)
                opt = next(o for o in s.inputs(r["game"], r["revision"], c["id"])["stages"][0]["options"] if o.get("attack_index") == 0)
                self.assertEqual(s.submit(r["game"], r["revision"], c["id"], [opt["id"]]).outcome, "accepted")
                s1 = host.session(1)
                rr = s1.candidates()
                cc = next(x for x in rr["candidates"] if x["kind"] == L.KIND_ANSWER_DECISION)
                use = s1.inputs(rr["game"], rr["revision"], cc["id"])["stages"][0]["options"][0]
                check = s1.check(rr["game"], rr["revision"], cc["id"], [use["id"]])
                self.assertEqual(check["valid"], executable)
                if executable:
                    self.assertEqual(s1.submit(rr["game"], rr["revision"], cc["id"], [use["id"]]).outcome, "accepted")
                    while host.game.state.decision is not None and host.game.state.result is None:
                        d = host.game.state.decision
                        sd = host.session(d.player)
                        r3 = sd.candidates()
                        c3 = next(x for x in r3["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
                        o3 = sd.inputs(r3["game"], r3["revision"], c3["id"])["stages"][0]["options"][0]
                        self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], [o3["id"]]).outcome, "accepted")
                    self.assertEqual(ending(host.game.state), ending(play(final_beam(**kwargs))))
                else:
                    self.assertEqual((check.get("refusal") or {}).get("code"), "CANDIDATE_NOT_EXECUTABLE")


class LogAuditTest(unittest.TestCase):
    def test_audit_allows_the_endings(self):
        """ログの監査（``tests.log_audit``）: 「はんげき」の型のきぜつとほかのきぜつが同じワザで起こり、そのきぜつの処理で勝者 1 人の終局になるのは許す（v0.17b の自然な
        対戦の seed 55）。v0.244: 終局しない（どちらも満たさない）のも許した。v0.245: 勝者 1 人でない終局（双方が満たす）も許す（v0.244 までは C18 で止めるはずと見つけた。
        終局のログを勝者なしに書きかえて確かめる）。"""
        from tests import test_rocket_snorlax_v0_17b as RS
        from tests.log_audit import log_problems

        state = RS.play(55)[0]
        self.assertEqual(log_problems(state), [])
        cut = state.clone()
        cut.log = tuple(e for e in state.log if e["kind"] != "game_end")
        self.assertEqual(log_problems(cut), [])
        drawn = state.clone()
        drawn.log = tuple({**e, "outcome": "draw", "winner": None} if e["kind"] == "game_end" else e for e in state.log)
        self.assertEqual([p for p in log_problems(drawn) if C18 in p], [])


def kernel_use(state):
    from kyuura_engine.effects import AttackUse, AttackKey

    attacker = state.players[0].active
    return AttackUse(0, attacker.pokemon_id, AttackKey(state.cards[attacker.card].card_id, 0))


def kernel_effect(state):
    attacker = state.players[0].active
    return state.effects.attack_entry(state.cards[attacker.card].card_id, 0).effect


if __name__ == "__main__":
    unittest.main()
