"""v0.248（docs/multi-exp-all-v0.248.md）: 同じ対戦ポケモンのきぜつに、同じ持ち主の学習装置だけが 2 つ以上候補になる場面を止めない。

持ち主（番でないプレイヤー）が次に処理する学習装置を選び（``EXP_ALL_ORDER``）、その学習装置で v0.247 と同じく基本エネルギーカードを 1 枚移すか見送る（``EXP_ALL_ENERGY``）。
同じ学習装置を二度処理せず、移したカードは次の選べるものに入らない。エネルギーカードがなくなったら残りの学習装置の決定は出さない。すべて答えたあと、既存のきぜつの処理に進む:
単独のきぜつと、C18・W24・S37 の同時のきぜつ（サイドの順番・双方のサイド・``judge.decide`` の勝ち負けか、双方がバトル場に出す）で同じ処理を使う。順番を持ち主が選ぶのは
プレイ用エンジンの実装解釈で、当時の公式の裁定ではない。別の種類のきぜつの判定の効果（きあいのハチマキなど）・答えていない選択・先読みの上限・v0.13 の約束の経路で止めるのと、
学習装置で選ぶと止めるカード（レインボーエネルギー。RB3）は今までどおり。
"""

from __future__ import annotations

import dataclasses
import unittest

from kyuura_engine import Phase, ResolveDecision, StartSuddenDeath, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine import legal_actions as L
from kyuura_engine.decisions import EXP_ALL_ENERGY, EXP_ALL_ORDER, PRIZE_FIRST
from kyuura_engine.engine import apply_command_with, check_invariants
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.snapshot import dumps_snapshot, loads_snapshot, restore_snapshot, save_snapshot
from tests.helpers import (
    DARK_WARTORTLE, FIGHTING, FIRE, H, MACHAMP, MACHOKE, MACHOP, PONYTA, RAINBOW_ENERGY, RATTATA, ROCKET_SQUIRTLE, ROCKETS_MOLTRES, WATER, build_test_state,
    with_coin_results, with_focus_band_on_active,
)
from tests.test_neo_trainer_components_v0_80 import audited, new_events, rejects
from tests.test_sudden_death_v0_134 import with_decklists

C18, W24, G40 = "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT", "UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT", "UNRESOLVED_KO_PREVENTION_ORDER"
HITMONCHAN, EXP_ALL = "PMCG1-058", "neo4-109"
TURN = 7  # プレイヤー 0 の番
P = "ALL_PRIZES_TAKEN"
SUDDEN = ("sudden_death", None)
CONTINUE = (None, None)
HOLDERS = [{"card": MACHOP, "trainers": [(EXP_ALL, None)]}, {"card": RATTATA, "trainers": [(EXP_ALL, None)]}]


def board(kind, *, prizes=6, opponent_prizes=6, energy=(FIGHTING,)):
    """プレイヤー 1 のバトル場のポケモン（エネルギー ``energy``）が、プレイヤー 0 のワザできぜつする盤面。プレイヤー 1 のベンチのワンリキーとコラッタに学習装置。

    - ``single``: エビワラーの［ジャブ］20 でワンリキー（ダメージ 40）だけがきぜつする（単独のきぜつ）
    - ``counterattack``（C18）: エビワラー（ダメージ 60）のワザでカイリキー（ダメージ 80）がきぜつし、「はんげき」10 でエビワラーもきぜつする
    - ``fire_wall``（W24）・``shell``（S37）: ポニータの［ほのおのしっぽ］30 で、前の番に効果を受けたポケモンがきぜつし、返すダメージでポニータもきぜつする"""
    energy = list(energy)
    if kind in ("single", "counterattack"):
        attacker = {"card": HITMONCHAN, "energy": [FIGHTING] * 3, "damage": 60 if kind == "counterattack" else 0}
        if kind == "single":
            defender = {"card": MACHOP, "damage": 40, "energy": energy}
        else:
            defender = {"card": MACHAMP, "evolved_from": [MACHOP, MACHOKE], "damage": 80, "energy": energy}
        state = build_test_state([
            {"active": attacker, "bench": [RATTATA], "deck": [WATER] * 10, "prizes": prizes},
            {"active": defender, "bench": HOLDERS, "deck": [WATER] * 10, "prizes": opponent_prizes},
        ], current_player=0, turn_number=TURN)
        return with_coin_results(state, *([H] * 6)), UseAttack(0, 0)
    ponyta = {"card": PONYTA, "energy": [FIRE, FIRE]}
    if kind == "fire_wall":
        attacker, defender = {**ponyta, "damage": 30}, {"card": ROCKETS_MOLTRES, "damage": 30, "retaliation": TURN - 1, "energy": energy}
    else:
        attacker, defender = ponyta, {"card": DARK_WARTORTLE, "evolved_from": ROCKET_SQUIRTLE, "damage": 30, "retaliation_received": TURN - 1, "energy": energy}
    state = build_test_state([{"active": attacker, "bench": [RATTATA], "prizes": prizes}, {"active": defender, "bench": HOLDERS, "prizes": opponent_prizes}],
                             turn_number=TURN)
    return state, UseAttack(0, 1)


DOUBLE = {"counterattack": C18, "fire_wall": W24, "shell": W24}
KINDS = ("single", *DOUBLE)
SHAPES = {"continue": ({}, CONTINUE, []), "attacker_wins": ({"prizes": 1}, ("win", 0), [(0, P)]), "holder_wins": ({"opponent_prizes": 1}, ("win", 1), [(1, P)]),
          "both_last_prize": ({"prizes": 1, "opponent_prizes": 1}, SUDDEN, [(0, P), (1, P)])}
# 答えの形: (エネルギーカードの枚数, 先に処理する学習装置（ベンチの位置）, 学習装置ごとの答え, 移ったカードの行き先（ベンチの位置。答えのカードの順）)
PATTERNS = {
    "share_one": (1, 0, ["move"], [0]),  # 1 枚を取り合う: 先の学習装置が移すと、あとの学習装置の決定は出ない
    "share_one_second_first": (1, 1, ["move"], [1]),
    "separate": (2, 0, ["move", "move"], [0, 1]),  # 2 枚を別々に移す（あとの決定の選べるものに移したカードはない）
    "decline_first": (1, 0, ["decline", "move"], [1]),  # 最初の学習装置を見送り、次の学習装置で移す
    "decline_all": (2, 1, ["decline", "decline"], []),
}


def setup(kind, pattern, **kw):
    count = PATTERNS[pattern][0]
    return board(kind, energy=(FIGHTING,) * count, **kw)


def play(state, command, pattern, *, mode=None, restore_at=()):
    """宣言と決定に答える（学習装置の順番は ``pattern`` の先の学習装置、学習装置の決定は ``pattern`` の答え、ほかは最初の選択肢）。``restore_at`` の位置（答えた決定の数）の決定は、
    状態スナップショットに保存して復元した状態で答える。(最後の状態, 答えた決定の (種類, プレイヤー, 選べるもの, 答え)) を返す。"""
    _, first, answers, _ = PATTERNS[pattern]
    answers = list(answers)
    options = {} if mode is None else {"preflight": mode}
    holders = [p.pokemon_id for p in state.players[1].bench]
    state = apply_command_with(state, command, **options)
    answered = []
    while state.decision is not None and state.result is None:
        if len(answered) in restore_at:
            report = restore_snapshot(loads_snapshot(dumps_snapshot(save_snapshot(state))))
            assert report.status == "restored", report.status
            state = report.state
        d = state.decision
        if d.kind == EXP_ALL_ORDER:
            answer = (holders[first],)
        elif d.kind == EXP_ALL_ENERGY:
            answer = (d.options[0],) if answers.pop(0) == "move" else ()
        else:
            answer = (d.options[0],)
        answered.append((d.kind, d.player, tuple(d.options), answer))
        state = apply_command_with(state, ResolveDecision(d.player, d.id, answer), **options)
    return state, answered


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


class MultiExpAllTest(unittest.TestCase):
    def check(self, before, after, answered, kind, pattern):
        count, first, answers, receivers = PATTERNS[pattern]
        holders = [p.pokemon_id for p in before.players[1].bench]
        energy = list(before.players[1].active.energy)
        exp = [a for a in answered if a[0] in (EXP_ALL_ORDER, EXP_ALL_ENERGY)]
        # 順番（2 つのとき）→ 答えた学習装置ごとの決定。1 つ残れば順番を聞かない。移したカードは次の選べるものにない
        self.assertEqual([a[0] for a in exp], [EXP_ALL_ORDER] + [EXP_ALL_ENERGY] * len(answers))
        self.assertEqual((exp[0][1], exp[0][2]), (1, tuple(holders)))
        moved_cards = [a[3][0] for a in exp[1:] if a[3]]
        for a in exp[1:]:
            self.assertEqual(a[2], tuple(u for u in energy if u not in moved_cards[:sum(1 for b in exp[1:exp.index(a)] if b[3])]))
        moved = new_events(before, after, "tool_move_energy")
        declined = new_events(before, after, "exp_all_declined")
        self.assertEqual([e["pokemon_id"] for e in moved], [holders[i] for i in receivers])
        self.assertEqual(len(declined), answers.count("decline"))
        self.assertEqual(len({e["pokemon_id"] for e in moved + declined}), len(moved) + len(declined))  # 同じ学習装置を二度処理しない
        for index, pid in enumerate(holders):
            found = after.find_pokemon(pid)
            if found is None:
                continue  # 対戦が終わった・バトル場に出したポケモンも場にいる。いなければ確かめない（今の盤面では起こらない）
            tools = [after.card_def(t.card).id for t in found[1].trainers]
            got = list(found[1].energy)
            if index in receivers:
                self.assertEqual((got, tools), ([energy[receivers.index(index)]], []))
            else:
                self.assertEqual((got, tools), ([], [EXP_ALL]))
        discard = list(after.players[1].discard)
        self.assertEqual(sorted(u for u in energy if u in discard), sorted(u for u in energy if u not in moved_cards))
        self.assertEqual(sum(1 for u in discard if after.card_def(u).id == EXP_ALL), len(receivers))
        knocked = new_events(before, after, "knock_out")
        if kind == "single":
            self.assertEqual([e["player"] for e in knocked], [1])
        else:
            self.assertEqual(([e["player"] for e in knocked], all(e.get("simultaneous") for e in knocked)), ([1, 0], True))
            self.assertIn((PRIZE_FIRST, 0), [(a[0], a[1]) for a in answered])
        audited(self, after)

    def test_patterns_and_outcomes(self):
        """単独のきぜつと C18・W24・S37 の同時のきぜつで、どの答えの形もすべての学習装置の答えのあときぜつの処理に進み、勝ち負けの表どおりに終わるか、決まらなければバトル場に出して
        相手の番になる（同時のきぜつは双方がサイドを取る）。"""
        for kind in KINDS:
            shapes = {k: v for k, v in SHAPES.items() if kind != "single" or k in ("continue", "attacker_wins")}
            for shape, (kw, outcome, conditions) in shapes.items():
                if kind == "single" and shape == "attacker_wins":
                    outcome, conditions = ("win", 0), [(0, P)]
                for pattern in PATTERNS:
                    with self.subTest(kind=kind, shape=shape, pattern=pattern):
                        state, command = setup(kind, pattern, **kw)
                        after, answered = play(state, command, pattern)
                        self.check(state, after, answered, kind, pattern)
                        prizes = [len(p.prizes) for p in after.players]
                        if outcome == CONTINUE:
                            self.assertIsNone(after.result)
                            self.assertEqual((after.phase, after.current_player), (Phase.MAIN, 1))
                            self.assertEqual(prizes, [5, 6] if kind == "single" else [5, 5])
                        else:
                            self.assertEqual((after.result.outcome, after.result.winner), outcome)
                            self.assertEqual(sorted(after.result.conditions), sorted(conditions))
                            self.assertEqual(after.phase, Phase.SUDDEN_DEATH if outcome == SUDDEN else Phase.GAME_OVER)

    def test_sudden_death_starts_one_prize_extension(self):
        for pattern in ("separate", "decline_first"):
            with self.subTest(pattern=pattern):
                state, command = setup("fire_wall", pattern, prizes=1, opponent_prizes=1)
                after, _ = play(with_decklists(state), command, pattern)
                new = apply_command(after, StartSuddenDeath())
                self.assertEqual((new.segment_index, new.initial_prize_count), (1, 1))
                self.assertEqual(new.log[0]["kind"], "sudden_death_started")

    def test_save_and_restore_between_answers(self):
        """順番の決定と 2 つ目の学習装置の決定で、状態スナップショットに保存して復元した状態から答えても、同じ最後の状態・乱数・ログになる。"""
        for kind in KINDS:
            for pattern in ("separate", "decline_first", "decline_all"):
                with self.subTest(kind=kind, pattern=pattern):
                    direct = fingerprint(play(*setup(kind, pattern), pattern)[0])
                    restored = fingerprint(play(*setup(kind, pattern), pattern, restore_at=(0, 2))[0])
                    self.assertEqual(restored, direct)


class KeptStopsTest(unittest.TestCase):
    def test_focus_band_with_exp_all(self):
        """別の種類の効果（きあいのハチマキ。きぜつする対戦ポケモンに）が学習装置といっしょに候補なら、同時のきぜつは C18・W24・S37、単独のきぜつは G40 のまま。"""
        for kind in KINDS:
            for kw in ({}, {"prizes": 1, "opponent_prizes": 1}):
                with self.subTest(kind=kind, **kw):
                    state, command = setup(kind, "separate", **kw)
                    rejects(self, with_focus_band_on_active(state), command, DOUBLE.get(kind, G40))

    def test_rainbow_energy_option(self):
        """きぜつするポケモンのエネルギーがレインボーエネルギーだけなら、順番のあとの学習装置の決定でそれを選ぶと今までどおり止め（RB3）、どちらも見送れば同時のきぜつに進む。"""
        state, command = board("counterattack", energy=(RAINBOW_ENERGY,))
        declared = apply_command(state, command)
        d = declared.decision
        self.assertEqual(d.kind, EXP_ALL_ORDER)
        chosen = apply_command(declared, ResolveDecision(d.player, d.id, (d.options[0],)))
        e = chosen.decision
        self.assertEqual((e.kind, e.context_value("unresolved_code")), (EXP_ALL_ENERGY, E.RAINBOW_BASIC_CODE))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(chosen, ResolveDecision(e.player, e.id, (e.options[0],)))
        self.assertEqual(caught.exception.code, E.RAINBOW_BASIC_CODE)
        after, _ = play(state, command, "decline_all")
        self.assertEqual(len(new_events(state, after, "exp_all_declined")), 2)
        self.assertTrue(all(x.get("simultaneous") for x in new_events(state, after, "knock_out")))

    def test_integrity_of_order_decision(self):
        """順番の決定の選べるものが学習装置をつけた別の場のポケモン 2 匹以上でなければ、不変条件が問題にする。"""
        state, command = setup("counterattack", "separate")
        declared = apply_command(state, command)
        self.assertEqual(check_invariants(declared), [])
        for options in ((declared.decision.options[0],), (declared.decision.options[0], declared.players[1].active.pokemon_id)):
            with self.subTest(options=options):
                broken = declared.clone()
                broken.decision = dataclasses.replace(broken.decision, options=options)
                self.assertTrue(any("学習装置の順番の決定の選べるもの" in p for p in check_invariants(broken)))


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree_with_direct_command(self):
        for kind in KINDS:
            for pattern in PATTERNS:
                with self.subTest(kind=kind, pattern=pattern):
                    direct = fingerprint(play(*setup(kind, pattern), pattern)[0])
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(fingerprint(play(*setup(kind, pattern), pattern, mode=mode)[0]), direct, mode)

    def test_candidate_api(self):
        """候補 API: 宣言と決定（学習装置の順番・学習装置・サイドの順番・サイド・バトル場に出す）の check が受理し、直接のコマンドと同じ状態・乱数・ログになる。"""
        for kind in KINDS:
            for pattern in PATTERNS:
                with self.subTest(kind=kind, pattern=pattern):
                    _, first, answers, _ = PATTERNS[pattern]
                    answers = list(answers)
                    state, command = setup(kind, pattern)
                    holders = [p.pokemon_id for p in state.players[1].bench]
                    host = L.ActionHost.from_state(state)
                    s = host.session(command.player)
                    r = s.candidates()
                    c = next(x for x in r["candidates"] if x["kind"] == L.KIND_USE_ATTACK)
                    opt = next(o for o in s.inputs(r["game"], r["revision"], c["id"])["stages"][0]["options"] if o.get("attack_index") == command.attack_index)
                    self.assertEqual(s.submit(r["game"], r["revision"], c["id"], [opt["id"]]).outcome, "accepted")
                    while host.game.state.decision is not None and host.game.state.result is None:
                        d = host.game.state.decision
                        sd = host.session(d.player)
                        r3 = sd.candidates()
                        c3 = next(x for x in r3["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
                        options = sd.inputs(r3["game"], r3["revision"], c3["id"])["stages"][0]["options"]
                        if d.kind == EXP_ALL_ORDER:
                            ids = [next(o["id"] for o in options if o.get("value") == holders[first])]
                        elif d.kind == EXP_ALL_ENERGY:
                            ids = [options[0]["id"]] if answers.pop(0) == "move" else []
                        else:
                            ids = [options[0]["id"]]
                        self.assertTrue(sd.check(r3["game"], r3["revision"], c3["id"], ids)["valid"])
                        self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], ids).outcome, "accepted")
                    self.assertEqual(fingerprint(host.game.state), fingerprint(play(*setup(kind, pattern), pattern)[0]))


if __name__ == "__main__":
    unittest.main()
