"""v0.249（docs/exp-all-basic-only-v0.249.md）: 学習装置で選べるのは基本エネルギーカードだけ（レインボーエネルギーは入らない）。

学習装置の文面は「あなたの対戦ポケモンについている「基本エネルギーカード」を1枚選んでよい」。場についているレインボーエネルギーは、場で基本タイプのエネルギーを供給していても、
カード分類は特殊エネルギーなので選べるものに入れない（v0.199 のエナジーコントロールと同じ読み。カード文面とカード分類に基づく実装解釈で、当時の直接裁定は未確認）。v0.248 までは
選べるが選ぶと止める（RB3）カードとして入れていた。

- レインボーエネルギーだけなら、学習装置が 1 枚でも 2 枚でも、順番・つけ替えの決定を出さずにきぜつの処理に進む（学習装置はついたまま、レインボーエネルギーはトラッシュ）
- 基本エネルギーカードと混ざっていれば、基本エネルギーカードだけを選べるものにする。学習装置 2 枚で最後の基本エネルギーカードを移したら、残りの学習装置の決定は出さない
- 単独のきぜつと C18・W24・S37 の同時のきぜつで、直接のコマンド・先読みの 3 つの方式・候補 API が同じ候補・移動・きぜつ・サイドになる。複数の学習装置の盤面 1 件で、決定の途中で
  保存して再開しても同じになる
- 学習装置の LB1・CB1 の判定と、ほかのカードの RB3 は今までどおり（``KeptStopsTest``。CB1 は不変条件を満たす盤面を作れないので確かめない）
"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, ResolveDecision, UseAttack, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine import legal_actions as L
from kyuura_engine.decisions import EXP_ALL_ENERGY, EXP_ALL_ORDER, PRIZE_FIRST
from kyuura_engine.engine import apply_command_with, check_invariants
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.snapshot import dumps_snapshot, loads_snapshot, restore_snapshot, save_snapshot
from tests import helpers as TH
from tests.helpers import (
    DARK_WARTORTLE, FIGHTING, FIRE, H, MACHAMP, MACHOKE, MACHOP, PONYTA, RAINBOW_ENERGY, RATTATA, ROCKET_SQUIRTLE, ROCKETS_MOLTRES, WATER, build_test_state,
    with_coin_results,
)
from tests.test_neo_trainer_components_v0_80 import audited, new_events, rejects
from tests.test_shining_gentle_v0_83 import board as board83, mon as mon83

HITMONCHAN, EXP_ALL, RAIKOU = "PMCG1-058", "neo4-109", "PF3-004"
TURN = 7  # プレイヤー 0 の番
RB = RAINBOW_ENERGY
EXP_KINDS = (EXP_ALL_ORDER, EXP_ALL_ENERGY)


def board(kind, *, holders=2, energy=(FIGHTING,), prizes=6):
    """プレイヤー 1 のバトル場のポケモン（エネルギー ``energy``。ついている順）が、プレイヤー 0 のワザできぜつする盤面（tests/test_multi_exp_all_v0_248.py の ``board`` と同じ）。
    プレイヤー 1 のベンチはワンリキーとコラッタで、学習装置は ``holders`` 匹（1 ならワンリキーだけ）。

    - ``single``: エビワラーの［ジャブ］20 でワンリキー（ダメージ 40）だけがきぜつする
    - ``counterattack``（C18）: エビワラー（ダメージ 60）のワザでカイリキー（ダメージ 80）がきぜつし、「はんげき」10 でエビワラーもきぜつする
    - ``fire_wall``（W24）・``shell``（S37）: ポニータの［ほのおのしっぽ］30 で、前の番に効果を受けたポケモンがきぜつし、返すダメージでポニータもきぜつする"""
    energy = list(energy)
    bench = [{"card": MACHOP, "trainers": [(EXP_ALL, None)]}, {"card": RATTATA, "trainers": [(EXP_ALL, None)] if holders > 1 else []}]
    if kind in ("single", "counterattack"):
        attacker = {"card": HITMONCHAN, "energy": [FIGHTING] * 3, "damage": 60 if kind == "counterattack" else 0}
        if kind == "single":
            defender = {"card": MACHOP, "damage": 40, "energy": energy}
        else:
            defender = {"card": MACHAMP, "evolved_from": [MACHOP, MACHOKE], "damage": 80, "energy": energy}
        state = build_test_state([
            {"active": attacker, "bench": [RATTATA], "deck": [WATER] * 10, "prizes": prizes},
            {"active": defender, "bench": bench, "deck": [WATER] * 10, "prizes": 6},
        ], current_player=0, turn_number=TURN)
        return with_coin_results(state, *([H] * 6)), UseAttack(0, 0)
    ponyta = {"card": PONYTA, "energy": [FIRE, FIRE]}
    if kind == "fire_wall":
        attacker, defender = {**ponyta, "damage": 30}, {"card": ROCKETS_MOLTRES, "damage": 30, "retaliation": TURN - 1, "energy": energy}
    else:
        attacker, defender = ponyta, {"card": DARK_WARTORTLE, "evolved_from": ROCKET_SQUIRTLE, "damage": 30, "retaliation_received": TURN - 1, "energy": energy}
    state = build_test_state([{"active": attacker, "bench": [RATTATA], "prizes": prizes}, {"active": defender, "bench": bench, "prizes": 6}], turn_number=TURN)
    return state, UseAttack(0, 1)


def legend_board(energy):
    """単独のきぜつ（エビワラーの［ジャブ］）で、きぜつする対戦ポケモンをライコウ（PF3-004。［でんせつのからだ］でバトル場にいるかぎり「トレーナーカード」の効果を受けない。
    残りHP 10）にした盤面。プレイヤー 1 のベンチのワンリキーに学習装置。"""
    attacker = {"card": HITMONCHAN, "energy": [FIGHTING] * 3}
    bench = [{"card": MACHOP, "trainers": [(EXP_ALL, None)]}, RATTATA]
    state = build_test_state([
        {"active": attacker, "bench": [RATTATA], "deck": [WATER] * 10, "prizes": 6},
        {"active": {"card": RAIKOU, "energy": list(energy)}, "bench": bench, "deck": [WATER] * 10, "prizes": 6},
    ], current_player=0, turn_number=TURN)
    raikou = state.players[1].active
    raikou.damage = state.card_def(raikou.card).hp - 10
    return with_coin_results(state, *([H] * 6)), UseAttack(0, 0)

KINDS = ("single", "counterattack", "fire_wall", "shell")
# (学習装置の数, エネルギー（ついている順）, 学習装置の答え（("order", ベンチの位置)・"move"（最初の選択肢）・"decline"）, 出る決定の種類)
CASES = {
    "rainbow_only_one": (1, (RB,), [], []),
    "rainbow_only_two": (2, (RB,), [], []),
    "rainbow_rainbow_two": (2, (RB, RB), [], []),
    "mixed_one_move": (1, (RB, FIGHTING), ["move"], [EXP_ALL_ENERGY]),
    "mixed_one_decline": (1, (FIGHTING, RB), ["decline"], [EXP_ALL_ENERGY]),
    "two_last_basic": (2, (FIGHTING, RB), [("order", 0), "move"], [EXP_ALL_ORDER, EXP_ALL_ENERGY]),
    "two_last_basic_second_first": (2, (RB, FIGHTING), [("order", 1), "move"], [EXP_ALL_ORDER, EXP_ALL_ENERGY]),
    "two_decline_then_last_basic": (2, (RB, FIGHTING), [("order", 1), "decline", "move"], [EXP_ALL_ORDER, EXP_ALL_ENERGY, EXP_ALL_ENERGY]),
    "two_separate_with_rainbow": (2, (FIGHTING, RB, FIGHTING), [("order", 0), "move", "move"], [EXP_ALL_ORDER, EXP_ALL_ENERGY, EXP_ALL_ENERGY]),
}


def setup(kind, case, **kw):
    holders, energy, _, _ = CASES[case]
    return board(kind, holders=holders, energy=energy, **kw)


def answer_for(state, d, policy):
    """決定 ``d`` への答え（学習装置の決定は ``policy`` の先頭を使う。ほかは最初の選択肢）。"""
    if d.kind == EXP_ALL_ORDER:
        step = policy.pop(0)
        return (state.players[1].bench[step[1]].pokemon_id,)
    if d.kind == EXP_ALL_ENERGY:
        return (d.options[0],) if policy.pop(0) == "move" else ()
    return (d.options[0],)


def play(state, command, case, *, mode=None, restore_at=()):
    """宣言と決定に答える。``restore_at`` の位置（答えた決定の数）の決定は、状態スナップショットに保存して復元した状態で答える。
    (最後の状態, 答えた決定の (種類, プレイヤー, 選べるもの, 答え, 不変条件の問題)) を返す。"""
    policy = list(CASES[case][2])
    options = {} if mode is None else {"preflight": mode}
    state = apply_command_with(state, command, **options)
    answered = []
    while state.decision is not None and state.result is None:
        if len(answered) in restore_at:
            report = restore_snapshot(loads_snapshot(dumps_snapshot(save_snapshot(state))))
            assert report.status == "restored", report.status
            state = report.state
        d = state.decision
        answer = answer_for(state, d, policy)
        answered.append((d.kind, d.player, tuple(d.options), answer, tuple(check_invariants(state))))
        state = apply_command_with(state, ResolveDecision(d.player, d.id, answer), **options)
    assert not policy, policy
    return state, answered


def option_value(option):
    """候補 API の入力の選択肢の値（カードは ``card``、ポケモンは ``value``）。"""
    return option["card"] if "card" in option else option.get("value")


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


class BasicOnlyTest(unittest.TestCase):
    def check(self, before, after, answered, kind, case):
        holders_count, _, _, kinds = CASES[case]
        active = before.players[1].active
        energy = list(active.energy)
        rainbow = [u for u in energy if before.card_def(u).id == RB]
        basics = [u for u in energy if before.card_def(u).id == FIGHTING]
        holders = [p.pokemon_id for p in before.players[1].bench[:holders_count]]
        exp = [a for a in answered if a[0] in EXP_KINDS]
        self.assertEqual([a[0] for a in exp], kinds)
        self.assertTrue(all(a[4] == () for a in answered))  # 不変条件の問題がない
        moved_so_far = []
        for a in exp:
            if a[0] == EXP_ALL_ORDER:
                self.assertEqual((a[1], a[2]), (1, tuple(holders)))
                continue
            # 選べるのは、まだ移していない基本エネルギーカード（ついている順）だけ。レインボーエネルギーは入らない
            self.assertEqual(a[2], tuple(u for u in basics if u not in moved_so_far))
            self.assertFalse(set(a[2]) & set(rainbow))
            moved_so_far += list(a[3])
        moved = new_events(before, after, "tool_move_energy")
        declined = new_events(before, after, "exp_all_declined")
        self.assertEqual([e["energy"] for e in moved], moved_so_far)
        self.assertEqual(len(declined), sum(1 for a in exp if a[0] == EXP_ALL_ENERGY and not a[3]))
        receivers = {e["pokemon_id"]: e["energy"] for e in moved}
        for pid in [p.pokemon_id for p in before.players[1].bench]:
            found = after.find_pokemon(pid)
            self.assertIsNotNone(found)
            tools = [after.card_def(t.card).id for t in found[1].trainers]
            had_tool = pid in holders
            if pid in receivers:
                self.assertEqual((list(found[1].energy), tools), ([receivers[pid]], []))
            else:
                self.assertEqual((list(found[1].energy), tools), ([], [EXP_ALL] if had_tool else []))
        discard = list(after.players[1].discard)
        self.assertTrue(all(u in discard for u in rainbow))  # レインボーエネルギーはきぜつしたポケモンといっしょにトラッシュ
        self.assertEqual(sorted(u for u in basics if u in discard), sorted(u for u in basics if u not in moved_so_far))
        knocked = new_events(before, after, "knock_out")
        if kind == "single":
            self.assertEqual([e["player"] for e in knocked], [1])
        else:
            self.assertEqual(([e["player"] for e in knocked], all(e.get("simultaneous") for e in knocked)), ([1, 0], True))
            self.assertIn((PRIZE_FIRST, 0), [(a[0], a[1]) for a in answered])
        audited(self, after)

    def test_options_moves_knockouts_and_prizes(self):
        """どの盤面も、基本エネルギーカードだけを選べるものにして、答えのあときぜつの処理に進み、サイドを取って相手の番になる（同時のきぜつは双方がサイドを取る）。"""
        for kind in KINDS:
            for case in CASES:
                with self.subTest(kind=kind, case=case):
                    state, command = setup(kind, case)
                    after, answered = play(state, command, case)
                    self.check(state, after, answered, kind, case)
                    self.assertIsNone(after.result)
                    self.assertEqual((after.phase, after.current_player), (Phase.MAIN, 1))
                    self.assertEqual([len(p.prizes) for p in after.players], [5, 6] if kind == "single" else [5, 5])

    def test_last_prize_ends_the_game(self):
        """番のプレイヤーのサイドが残り 1 枚なら、学習装置の答え（あるいは決定なし）のあとサイドを取って勝つ。"""
        for kind in KINDS:
            for case in ("rainbow_only_two", "two_last_basic", "two_decline_then_last_basic"):
                with self.subTest(kind=kind, case=case):
                    state, command = setup(kind, case, prizes=1)
                    after, answered = play(state, command, case)
                    self.check(state, after, answered, kind, case)
                    if kind == "single":
                        self.assertEqual((after.result.outcome, after.result.winner, after.phase), ("win", 0, Phase.GAME_OVER))
                    else:
                        self.assertIsNotNone(after.result)

    def test_save_and_restore_between_answers(self):
        """複数の学習装置の代表の盤面（C18・基本エネルギーカード 2 枚とレインボーエネルギー）で、順番の決定・1 つ目と 2 つ目の学習装置の決定で保存して再開しても、同じ最後の状態・
        乱数・ログになる。"""
        direct = fingerprint(play(*setup("counterattack", "two_separate_with_rainbow"), "two_separate_with_rainbow")[0])
        for restore_at in ((0,), (1,), (2,), (0, 1, 2)):
            with self.subTest(restore_at=restore_at):
                restored = play(*setup("counterattack", "two_separate_with_rainbow"), "two_separate_with_rainbow", restore_at=restore_at)[0]
                self.assertEqual(fingerprint(restored), direct)


class KeptStopsTest(unittest.TestCase):
    """学習装置の LB1 と、ほかのカードの RB3 は今までどおり。学習装置の LB1 の選ぶと止めるカードにも、レインボーエネルギーは入らない。

    学習装置の CB1（つけ替える先がクリスタルビームの効果を受けている）の判定（``kernel.exp_all_unresolved``）も変えていないが、その効果はバトル場のポケモンにだけ残り、学習装置を
    つけたポケモンはいつもベンチにいるので、不変条件を満たす盤面を作れない（ベンチのポケモンに持続する効果が残っているのは不変条件の問題）。ここでは確かめない。"""

    def check_choice_stop(self, state, command, code):
        declared = apply_command_with(state, command)
        d = declared.decision
        basics = tuple(u for u in state.players[1].active.energy if state.card_def(u).id == FIGHTING)
        self.assertEqual((d.kind, tuple(d.options), d.context_value("unresolved_code")), (EXP_ALL_ENERGY, basics, code))
        self.assertEqual(tuple(d.context_value("unresolved_choices")), basics)  # レインボーエネルギーは選べるもの・選ぶと止めるカードに入らない
        self.assertEqual(check_invariants(declared), [])
        self.assertEqual(rejects(self, declared, ResolveDecision(1, d.id, (basics[0],)), code).code, code)
        after = apply_command_with(declared, ResolveDecision(1, d.id, ()))  # 見送りはいつも答えになる
        self.assertEqual(len(new_events(declared, after, "exp_all_declined")), 1)
        self.assertEqual([e["player"] for e in new_events(declared, after, "knock_out")], [1])

    def test_legend_body_on_the_active_is_lb1(self):
        for energy in ((FIGHTING,), (FIGHTING, RB), (RB, FIGHTING)):
            with self.subTest(energy=energy):
                state, command = legend_board(energy)
                self.check_choice_stop(state, command, E.LEGEND_BODY_TARGET_CODE)

    def test_rainbow_only_with_lb1_offers_nothing(self):
        """レインボーエネルギーだけなら、LB1 の盤面でも学習装置の決定を出さず（選べるものがない）、きぜつの処理に進む。"""
        state, command = legend_board((RB,))
        after = apply_command_with(state, command)
        while after.decision is not None and after.result is None:
            d = after.decision
            self.assertNotIn(d.kind, EXP_KINDS)
            after = apply_command_with(after, ResolveDecision(d.player, d.id, (d.options[0],)))
        self.assertEqual([e["player"] for e in new_events(state, after, "knock_out")], [1])
        self.assertEqual(new_events(state, after, "exp_all_declined") + new_events(state, after, "tool_move_energy"), [])

    def test_rb3_of_other_cards(self):
        """ほかのカードの RB3（v0.88 の盤面: ミュウ（SI）の［レインボーウェーブ］・ホウオウ（PF3）の［レインボーバーン］の基本エネルギーカードの色）は止めるまま。"""
        mew = board83(mon83(TH.MEW_SI, (TH.RAINBOW_ENERGY,)), opponent=mon83(TH.CHARMANDER))
        self.assertEqual(rejects(self, mew, UseAttack(0, 0), E.RAINBOW_BASIC_CODE).code, E.RAINBOW_BASIC_CODE)
        ho_oh = board83(mon83(TH.HO_OH_PF3, (TH.WATER, TH.FIGHTING, TH.LIGHTNING, TH.RAINBOW_ENERGY)), opponent=mon83(TH.CHANSEY))
        self.assertEqual(rejects(self, ho_oh, UseAttack(0, 0), E.RAINBOW_BASIC_CODE).code, E.RAINBOW_BASIC_CODE)


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree_with_direct_command(self):
        for kind in KINDS:
            for case in CASES:
                with self.subTest(kind=kind, case=case):
                    direct = fingerprint(play(*setup(kind, case), case)[0])
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(fingerprint(play(*setup(kind, case), case, mode=mode)[0]), direct, mode)

    def test_candidate_api(self):
        """候補 API: 学習装置の決定の入力の選択肢は基本エネルギーカードだけ（決定の選べるものと同じ）。宣言と決定の check が受理し、直接のコマンドと同じ状態・乱数・ログになる。"""
        for kind in KINDS:
            for case in CASES:
                with self.subTest(kind=kind, case=case):
                    policy = list(CASES[case][2])
                    state, command = setup(kind, case)
                    host = L.ActionHost.from_state(state)
                    s = host.session(command.player)
                    r = s.candidates()
                    c = next(x for x in r["candidates"] if x["kind"] == L.KIND_USE_ATTACK)
                    opt = next(o for o in s.inputs(r["game"], r["revision"], c["id"])["stages"][0]["options"] if o.get("attack_index") == command.attack_index)
                    self.assertEqual(s.submit(r["game"], r["revision"], c["id"], [opt["id"]]).outcome, "accepted")
                    seen = []
                    while host.game.state.decision is not None and host.game.state.result is None:
                        current = host.game.state
                        d = current.decision
                        sd = host.session(d.player)
                        r3 = sd.candidates()
                        c3 = next(x for x in r3["candidates"] if x["kind"] in (L.KIND_ANSWER_DECISION, L.KIND_TAKE_PRIZE, L.KIND_PROMOTE_ACTIVE))
                        options = sd.inputs(r3["game"], r3["revision"], c3["id"])["stages"][0]["options"]
                        answer = answer_for(current, d, policy)
                        if d.kind in EXP_KINDS:
                            seen.append(d.kind)
                            self.assertEqual(tuple(option_value(o) for o in options), tuple(d.options))
                            if d.kind == EXP_ALL_ENERGY:
                                self.assertTrue(all(o["card_id"] == FIGHTING for o in options))
                        ids = [next(o["id"] for o in options if option_value(o) == v) for v in answer] if d.kind in EXP_KINDS else [options[0]["id"]]
                        self.assertTrue(sd.check(r3["game"], r3["revision"], c3["id"], ids)["valid"])
                        self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], ids).outcome, "accepted")
                    self.assertEqual(seen, CASES[case][3])
                    self.assertEqual(fingerprint(host.game.state), fingerprint(play(*setup(kind, case), case)[0]))


if __name__ == "__main__":
    unittest.main()
