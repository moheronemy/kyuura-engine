"""v0.253: ポケモンチェックの 2 の「どく」だけで、両方のプレイヤーのポケモンがきぜつする（docs/pokemon-check-double-knockout-v0.253.md）。

v0.3a から、両方のプレイヤーのポケモンが同じポケモンチェックの「どく」できぜつする場合は、ダメージを与える前に止めていた（``UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT``）。
v0.253 から、1 の「指示されたこと」（悪エネルギー・くろこげマーカー・きのみ）がなく、2 の「どく」だけできぜつするなら、実装解釈として両方にどくのダメージを与えてから、
いっしょにきぜつの処理に送る。サイドを取る順番は番を終えたプレイヤーが選び（既存の ``prize_first``）、勝ち負けは既存の判定（満たした勝利条件の数が同じならサドン・デス）、
対戦が続くならバトル場に出すのは次の番のプレイヤーから。

- 両方が交代して続く・片方が勝つ・同じ数の条件でサドン・デス、番を終えたのがプレイヤー 1 の場合
- 直接のコマンドと候補 API・先読みの方式が同じ状態・乱数・ログになる
- 対照: 片方だけきぜつ（今までどおり）、1 の「指示されたこと」がある盤面（悪エネルギー・くろこげマーカー・きのみ）、きぜつの処理の窓の問い（ふしちょう）に当たる盤面は、
  今までどおりダメージの前に止める
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import EndTurn, Phase, ResolveDecision, apply_command, check_invariants, state_to_dict
from kyuura_engine import legal_actions as L
from kyuura_engine.engine import apply_command_with
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.state import Poison

from tests import helpers as H
from tests.helpers import GROWLITHE, MUK, GRIMER, PONYTA, RATTATA, ROCKETS_MOLTRES, build_test_state
from tests.test_darkness_metal_energy_v0_78 import DC, DK, HITMONCHAN
from tests.test_darkness_metal_energy_v0_78 import board as darkness_board
from tests.test_darkness_metal_energy_v0_78 import mon as darkness_mon
from tests.test_marker_check_field_reset_v0_91 import BERRY

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOUBLE_KO = "UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT"


def poisoned(card=RATTATA, damage=20, **extra):
    return {"card": card, "damage": damage, "poison": 10, **extra}


def both(*, bench0=(PONYTA,), bench1=(PONYTA,), prizes0=6, prizes1=6, current=0, active0=None, active1=None, turn=None):
    """両方のバトル場のコラッタ（HP 30・ダメージ 20）がどく状態で、ポケモンチェックの 10 ダメージで両方きぜつする。番を終えるのは ``current``。"""
    return build_test_state([{"active": active0 or poisoned(), "bench": list(bench0), "prizes": prizes0},
                             {"active": active1 or poisoned(), "bench": list(bench1), "prizes": prizes1}],
                            current_player=current, turn_number=turn or (3 if current == 0 else 4))


CASES = {
    "continue": {},
    "continue_player1_ended": {"current": 1},
    "win_opponent_cannot_field": {"bench1": ()},
    "win_last_prize": {"prizes0": 1},
    "sudden_death_no_bench": {"bench0": (), "bench1": ()},
    "sudden_death_last_prizes": {"prizes0": 1, "prizes1": 1},
    "sudden_death_prize_and_field": {"prizes0": 1, "bench0": ()},
}


def answer(state, first=None, *, mode=None):
    """決定に答える（先にサイドを取るプレイヤーは ``first``、ほかは最初の選べるもの）。答えた (種類, プレイヤー, 答え) の並び。"""
    options = {} if mode is None else {"preflight": mode}
    answered = []
    while state.decision is not None:
        d = state.decision
        choice = first if d.kind == "prize_first" and first is not None else d.options[0]
        answered.append((d.kind, d.player, choice))
        state = apply_command_with(state, ResolveDecision(d.player, d.id, (choice,)), **options)
        assert check_invariants(state) == [], check_invariants(state)
    return state, answered


def play_direct(name, first=None, *, mode=None):
    state = both(**CASES[name])
    options = {} if mode is None else {"preflight": mode}
    state = apply_command_with(state, EndTurn(state.current_player), **options)
    return answer(state, first, mode=mode)[0]


def play_candidates(name, first=None):
    state = both(**CASES[name])
    host = L.ActionHost.from_state(state)
    s = host.session(state.current_player)
    r = s.candidates()
    c = next(x for x in r["candidates"] if x["kind"] == L.KIND_END_TURN)
    assert s.submit(r["game"], r["revision"], c["id"], []).outcome == "accepted"
    while host.game.state.decision is not None:
        d = host.game.state.decision
        s = host.session(d.player)
        r = s.candidates()
        c = next(x for x in r["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
        stage = s.inputs(r["game"], r["revision"], c["id"])["stages"][0]
        assert stage["decision_kind"] == d.kind, (stage["decision_kind"], d.kind)
        wanted = first if d.kind == "prize_first" and first is not None else d.options[0]
        found = [o["id"] for o in stage["options"] if "value" in o and o["value"] == wanted]
        ids = found or [stage["options"][d.options.index(wanted)]["id"]]  # 選べるものの並び（決定の options と同じ順）
        assert s.check(r["game"], r["revision"], c["id"], ids)["valid"]
        assert s.submit(r["game"], r["revision"], c["id"], ids).outcome == "accepted"
    return host.game.state


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


def new_events(before, after, kind=None):
    return [dict(e) for e in after.log[len(before.log):] if kind is None or e["kind"] == kind]


class OutcomeTest(unittest.TestCase):
    def test_damage_then_knock_out_both(self):
        for name, kwargs in CASES.items():
            with self.subTest(case=name):
                before = both(**kwargs)
                ended = apply_command(before, EndTurn(before.current_player))
                order = [before.current_player, 1 - before.current_player]  # 番を終えたプレイヤーの場から
                kinds = [e["kind"] for e in new_events(before, ended)]
                self.assertEqual(kinds[-5:], ["pokemon_check", "poison_damage", "poison_damage", "knock_out", "knock_out"])
                self.assertEqual([e["player"] for e in new_events(before, ended, "poison_damage")], order)
                self.assertEqual([(e["player"], e["timing"]) for e in new_events(before, ended, "knock_out")], [(p, "pokemon_check") for p in order])
                self.assertEqual([p.active for p in ended.players], [None, None])
                # サイドを先に取るプレイヤーは、番を終えたプレイヤーが選ぶ（既存の prize_first）
                d = ended.decision
                self.assertEqual((ended.phase, d.kind, d.player, d.options), (Phase.DECISION, "prize_first", before.current_player, (0, 1)))
                self.assertEqual(check_invariants(ended), [])

    def test_both_promote_and_continue(self):
        for name in ("continue", "continue_player1_ended"):
            ended_by = CASES[name].get("current", 0)
            nxt = 1 - ended_by
            for first in (0, 1):
                with self.subTest(case=name, first=first):
                    done, answered = answer(apply_command(both(**CASES[name]), EndTurn(ended_by)), first)
                    self.assertEqual(answered[0], ("prize_first", ended_by, first))
                    self.assertEqual([(k, p) for k, p, _ in answered[1:]],
                                     [("take_prize", first), ("take_prize", 1 - first), ("promote_active", nxt), ("promote_active", ended_by)])
                    self.assertEqual([len(p.prizes) for p in done.players], [5, 5])
                    self.assertEqual((done.phase, done.current_player, done.result), (Phase.MAIN, nxt, None))  # 次の番に進む
                    self.assertTrue(all(p.active is not None for p in done.players))

    def test_one_side_wins(self):
        for name, winner, condition in (("win_opponent_cannot_field", 0, "OPPONENT_CANNOT_FIELD_ACTIVE"), ("win_last_prize", 0, "ALL_PRIZES_TAKEN")):
            for first in (0, 1):
                with self.subTest(case=name, first=first):
                    done, answered = answer(apply_command(both(**CASES[name]), EndTurn(0)), first)
                    self.assertEqual([k for k, _, _ in answered], ["prize_first", "take_prize", "take_prize"])  # 勝ち負けは両方がサイドを取ったあと
                    self.assertEqual((done.phase, done.result.outcome, done.result.winner), (Phase.GAME_OVER, "win", winner))
                    self.assertIn((winner, condition), done.result.conditions)

    def test_same_number_of_conditions_is_sudden_death(self):
        for name, conditions in (("sudden_death_no_bench", {(0, "OPPONENT_CANNOT_FIELD_ACTIVE"), (1, "OPPONENT_CANNOT_FIELD_ACTIVE")}),
                                 ("sudden_death_last_prizes", {(0, "ALL_PRIZES_TAKEN"), (1, "ALL_PRIZES_TAKEN")}),
                                 ("sudden_death_prize_and_field", {(0, "ALL_PRIZES_TAKEN"), (1, "OPPONENT_CANNOT_FIELD_ACTIVE")})):
            with self.subTest(case=name):
                done, _ = answer(apply_command(both(**CASES[name]), EndTurn(0)), 0)
                self.assertEqual((done.phase, done.result.outcome, done.result.winner), (Phase.SUDDEN_DEATH, "sudden_death", None))
                self.assertEqual(set(done.result.conditions), conditions)


class RoutesTest(unittest.TestCase):
    def test_candidate_api_matches_direct(self):
        for name in CASES:
            for first in (0, 1):
                with self.subTest(case=name, first=first):
                    self.assertEqual(fingerprint(play_candidates(name, first)), fingerprint(play_direct(name, first)))

    def test_preflight_modes_match_direct(self):
        for name in CASES:
            for mode in PREFLIGHT_MODES:
                with self.subTest(case=name, mode=mode):
                    self.assertEqual(fingerprint(play_direct(name, 1, mode=mode)), fingerprint(play_direct(name, 1)))


class ContrastTest(unittest.TestCase):
    def halted_before_damage(self, state, *, contains=None):
        after = apply_command(state, EndTurn(state.current_player))
        self.assertEqual((after.phase, after.halt.code), (Phase.HALTED, DOUBLE_KO))
        self.assertEqual(new_events(state, after, "poison_damage"), [])  # ダメージを与える前
        self.assertEqual(new_events(state, after, "knock_out"), [])
        self.assertEqual(check_invariants(after), [])
        if contains is not None:
            self.assertIn(contains, after.halt.message)
        return after

    def test_one_side_only_is_unchanged(self):
        state = build_test_state([{"active": poisoned(), "bench": [PONYTA]}, {"active": poisoned(GROWLITHE), "bench": [PONYTA]}], turn_number=3)
        done, answered = answer(apply_command(state, EndTurn(0)))
        self.assertEqual([(k, p) for k, p, _ in answered], [("take_prize", 1), ("promote_active", 0)])
        self.assertEqual((done.players[1].active.damage, done.players[1].active.conditions.poison), (30, Poison(10)))

    def test_step_one_effects_keep_the_halt(self):
        # 悪エネルギー（1 の「指示されたこと」）で、どく状態でない両方がきぜつする（v0.78 の停止）
        self.halted_before_damage(darkness_board(active=darkness_mon(HITMONCHAN, (DK,), damage=60), opponent_active=darkness_mon(HITMONCHAN, (DC,), damage=60)))
        # 悪エネルギーのダメージと「どく」の両方で、両方がきぜつする
        self.halted_before_damage(darkness_board(active=darkness_mon(HITMONCHAN, (DK,), damage=50, poison=10),
                                                 opponent_active=darkness_mon(HITMONCHAN, damage=60, poison=10)))
        # 「どく」だけで両方がきぜつするが、場にきのみ（はたらかない控えのポケモン）がある
        self.halted_before_damage(both(bench0=({"card": PONYTA, "trainers": [(BERRY, None)]},)))

    def test_post_knockout_questions_keep_the_halt(self):
        # 両方のふしちょう（P32）・ふしちょうとかがくへんかガスの発生源（P19）がいっしょにきぜつする
        self.halted_before_damage(both(active0=poisoned(ROCKETS_MOLTRES, damage=50), active1=poisoned(ROCKETS_MOLTRES, damage=50)),
                                  contains="UNRESOLVED_POST_KNOCKOUT_POWERS_ORDER")
        self.halted_before_damage(both(active0=poisoned(ROCKETS_MOLTRES, damage=50), active1=poisoned(MUK, damage=60, evolved_from=GRIMER, evolved_turn=4, played_turn=2), turn=5),
                                  contains="UNRESOLVED_PHOENIX_GAS_SOURCE_KNOCKOUT")

    def test_one_phoenix_is_offered_after_the_judge(self):
        state = both(active0=poisoned(ROCKETS_MOLTRES, damage=50))
        done, answered = answer(apply_command(state, EndTurn(0)), 0)
        kinds = [k for k, _, _ in answered]
        self.assertEqual(kinds[:3], ["prize_first", "take_prize", "take_prize"])
        self.assertEqual(kinds.index("post_knockout_power"), 3)  # サイド → 勝ち負け → ふしちょう → バトル場に出す
        self.assertEqual([(k, p) for k, p, _ in answered if k == "promote_active"], [("promote_active", 1), ("promote_active", 0)])
        self.assertEqual((done.phase, done.current_player), (Phase.MAIN, 1))


class DocumentTest(unittest.TestCase):
    def test_document_and_numbers(self):
        text = (ROOT / "docs" / "pokemon-check-double-knockout-v0.253.md").read_text(encoding="utf-8")
        raw = (ROOT / "docs" / "pokemon-check-double-knockout-v0.253.json").read_text(encoding="utf-8")
        for phrase in ("_pokemon_check_plan", "knockout_check", "_pokemon_check_knocked_both", "prize_first", "judge.decide", "ccefd51", "c2fb091", "23c62a2",
                       "vai-pcdk253-run", "Z59 対 C116", "UNRESOLVED_POKEMON_CHECK_BERRY_ORDER", "問題は 0", "P19", "P32"):
            self.assertIn(phrase, text)
        data = json.loads(raw)
        self.assertEqual(data["engine_version"], "0.253.0")
        self.assertEqual(data["total"], {"games": 1, "reached_same_pokemon_check": 1, "both_knocked_out_there": 1, "rerun_halted": 0, "rerun_ended_by_game_over": 1})
        stop = data["stop"]
        self.assertEqual((stop["code"], stop["turn"], stop["turn_ended_by"]), (DOUBLE_KO, 9, 0))
        self.assertEqual(stop["step_one"], {"darkness_energy": 0, "char_markers": 0, "berries": 0})
        self.assertTrue(stop["knocked_out_only_by_poison"])
        rerun = data["rerun"]
        self.assertEqual([k["player"] for k in rerun["same_pokemon_check"]["knock_out"]], [0, 1])
        self.assertEqual([(d["actor"], d["decision_kind"], d["outcome"]) for d in rerun["decisions_after"]],
                         [(0, "prize_first", "accepted"), (0, "take_prize", "accepted"), (1, "take_prize", "accepted")])
        self.assertEqual((rerun["end"]["termination"], rerun["end"]["winner"], rerun["halted"]), ("game_over", 0, 0))
        self.assertEqual(data["distribution"]["check_distribution"], {"exit": 0, "required": 62, "problems": 0})
        for t in (text, raw):
            self.assertNotRegex(t, r"(?<![0-9a-f])91[0-9]{2}(?![0-9a-f])")  # seed の値を公開の文書に書かない
            self.assertNotIn("\r", t)
            self.assertNotIn("は変わらない", t)


if __name__ == "__main__":
    unittest.main()
