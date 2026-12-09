"""v0.245（docs/both-win-v0.245.md）: ワザによるきぜつと特殊能力のダメージによるきぜつ（C18）と、［みちづれ］による双方のきぜつ（HC2）で、双方が勝ちの条件を満たす場合も止めない。

v0.239〜v0.244 の読み S（プレイ用エンジンの実装解釈で、当時の公式の裁定ではない）を、この場合にも当てる: 双方のきぜつを同じきぜつの処理（同時のきぜつ）で扱い、番のプレイヤーが
サイドを取る順番を選び（``prize_first``）、双方がサイドを取ってから、勝ち負けを ``judge.decide``（p.311 の表。満たした条件の多いほうの勝ち、同じならサドン・デス）で決める。
サドン・デスなら ``StartSuddenDeath`` でサイド 1 枚の延長戦を始められる。C18 はワザのあとのきぜつの判定（［わるいねぞう］・［ショックボム］・「はんげき」）と［ファイナルビーム］を
使う答えの確かめを揃え、HC2 は［みちづれ］のはたらく条件・期間を変えない。同じきぜつの判定でほかの効果がはたらく場合・答えていない選択がある段階（決定の前の確かめ）・
はんげきのツメ・W24・S37・先読みの上限と v0.13 の約束の経路の停止は変えない。
"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, ResolveDecision, StartSuddenDeath, UseAttack, apply_command, state_to_dict
from kyuura_engine import legal_actions as L
from kyuura_engine.coins import CoinSide
from kyuura_engine.decisions import KNOCK_OUT_POWER, PRIZE_FIRST
from kyuura_engine.engine import apply_command_with
from kyuura_engine.resolution import kernel, v013_checks
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import with_exp_all_focus_band
from tests.test_c18_no_win_v0_244 import strikes_back
from tests.test_c18_one_side_win_v0_243 import C18, final_beam, kernel_effect, kernel_use, restless_sleep, shock_blast
from tests.test_destiny_bond_one_side_win_v0_239 import bonded
from tests.test_neo_trainer_components_v0_80 import audited, new_events, rejects
from tests.test_sudden_death_v0_134 import with_decklists

HD, TL = CoinSide.HEADS, CoinSide.TAILS
P, B = "ALL_PRIZES_TAKEN", "OPPONENT_CANNOT_FIELD_ACTIVE"
ORDER = {"first": 0, "last": -1}
SUDDEN = ("sudden_death", None)


def c18(make):
    return make, UseAttack(0, 0)


def hc2(*args, **kwargs):
    """［みちづれ］の盤面（番 8: プレイヤー 1 のブーバーの［ひっかく］でゴースがきぜつし、［みちづれ］でブーバーもきぜつする）。"""
    from tests.helpers import H, with_coin_results

    return lambda: with_coin_results(bonded(*args, **kwargs), H, H), UseAttack(1, 0)


# 盤面 → (勝ち負け (outcome, winner), 満たした条件の並び（プレイヤー, 条件）)。プレイヤー 0 は C18 ではワザを使った側、HC2 ではゴースの側
BOARDS = {
    # C18 の枠の比べ（ワザのあとのきぜつの判定）
    "restless_sleep_both_last_prize": (c18(lambda: restless_sleep(prizes=1, opponent_prizes=1)), SUDDEN, [(0, P), (1, P)]),
    "restless_sleep_both_without_bench": (c18(lambda: restless_sleep(bench=False, opponent_bench=False)), SUDDEN, [(0, B), (1, B)]),
    "restless_sleep_prize_and_bench": (c18(lambda: restless_sleep(prizes=1, bench=False)), SUDDEN, [(0, P), (1, B)]),
    "restless_sleep_two_against_one": (c18(lambda: restless_sleep(prizes=1, opponent_prizes=1, opponent_bench=False)), ("win", 0), [(0, P), (0, B), (1, P)]),
    "restless_sleep_one_against_two": (c18(lambda: restless_sleep(prizes=1, opponent_prizes=1, bench=False)), ("win", 1), [(0, P), (1, P), (1, B)]),
    "shock_blast_both_last_prize": (c18(lambda: shock_blast(prizes=1, opponent_prizes=1)), SUDDEN, [(0, P), (1, P)]),
    "strikes_back_both_last_prize": (c18(lambda: strikes_back(prizes=1, opponent_prizes=1)), SUDDEN, [(0, P), (1, P)]),
    # ［ファイナルビーム］を使う答え（v0.244 までは使う選択肢を C18 で止めた）
    "final_beam_both_last_prize": (c18(lambda: final_beam(prizes=1, opponent_prizes=1)), SUDDEN, [(0, P), (1, P)]),
    "final_beam_both_without_bench": (c18(lambda: final_beam(bench=(), opponent_bench=())), SUDDEN, [(0, B), (1, B)]),
    "final_beam_two_against_one": (c18(lambda: final_beam(prizes=1, opponent_prizes=1, opponent_bench=())), ("win", 0), [(0, P), (0, B), (1, P)]),
    # HC2（［みちづれ］）
    "destiny_bond_both_last_prize": (hc2(1, 1), SUDDEN, [(0, P), (1, P)]),
    "destiny_bond_both_without_bench": (hc2(3, 3, gastly_bench=(), attacker_bench=()), SUDDEN, [(0, B), (1, B)]),
    "destiny_bond_prize_and_bench": (hc2(3, 1, attacker_bench=()), SUDDEN, [(0, B), (1, P)]),
    "destiny_bond_two_against_one": (hc2(1, 1, attacker_bench=()), ("win", 0), [(0, P), (0, B), (1, P)]),
}


def play(state, command, *, order="first", mode=None):
    """宣言と、決定（サイドの順番は ``order``、［ファイナルビーム］は使う、ほかは最初の選択肢）に答える。答えた決定の (種類, プレイヤー) を返す。"""
    options = {} if mode is None else {"preflight": mode}
    state = apply_command_with(state, command, **options)
    answered = []
    while state.decision is not None and state.result is None:
        d = state.decision
        answered.append((d.kind, d.player))
        state = apply_command_with(state, ResolveDecision(d.player, d.id, (d.options[ORDER[order]] if d.kind == PRIZE_FIRST else d.options[0],)), **options)
    return state, answered


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


class BothWinTest(unittest.TestCase):
    def test_judge_decides_with_both_prize_orders(self):
        """どの盤面も、サイドの順番の決定のどちらの答えでも、双方がきぜつ（同時のきぜつ）・双方がサイドを 1 枚ずつ（答えた順に）取り、勝ち負けの表どおりに終わる。"""
        for name, ((make, command), outcome, conditions) in BOARDS.items():
            results = []
            for order in ORDER:
                with self.subTest(board=name, order=order):
                    state = make()
                    after, answered = play(state, command, order=order)
                    turn = state.current_player
                    self.assertEqual(answered[[k for k, _ in answered].index(PRIZE_FIRST)], (PRIZE_FIRST, turn))  # 番のプレイヤーが選ぶ
                    knocked = new_events(state, after, "knock_out")
                    self.assertEqual((len(knocked), all(e.get("simultaneous") for e in knocked)), (2, True))
                    takers = [e["player"] for e in new_events(state, after, "take_prize")]
                    self.assertEqual(takers, [0, 1] if order == "first" else [1, 0])
                    self.assertEqual((after.result.outcome, after.result.winner), outcome)
                    self.assertEqual(sorted(after.result.conditions), sorted(conditions))
                    self.assertEqual(after.phase, Phase.SUDDEN_DEATH if outcome == SUDDEN else Phase.GAME_OVER)
                    self.assertIsNone(after.decision)
                    audited(self, after)
                    results.append(after.result)
            self.assertEqual(results[0], results[1], name)

    def test_sudden_death_starts_one_prize_extension(self):
        """同数（サドン・デス）の盤面は、既存の ``StartSuddenDeath`` でサイド 1 枚の延長戦を始められる（構築の盤面にデッキリストを付けて）。進化したポケモンを置いた構築の盤面は
        進化のログがなく延長戦の前の整合の確かめに通らないので、たねポケモンだけの盤面（［わるいねぞう］・［みちづれ］）で確かめる。"""
        for name, ((make, command), outcome, _) in BOARDS.items():
            if outcome != SUDDEN or not name.startswith(("restless_sleep", "destiny_bond")):
                continue
            with self.subTest(board=name):
                after, _ = play(with_decklists(make()), command)
                new = apply_command(after, StartSuddenDeath())
                self.assertEqual((new.segment_index, new.initial_prize_count), (1, 1))
                self.assertEqual((new.log[0]["kind"], new.log[0]["prize_count"]), ("sudden_death_started", 1))
                self.assertIsNone(new.result)
                self.assertEqual(len(new.segments), 1)
                self.assertEqual(new.segments[0].result, after.result)

    def test_destiny_bond_trigger_kept(self):
        """［みちづれ］のはたらく条件・期間は変えない（使っていない・効果が切れたあとは、双方が最後のサイドでも［みちづれ］ははたらかず、攻撃側の勝ち）。"""
        from tests.test_destiny_bond_one_side_win_v0_239 import run

        for action in ("end_turn", "expired"):
            with self.subTest(action=action):
                state = bonded(1, 1, action=action)
                _, new = run(state, UseAttack(1, 0))
                self.assertEqual(new_events(state, new, "destiny_bond"), [])
                self.assertEqual((new.result.outcome, new.result.winner), ("win", 1))


class KeptStopsTest(unittest.TestCase):
    def test_other_knock_out_effect(self):
        """同じきぜつの判定で学習装置がはたらくなら、双方が満たしても C18 のまま（v0.247 から学習装置の候補が 2 件の盤面）。"""
        rejects(self, with_exp_all_focus_band(strikes_back(prizes=1, opponent_prizes=1)), UseAttack(0, 0), C18)  # v0.248: 学習装置ときあいのハチマキ（学習装置だけなら何枚でも止めない）

    def test_unanswered_choice(self):
        """答えていない選択がある段階（決定の前の確かめ ``check_simultaneous(res)``）は、勝ちの条件を見ずに C18 で止める（今のカードでは起こらない段階。枠が分かれた解決を
        直接作る。ワザのあとの判定の形 ``after_attack`` は止めない）。双方が最後のサイドを取る盤面。"""
        from kyuura_engine.resolution.events import FrameKind
        from kyuura_engine.resolution.questions import OpenQuestion

        state = restless_sleep(prizes=1, opponent_prizes=1)
        attacker, snorlax = state.players[0].active, state.players[1].active
        res = kernel.Resolution(state)
        attack = res.open_frame(FrameKind.ATTACK, parent=None, player=0, source_pid=attacker.pokemon_id, attack_key=kernel_use(state).key)
        power = res.open_frame(FrameKind.POWER_DAMAGE, parent=attack.frame.id, player=1, source_pid=snorlax.pokemon_id, attack_key=kernel_use(state).key)
        snorlax.damage, attacker.damage = 90, 50
        res.knocked_by.update({snorlax.pokemon_id: attack.frame.id, attacker.pokemon_id: power.frame.id})
        self.assertEqual(kernel.win_conditions(state, kernel.knocked(res)), (True, True))
        with self.assertRaises(OpenQuestion) as caught:
            kernel.check_simultaneous(res)
        self.assertEqual(caught.exception.key, "counterattack_double_knockout")
        self.assertIsNone(kernel.check_simultaneous(res, after_attack=True))


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree_with_direct_command(self):
        for name, ((make, command), _, _) in BOARDS.items():
            for order in ORDER:
                with self.subTest(board=name, order=order):
                    direct = fingerprint(play(make(), command, order=order)[0])
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(fingerprint(play(make(), command, order=order, mode=mode)[0]), direct, mode)

    def test_legacy_route_uses_all_results(self):
        """比べる方法 legacy: v0.13 の C18 の確かめに当たる盤面は、勝ちの条件によらずすべての結果を試す方法で確かめる（``v013_checks.counterattack_settled``）。"""
        for state in (restless_sleep(), restless_sleep(prizes=1, opponent_prizes=1)):
            self.assertTrue(v013_checks.counterattack_settled(state, kernel_use(state), kernel_effect(state)))
        self.assertFalse(hasattr(v013_checks, "counterattack_settled_unless_both_win"))

    def test_candidate_api(self):
        """候補 API: 宣言と、決定（［ファイナルビーム］の使う・サイドの順番・サイド）の check が受理し、直接のコマンドと同じ状態・乱数・ログになる。"""
        for name, ((make, command), _, _) in BOARDS.items():
            with self.subTest(board=name):
                host = L.ActionHost.from_state(make())
                s = host.session(command.player)
                r = s.candidates()
                c = next(x for x in r["candidates"] if x["kind"] == L.KIND_USE_ATTACK)
                opt = next(o for o in s.inputs(r["game"], r["revision"], c["id"])["stages"][0]["options"] if o.get("attack_index") == command.attack_index)
                self.assertTrue(s.check(r["game"], r["revision"], c["id"], [opt["id"]])["valid"])
                self.assertEqual(s.submit(r["game"], r["revision"], c["id"], [opt["id"]]).outcome, "accepted")
                while host.game.state.decision is not None:
                    d = host.game.state.decision
                    sd = host.session(d.player)
                    r3 = sd.candidates()
                    c3 = next(x for x in r3["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
                    o3 = sd.inputs(r3["game"], r3["revision"], c3["id"])["stages"][0]["options"][0]
                    if d.kind == KNOCK_OUT_POWER:
                        self.assertNotEqual(o3.get("processability"), "unresolved_ruling")
                    self.assertTrue(sd.check(r3["game"], r3["revision"], c3["id"], [o3["id"]])["valid"])
                    self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], [o3["id"]]).outcome, "accepted")
                self.assertEqual(fingerprint(host.game.state), fingerprint(play(make(), command)[0]))


if __name__ == "__main__":
    unittest.main()
