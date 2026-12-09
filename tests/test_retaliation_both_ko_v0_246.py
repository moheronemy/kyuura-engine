"""v0.246（docs/retaliation-both-ko-v0.246.md）: 前の番のワザの効果で返すダメージ（W24・S37。``UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT``）で双方がきぜつする場合も止めない。

今の番のワザによるきぜつと、そのワザがはたらかせた返すダメージ（［ほのおのかべ］・［こうらがえし］・［クロスカウンター］など。解決の基盤の返す効果の枠）によるきぜつを、
C18 と同じ読み S（v0.239〜v0.245。プレイ用エンジンの実装解釈で、当時の公式の裁定ではない）で同じきぜつの処理（同時のきぜつ）として扱う: 番のプレイヤーがサイドを取る
順番を選び（``prize_first``）、双方がサイドを取ってから、勝ち負けを ``judge.decide``（p.311 の表）で決める。決まらなければ双方がバトル場に出して対戦を続け、条件の数が
同じならサドン・デス。同じきぜつの判定でほかの効果がはたらく場合・答えていない選択がある段階（決定の前の確かめ）・先読みの上限と v0.13 の約束の経路の停止は変えない。
"""

from __future__ import annotations

import unittest
from unittest import mock

from kyuura_engine import Phase, ResolveDecision, StartSuddenDeath, UseAttack, apply_command, state_to_dict
from kyuura_engine import legal_actions as L
from kyuura_engine.decisions import PRIZE_FIRST
from kyuura_engine.engine import apply_command_with
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.resolution import kernel, preflight, v013_checks
from kyuura_engine.resolution.flow import check_use_attack
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.effects import AttackUse
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import (
    DARK_WARTORTLE, FIRE, H, PONYTA, RATTATA, ROCKET_SQUIRTLE, ROCKETS_MOLTRES, T, build_test_state, with_coin_results, with_exp_all_focus_band,
    with_last_prizes,
)
from tests.test_conditional_damage_energy_v0_45 import ROCKETS_HITMONCHAN, F, mon
from tests.test_conditional_damage_energy_v0_45 import attack as v045_attack
from tests.test_conditional_damage_energy_v0_45 import board as v045_board
from tests.test_neo_trainer_components_v0_80 import audited, new_events, rejects
from tests.test_sudden_death_v0_134 import with_decklists

W24 = "UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT"
TURN = 7  # プレイヤー 0 の番。プレイヤー 1 は 6 番に効果を受けた
P, B = "ALL_PRIZES_TAKEN", "OPPONENT_CANNOT_FIELD_ACTIVE"
ORDER = {"first": 0, "last": -1}
SUDDEN = ("sudden_death", None)
CONTINUE = (None, None)


def retaliation(kind, *, prizes=6, opponent_prizes=6, bench=(RATTATA,), opponent_bench=(RATTATA,)):
    """プレイヤー 0 のポニータの［ほのおのしっぽ］30 で、前の番に効果を受けたプレイヤー 1 のポケモンがきぜつし、返すダメージでポニータもきぜつする盤面と、そのコマンド。

    - ``fire_wall``（W24）: R団のファイヤー（ダメージ 30）の［ほのおのかべ］10 で、ポニータ（ダメージ 30。HP 40）がきぜつする
    - ``shell``（S37）: わるいカメール（ダメージ 30）の［こうらがえし］で受けた 30 を返し、弱点（水）で 60 になってポニータ（HP 40）がきぜつする"""
    ponyta = {"card": PONYTA, "energy": [FIRE, FIRE]}
    if kind == "fire_wall":
        attacker, holder = {**ponyta, "damage": 30}, {"card": ROCKETS_MOLTRES, "damage": 30, "retaliation": TURN - 1}
    else:
        attacker, holder = ponyta, {"card": DARK_WARTORTLE, "evolved_from": ROCKET_SQUIRTLE, "damage": 30, "retaliation_received": TURN - 1}
    state = build_test_state([
        {"active": attacker, "bench": list(bench), "prizes": prizes},
        {"active": holder, "bench": list(opponent_bench), "prizes": opponent_prizes},
    ], turn_number=TURN)
    return state, UseAttack(0, 1)


def cross_counter(coin, *, last_prizes=False):
    """v0.45 の盤面: R団のエビワラー（ダメージ 40）が前の番に［クロスカウンター］を使い、相手（プレイヤー 1）のコラッタのワザでエビワラーがきぜつする。返すのはコインの
    「おもて」のときだけ（受けたダメージの 2 倍。コラッタもきぜつする）。``last_prizes`` なら双方のサイドを 1 枚にする。"""
    state = v045_attack(v045_board(mon(ROCKETS_HITMONCHAN, (F, F, F), damage=40), mon(RATTATA, (F,))), 0)
    if last_prizes:
        state = with_last_prizes(state)
    return with_coin_results(state, coin), UseAttack(1, 0)


# 盤面 → (勝ち負け (outcome, winner)、満たした条件の並び)。プレイヤー 0 はワザを使った側（返すダメージできぜつする）
BOARDS = {
    f"{kind}_{name}": (lambda kind=kind, kw=kw: retaliation(kind, **kw), outcome, conditions)
    for kind in ("fire_wall", "shell")
    for name, kw, outcome, conditions in (
        ("continue", {}, CONTINUE, []),
        ("attacker_wins", {"prizes": 1}, ("win", 0), [(0, P)]),
        ("holder_wins", {"opponent_prizes": 1}, ("win", 1), [(1, P)]),
        ("both_last_prize", {"prizes": 1, "opponent_prizes": 1}, SUDDEN, [(0, P), (1, P)]),
        ("both_without_bench", {"bench": (), "opponent_bench": ()}, SUDDEN, [(0, B), (1, B)]),
        ("two_against_one", {"prizes": 1, "opponent_prizes": 1, "opponent_bench": ()}, ("win", 0), [(0, P), (0, B), (1, P)]),
    )
}


def play(state, command, *, order="first", mode=None):
    """宣言と決定（サイドの順番は ``order``、ほかは最初の選択肢）に答える。答えた決定の (種類, プレイヤー) を返す。"""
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


class RetaliationBothKnockOutTest(unittest.TestCase):
    def test_outcomes_with_both_prize_orders(self):
        """どの盤面も、サイドの順番の決定のどちらの答えでも、双方がきぜつ（同時のきぜつ）・双方がサイドを 1 枚ずつ（答えた順に）取り、勝ち負けの表どおりに終わるか、
        決まらなければ双方がバトル場に出して相手の番になる。"""
        for name, (make, outcome, conditions) in BOARDS.items():
            results = []
            for order in ORDER:
                with self.subTest(board=name, order=order):
                    state, command = make()
                    after, answered = play(state, command, order=order)
                    self.assertEqual(answered[0], (PRIZE_FIRST, 0))  # 番のプレイヤーが選ぶ
                    knocked = new_events(state, after, "knock_out")
                    self.assertEqual(([e["player"] for e in knocked], all(e.get("simultaneous") for e in knocked)), ([1, 0], True))
                    self.assertEqual([e["player"] for e in new_events(state, after, "take_prize")], [0, 1] if order == "first" else [1, 0])
                    if outcome == CONTINUE:
                        self.assertIsNone(after.result)
                        self.assertEqual((after.phase, after.current_player, [len(p.prizes) for p in after.players]), (Phase.MAIN, 1, [5, 5]))
                        self.assertEqual([after.card_def(p.active.card).id for p in after.players], [RATTATA, RATTATA])
                        results.append(None)
                    else:
                        self.assertEqual((after.result.outcome, after.result.winner), outcome)
                        self.assertEqual(sorted(after.result.conditions), sorted(conditions))
                        self.assertEqual(after.phase, Phase.SUDDEN_DEATH if outcome == SUDDEN else Phase.GAME_OVER)
                        self.assertIsNone(after.decision)
                        results.append(after.result)
                    audited(self, after)
            self.assertEqual(results[0], results[1], name)

    def test_cross_counter_both_coin_sides(self):
        """［クロスカウンター］（コインの「おもて」で返す）: 「おもて」なら 2 匹が同時にきぜつし（サイドが残れば双方がバトル場に出して続け、双方が最後のサイドならサドン・デス）、
        「うら」ならエビワラーだけがきぜつする。"""
        for coin, last, expected in ((H, False, ([0, 1], CONTINUE)), (H, True, ([0, 1], SUDDEN)), (T, False, ([0], CONTINUE)), (T, True, ([0], ("win", 1)))):
            with self.subTest(coin=coin, last_prizes=last):
                state, command = cross_counter(coin, last_prizes=last)
                after, _ = play(state, command)
                knocked = new_events(state, after, "knock_out")
                self.assertEqual([e["player"] for e in knocked], expected[0])
                self.assertEqual(all(e.get("simultaneous") for e in knocked), len(knocked) == 2)
                self.assertEqual(None if after.result is None else (after.result.outcome, after.result.winner), None if expected[1] == CONTINUE else expected[1])
                audited(self, after)

    def test_sudden_death_starts_one_prize_extension(self):
        """同数（サドン・デス）の盤面は、既存の ``StartSuddenDeath`` でサイド 1 枚の延長戦を始められる。進化したポケモン（わるいカメール）の構築の盤面は進化のログがなく
        延長戦の前の整合の確かめに通らないので、たねポケモンだけの［ほのおのかべ］の盤面で確かめる。"""
        for name, (make, outcome, _) in BOARDS.items():
            if outcome != SUDDEN or not name.startswith("fire_wall"):
                continue
            with self.subTest(board=name):
                state, command = make()
                after, _ = play(with_decklists(state), command)
                new = apply_command(after, StartSuddenDeath())
                self.assertEqual((new.segment_index, new.initial_prize_count), (1, 1))
                self.assertEqual((new.log[0]["kind"], new.log[0]["prize_count"]), ("sudden_death_started", 1))
                self.assertIsNone(new.result)


class KeptStopsTest(unittest.TestCase):
    def test_other_knock_out_effect(self):
        """同じきぜつの判定で学習装置がはたらくなら、勝ちの条件によらず W24・S37 のまま（どの先読みの方法でも）。"""
        for kind in ("fire_wall", "shell"):
            for kw in ({}, {"prizes": 1, "opponent_prizes": 1}):
                with self.subTest(kind=kind, **kw):
                    state, command = retaliation(kind, **kw)
                    rejects(self, with_exp_all_focus_band(state), command, W24)
        state, command = cross_counter(H)
        rejects(self, with_exp_all_focus_band(state), command, W24)

    def test_unanswered_choice(self):
        """答えていない選択がある段階（決定の前の確かめ ``check_simultaneous(res)``）は、W24・S37 で止める（枠が分かれた解決を直接作る。ワザのあとの判定の形
        ``after_attack`` は止めない）。"""
        from kyuura_engine.resolution.events import FrameKind
        from kyuura_engine.resolution.questions import OpenQuestion

        state, command = retaliation("fire_wall")
        ponyta, moltres = state.players[0].active, state.players[1].active
        key = check_use_attack(state, command)[0].key
        res = kernel.Resolution(state)
        attack = res.open_frame(FrameKind.ATTACK, parent=None, player=0, source_pid=ponyta.pokemon_id, attack_key=key)
        wall = res.open_frame(FrameKind.RETALIATION, parent=attack.frame.id, player=1, source_pid=moltres.pokemon_id, attack_key=key)
        moltres.damage, ponyta.damage = 60, 40
        res.knocked_by.update({moltres.pokemon_id: attack.frame.id, ponyta.pokemon_id: wall.frame.id})
        with self.assertRaises(OpenQuestion) as caught:
            kernel.check_simultaneous(res)
        self.assertEqual(caught.exception.key, "retaliation_double_knockout")
        self.assertIsNone(kernel.check_simultaneous(res, after_attack=True))

    def test_preflight_limit_fallback(self):
        """先読みの上限を超えたあとの確かめ（v0.13 の止める関数。方法 ``legacy_after_limit``）は、新しい読みを当てずに W24 で止める。先読みで試す結果があるのは
        コインを投げる盤面なので、［クロスカウンター］の盤面（コインの「おもて」「うら」のどちらの実際の処理でも）で上限を 0 にして確かめる。"""
        for coin in (H, T):
            with self.subTest(coin=coin):
                state, command = cross_counter(coin)
                with mock.patch.object(preflight, "MAX_BRANCHES", 0), self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, command)
                self.assertEqual(caught.exception.code, W24)


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree_with_direct_command(self):
        cases = {name: make for name, (make, _, _) in BOARDS.items()}
        cases.update({f"cross_counter_{c.value}": (lambda c=c: cross_counter(c)) for c in (H, T)})
        for name, make in cases.items():
            for order in ORDER:
                with self.subTest(board=name, order=order):
                    direct = fingerprint(play(*make(), order=order)[0])
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(fingerprint(play(*make(), order=order, mode=mode)[0]), direct, mode)

    def test_legacy_route_uses_all_results(self):
        """比べる方法 legacy: v0.13 の W24・S37 の確かめに当たる盤面は、すべての結果を試す方法で確かめる（``v013_checks.retaliation_settled``）。"""
        for kind in ("fire_wall", "shell"):
            state, command = retaliation(kind)
            request = check_use_attack(state, command)[0]
            self.assertTrue(v013_checks.retaliation_settled(state, AttackUse(0, request.attacker.pokemon_id, request.key), request.effect))

    def test_candidate_api(self):
        """候補 API: 宣言と決定（サイドの順番・サイド・バトル場に出す）の check が受理し、直接のコマンドと同じ状態・乱数・ログになる。"""
        cases = {name: make for name, (make, _, _) in BOARDS.items()}
        cases["cross_counter_heads"] = lambda: cross_counter(H)
        for name, make in cases.items():
            with self.subTest(board=name):
                state, command = make()
                host = L.ActionHost.from_state(state)
                s = host.session(command.player)
                r = s.candidates()
                c = next(x for x in r["candidates"] if x["kind"] == L.KIND_USE_ATTACK)
                opt = next(o for o in s.inputs(r["game"], r["revision"], c["id"])["stages"][0]["options"] if o.get("attack_index") == command.attack_index)
                self.assertTrue(s.check(r["game"], r["revision"], c["id"], [opt["id"]])["valid"])
                self.assertEqual(s.submit(r["game"], r["revision"], c["id"], [opt["id"]]).outcome, "accepted")
                while host.game.state.decision is not None and host.game.state.result is None:
                    d = host.game.state.decision
                    sd = host.session(d.player)
                    r3 = sd.candidates()
                    c3 = next(x for x in r3["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
                    o3 = sd.inputs(r3["game"], r3["revision"], c3["id"])["stages"][0]["options"][0]
                    self.assertTrue(sd.check(r3["game"], r3["revision"], c3["id"], [o3["id"]])["valid"])
                    self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], [o3["id"]]).outcome, "accepted")
                self.assertEqual(fingerprint(host.game.state), fingerprint(play(*make())[0]))


if __name__ == "__main__":
    unittest.main()
