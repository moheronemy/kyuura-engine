"""v0.244（docs/c18-no-win-v0.244.md）: ワザによるきぜつと特殊能力のダメージによるきぜつ（C18）で、双方とも勝ちの条件を満たさないなら止めない。

v0.243 の読み S（v0.239 の［みちづれ］と同じ。プレイ用エンジンの実装解釈で、当時の公式の裁定ではない）をこの場合にも当てる: 2 つのきぜつを同じきぜつの処理で扱い、番の
プレイヤーがサイドを取る順番を選び（``prize_first``）、双方がサイドを取り、双方がバトル場に出して対戦を続ける。通るのはワザのあとのきぜつの判定の枠の比べ
（［わるいねぞう］・［ショックボム］・カイリキーの「はんげき」）で、［ファイナルビーム］は v0.61 からこの場合に進む（対照）。双方が勝ちの条件を満たす場合・同じきぜつの判定で
ほかの効果がはたらく場合・答えていない選択がある段階（決定の前の確かめ）は C18 のまま。

v0.245（docs/both-win-v0.245.md）: 双方が勝ちの条件を満たす場合も止めない（tests/test_both_win_v0_245.py）。``KeptC18Test.test_both_sides_win`` はその結果（サドン・デス）を
確かめる形にし、ワザのあとの判定の引数は ``after_attack``、v0.13 の経路の確かめは ``v013_checks.counterattack_settled`` になった。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, state_to_dict
from kyuura_engine import legal_actions as L
from kyuura_engine.coins import CoinSide
from kyuura_engine.decisions import KNOCK_OUT_POWER, PRIZE_FIRST
from kyuura_engine.engine import apply_command_with
from kyuura_engine.resolution import kernel, v013_checks
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests import helpers as TH
from tests.helpers import build_test_state, with_coin_results, with_exp_all_focus_band
from tests.test_c18_one_side_win_v0_243 import C18, final_beam, kernel_effect, kernel_use, restless_sleep, shock_blast
from tests.test_neo_trainer_components_v0_80 import audited, new_events, rejects

HD, TL = CoinSide.HEADS, CoinSide.TAILS
HITMONCHAN, EXP_ALL = "PMCG1-058", "neo4-109"
ORDER = {"first": 0, "last": -1}


def strikes_back(*, prizes=6, opponent_prizes=6, exp_all=False):
    """エビワラー（HP 70・ダメージ 60）の［ジャブ］20 でカイリキー（ダメージ 80）がきぜつし、「はんげき」の 10 でエビワラーもきぜつする。``exp_all`` なら、カイリキーの
    持ち主のベンチのワンリキーに学習装置（同じきぜつの判定ではたらくほかの効果）。"""
    machamp = {"card": TH.MACHAMP, "evolved_from": [TH.MACHOP, TH.MACHOKE], "damage": 80, "energy": [TH.FIGHTING]}
    bench = [{"card": TH.MACHOP, "trainers": [(EXP_ALL, None)]}] if exp_all else [TH.RATTATA]
    me = {"active": {"card": HITMONCHAN, "energy": [TH.FIGHTING] * 3, "damage": 60}, "bench": [TH.RATTATA], "deck": [TH.WATER] * 10, "prizes": prizes}
    them = {"active": machamp, "bench": bench, "deck": [TH.WATER] * 10, "prizes": opponent_prizes}
    return with_coin_results(build_test_state([me, them], current_player=0, turn_number=7), *([HD] * 6))


def play(state, *, order="first", use=True, mode=None):
    """宣言と、決定（サイドの順番は ``order``、［ファイナルビーム］は ``use``、ほかは最初の選択肢）に答える。答えた決定の種類を返す。"""
    options = {} if mode is None else {"preflight": mode}
    state = apply_command_with(state, UseAttack(0, 0), **options)
    kinds = []
    while state.decision is not None and state.result is None:
        d = state.decision
        kinds.append(d.kind)
        if d.kind == KNOCK_OUT_POWER and not use:
            answer = ()
        else:
            answer = (d.options[ORDER[order]] if d.kind == PRIZE_FIRST else d.options[0],)
        state = apply_command_with(state, ResolveDecision(d.player, d.id, answer), **options)
    return state, kinds


NO_WIN = {
    "restless_sleep": lambda: restless_sleep(),
    "shock_blast": lambda: shock_blast(coin=TL),
    "strikes_back": lambda: strikes_back(),
}


class NoWinTest(unittest.TestCase):
    def test_both_knock_outs_prizes_promotions_and_next_turn(self):
        """どちらも満たさない 3 つの盤面（サイド 6／6・双方にベンチのコラッタ）: サイドの順番の決定のどちらの答えでも、双方がきぜつ（同時のきぜつ）・双方がサイドを 1 枚ずつ
        （答えた順に）・双方がバトル場に出し、番 8 のプレイヤー 1 の番に進む。"""
        for name, make in NO_WIN.items():
            for order, first in (("first", 0), ("last", 1)):
                with self.subTest(board=name, order=order):
                    state = make()
                    after, kinds = play(state, order=order)
                    self.assertIsNone(after.result)
                    self.assertEqual(kinds[0], PRIZE_FIRST)
                    knocked = new_events(state, after, "knock_out")
                    self.assertEqual((len(knocked), all(e.get("simultaneous") for e in knocked)), (2, True))
                    self.assertEqual([e["player"] for e in new_events(state, after, "take_prize")], [first, 1 - first])
                    self.assertEqual([len(p.prizes) for p in after.players], [5, 5])
                    self.assertEqual([after.cards[p.active.card].card_id for p in after.players], [TH.RATTATA, TH.RATTATA])
                    self.assertEqual([p.bench for p in after.players], [[], []])
                    self.assertEqual((after.turn_number, after.current_player, after.decision), (8, 1, None))
                    audited(self, after)

    def test_shock_blast_heads_only_electrode(self):
        """［ショックボム］「おもて」: マルマインだけがきぜつ（v0.243 までは「うら」の結果で宣言の前に C18）。"""
        state = shock_blast(coin=HD)
        after, _ = play(state)
        self.assertEqual([len(p.prizes) for p in after.players], [5, 6])
        self.assertEqual(after.players[0].active.damage, 10)

    def test_final_beam_control(self):
        """［ファイナルビーム］はどちらも満たさない場合に v0.61 から進む（対照。サイドの順番の決定・双方がサイド・双方がバトル場に出す）。"""
        state = final_beam()
        after, kinds = play(state)
        self.assertEqual(kinds[:2], [KNOCK_OUT_POWER, PRIZE_FIRST])
        self.assertIsNone(after.result)
        self.assertEqual(([len(p.prizes) for p in after.players], after.turn_number, after.current_player), ([2, 2], 8, 1))


class KeptC18Test(unittest.TestCase):
    def test_both_sides_win(self):
        """v0.244 は C18。v0.245 から止めず、双方が最後のサイドを取ってサドン・デス。"""
        for state in (restless_sleep(prizes=1, opponent_prizes=1), shock_blast(prizes=1, opponent_prizes=1), strikes_back(prizes=1, opponent_prizes=1)):
            after, _ = play(state)
            self.assertEqual((after.result.outcome, after.result.winner), ("sudden_death", None))

    def test_other_knock_out_effect(self):
        """同じきぜつの判定で学習装置がはたらく（カイリキーの持ち主のベンチ。v0.247 から 2 件）なら、どちらも満たさなくても C18。"""
        rejects(self, with_exp_all_focus_band(strikes_back()), UseAttack(0, 0), C18)  # v0.248: 学習装置ときあいのハチマキ（学習装置だけなら何枚でも止めない）

    def test_unanswered_choice(self):
        """答えていない選択がある段階: 決定の前の確かめ（``programs.AttackRun.suspend`` の ``check_simultaneous(self.res)``。あとの要素できぜつが増えうる）は、勝ちの条件を見ずに
        C18 で止める。今のカードでは「はんげき」の型のダメージは決定をまたいで運ばれ、答えのあとのきぜつの判定で確かめるので、この段階で枠が分かれた盤面は起こらない。そのため、
        枠が分かれた解決を直接作って確かめる（同じ盤面で、ワザのあとの判定の形 ``after_attack``（v0.244 の ``unless_both_win``）は止めない）。"""
        import inspect

        from kyuura_engine.resolution import programs
        from kyuura_engine.resolution.events import FrameKind
        from kyuura_engine.resolution.questions import OpenQuestion

        self.assertIn("check_simultaneous(self.res)  #", inspect.getsource(programs.AttackRun.suspend))
        state = restless_sleep()
        attacker, snorlax = state.players[0].active, state.players[1].active
        res = kernel.Resolution(state)
        attack = res.open_frame(FrameKind.ATTACK, parent=None, player=0, source_pid=attacker.pokemon_id, attack_key=kernel_use(state).key)
        power = res.open_frame(FrameKind.POWER_DAMAGE, parent=attack.frame.id, player=1, source_pid=snorlax.pokemon_id, attack_key=kernel_use(state).key)
        snorlax.damage, attacker.damage = 90, 50
        res.knocked_by.update({snorlax.pokemon_id: attack.frame.id, attacker.pokemon_id: power.frame.id})
        with self.assertRaises(OpenQuestion) as caught:
            kernel.check_simultaneous(res)
        self.assertEqual(caught.exception.key, "counterattack_double_knockout")
        self.assertIsNone(kernel.check_simultaneous(res, after_attack=True))


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree(self):
        fv = max(FORMAT_VERSIONS)
        for name, make in NO_WIN.items():
            with self.subTest(board=name):
                results = [play(make(), mode=m)[0] for m in PREFLIGHT_MODES]
                dicts = [state_to_dict(s, format_version=fv) for s in results]
                self.assertTrue(all(d == dicts[0] for d in dicts))
                self.assertTrue(all(s.rng.getstate() == results[0].rng.getstate() for s in results))
                self.assertTrue(all(s.log == results[0].log for s in results))

    def test_shared_condition_and_legacy_route(self):
        state = restless_sleep()
        gone = [(0, state.players[0].active), (1, state.players[1].active)]
        self.assertEqual(kernel.win_conditions(state, gone), (False, False))
        self.assertTrue(v013_checks.counterattack_settled(state, kernel_use(state), kernel_effect(state)))

    def test_candidate_api(self):
        """候補 API: 宣言の check が受理し、決定（サイドの順番・サイド・バトル場に出す）に答えて、直接のコマンドと同じ状態・乱数・ログになる。"""
        fv = max(FORMAT_VERSIONS)
        for name, make in NO_WIN.items():
            with self.subTest(board=name):
                host = L.ActionHost.from_state(make())
                s = host.session(0)
                r = s.candidates()
                c = next(x for x in r["candidates"] if x["kind"] == L.KIND_USE_ATTACK)
                opt = next(o for o in s.inputs(r["game"], r["revision"], c["id"])["stages"][0]["options"] if o.get("attack_index") == 0)
                self.assertTrue(s.check(r["game"], r["revision"], c["id"], [opt["id"]])["valid"])
                self.assertEqual(s.submit(r["game"], r["revision"], c["id"], [opt["id"]]).outcome, "accepted")
                while host.game.state.decision is not None:
                    d = host.game.state.decision
                    sd = host.session(d.player)
                    r3 = sd.candidates()
                    c3 = next(x for x in r3["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
                    o3 = sd.inputs(r3["game"], r3["revision"], c3["id"])["stages"][0]["options"][0]
                    self.assertTrue(sd.check(r3["game"], r3["revision"], c3["id"], [o3["id"]])["valid"])
                    self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], [o3["id"]]).outcome, "accepted")
                direct = play(make())[0]
                got = host.game.state
                self.assertEqual(state_to_dict(got, format_version=fv), state_to_dict(direct, format_version=fv))
                self.assertEqual((got.rng.getstate(), got.log), (direct.rng.getstate(), direct.log))


class LegacyReferenceTest(unittest.TestCase):
    """v0.13 の経路の参照データ（tests/fixtures/legacy_reference_v0_15.json）は変えず、比べる側に呼び出し 1 つずつの変更を登録した（tests/legacy_reference.py の
    ``RULE_CHANGED_CALLS``。tests/fixtures/legacy_reference_rule_changed_calls_v0_244.json）。比べのテストの中で、盤面が変更の条件
    （``counterattack_double_knockout_without_both_win``）に当たることを確かめてから、登録の新しい結果と比べる。"""

    def test_every_registered_call_is_a_recorded_c18_stop(self):
        import json

        from tests import legacy_reference as LR

        calls = json.loads(LR.PATH.read_text(encoding="utf-8"))["calls"]
        mine = {k: r for k, r in LR.RULE_CHANGED_CALLS.items() if r["change"] == "v0.244"}
        self.assertEqual(len(mine), 60)
        for key, rule in mine.items():
            with self.subTest(key=key):
                self.assertEqual(calls[key]["input"], rule["input"])
                self.assertEqual(calls[key]["outcome"], rule["old"])
                self.assertEqual(rule["old"][:3], ["error", "UnsupportedError", C18])
                self.assertEqual(rule["new"][0], "ok")

    def test_condition(self):
        """変更の条件: どちらも満たさない盤面は当たり、双方が満たす盤面・v0.13 の C18 の確かめに当たらない盤面（［ファイナルビーム］）は当たらない。"""
        from tests import legacy_reference as LR

        self.assertTrue(LR.counterattack_double_knockout_without_both_win(restless_sleep(), UseAttack(0, 0)))
        self.assertFalse(LR.counterattack_double_knockout_without_both_win(restless_sleep(prizes=1, opponent_prizes=1), UseAttack(0, 0)))
        self.assertFalse(LR.counterattack_double_knockout_without_both_win(final_beam(), UseAttack(0, 0)))


if __name__ == "__main__":
    unittest.main()
