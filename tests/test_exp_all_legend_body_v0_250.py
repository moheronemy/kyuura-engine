"""v0.250（docs/exp-all-legend-body-v0.250.md）: きぜつする対戦ポケモンが［でんせつのからだ］なら、学習装置の決定を出さない。

［でんせつのからだ］は、バトル場にいるかぎり「トレーナーカード」（「スタジアムカード」以外）の効果を受けない。学習装置は、きぜつの処理の前にバトル場のポケモンから基本エネルギーカードを
移す効果なので、力がはたらいていれば移動を受けず、学習装置の決定（学習装置が 2 枚以上なら順番の決定も）を出さずにきぜつの処理に進むと読む（カード文面に基づく実装解釈。当時の直接
裁定は未確認）。v0.117〜v0.249 は決定を出し、移すを選ぶと LB1（UNRESOLVED_LEGEND_BODY_TRAINER_TARGET）で止めた。

- 力がはたらく（ライコウ PF3-004 がバトル場）: 学習装置 1 枚・2 枚とも決定を出さない。学習装置はついたまま、エネルギーカードはライコウといっしょにトラッシュ。サイドを取って相手の番
- 力がはたらかない（相手のベンチのベトベトンの［かがくへんかガス］）: 今までどおり基本エネルギーカードを移すか見送るかを選べる（学習装置 2 枚なら順番も選ぶ）
- 直接のコマンド・先読みの 3 つの方式・候補 API が同じ候補・移動・きぜつ・サイドになる。学習装置 2 枚の盤面で、決定の途中で保存して再開しても同じになる
- v0.249 までに作った状態の写し（pickle）が待つ、［でんせつのからだ］の対戦ポケモンの学習装置の決定（選ぶと LB1 で止める印つき）・順番の決定は、読み込んで続けられる。
  見送るで進み、移すは状態・乱数・ログを変えずに LB1 で断る。順番の決定のあとの学習装置の決定も同じ形。止める印のない形は不変条件の問題（移す答えを通さない）
"""

from __future__ import annotations

import pickle
import unittest

from kyuura_engine import Phase, ResolveDecision, UseAttack, state_to_dict
from kyuura_engine import legal_actions as L
from kyuura_engine.decisions import EXP_ALL_ENERGY, EXP_ALL_ORDER
from kyuura_engine.effects import LEGEND_BODY_TARGET_CODE
from kyuura_engine.engine import apply_command_with, check_invariants
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from kyuura_engine.snapshot import dumps_snapshot, loads_snapshot, restore_snapshot, save_snapshot
from tests.helpers import FIGHTING, GRIMER, H, HITMONCHAN, LIGHTNING, MACHOP, MUK, RAINBOW_ENERGY, RATTATA, WATER, build_test_state, with_coin_results
from tests.test_neo_trainer_components_v0_80 import audited, new_events

EXP_ALL, RAIKOU = "neo4-109", "PF3-004"
TURN = 7  # プレイヤー 0 の番
RB = RAINBOW_ENERGY
EXP_KINDS = (EXP_ALL_ORDER, EXP_ALL_ENERGY)

# (学習装置の数, エネルギー（ついている順）, 力がはたらくか, 学習装置の答え（("order", ベンチの位置)・"move"（最初の選択肢）・"decline"）, 出る決定の種類)
CASES = {
    "on_one_basic": (1, (FIGHTING,), True, [], []),
    "on_one_mixed": (1, (LIGHTNING, RB), True, [], []),
    "on_two_basic": (2, (FIGHTING, LIGHTNING), True, [], []),
    "on_two_mixed": (2, (RB, FIGHTING, LIGHTNING), True, [], []),
    "off_one_move": (1, (FIGHTING, RB), False, ["move"], [EXP_ALL_ENERGY]),
    "off_one_decline": (1, (FIGHTING,), False, ["decline"], [EXP_ALL_ENERGY]),
    "off_two_move_move": (2, (FIGHTING, LIGHTNING), False, [("order", 1), "move", "move"], [EXP_ALL_ORDER, EXP_ALL_ENERGY, EXP_ALL_ENERGY]),
    "off_two_decline_move": (2, (FIGHTING, RB), False, [("order", 0), "decline", "move"], [EXP_ALL_ORDER, EXP_ALL_ENERGY, EXP_ALL_ENERGY]),
}


def board(case, *, prizes=6):
    """プレイヤー 0 のエビワラーの［ジャブ］20 で、プレイヤー 1 のバトル場のライコウ（残り HP 10。エネルギー ``energy``）がきぜつする盤面。プレイヤー 1 のベンチはワンリキーと
    コラッタで、学習装置は ``holders`` 匹（1 ならワンリキーだけ）。力がはたらかない盤面は、プレイヤー 0 のベンチにベトベトン（［かがくへんかガス］）を置く。"""
    holders, energy, power_on, _, _ = CASES[case]
    attacker = {"card": HITMONCHAN, "energy": [FIGHTING] * 3}
    bench = [{"card": MACHOP, "trainers": [(EXP_ALL, None)]}, {"card": RATTATA, "trainers": [(EXP_ALL, None)] if holders > 1 else []}]
    own_bench = [RATTATA] if power_on else [RATTATA, {"card": MUK, "evolved_from": [GRIMER]}]
    state = build_test_state([
        {"active": attacker, "bench": own_bench, "deck": [WATER] * 10, "prizes": prizes},
        {"active": {"card": RAIKOU, "energy": list(energy)}, "bench": bench, "deck": [WATER] * 10, "prizes": 6},
    ], current_player=0, turn_number=TURN)
    raikou = state.players[1].active
    raikou.damage = state.card_def(raikou.card).hp - 10
    return with_coin_results(state, *([H] * 6)), UseAttack(0, 0)


def answer_for(state, d, policy):
    if d.kind == EXP_ALL_ORDER:
        return (state.players[1].bench[policy.pop(0)[1]].pokemon_id,)
    if d.kind == EXP_ALL_ENERGY:
        return (d.options[0],) if policy.pop(0) == "move" else ()
    return (d.options[0],)


def play(state, command, case, *, mode=None, restore_at=()):
    """宣言と決定に答える。``restore_at`` の位置（答えた決定の数）の決定は、状態スナップショットに保存して復元した状態で答える。"""
    policy = list(CASES[case][3])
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
        answered.append((d.kind, d.player, tuple(d.options), answer, tuple(check_invariants(state)), d.context_value("unresolved_code", None)))
        state = apply_command_with(state, ResolveDecision(d.player, d.id, answer), **options)
    assert not policy, policy
    return state, answered


def option_value(option):
    return option["card"] if "card" in option else option.get("value")


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


class LegendBodyTest(unittest.TestCase):
    def check(self, before, after, answered, case):
        holders_count, _, power_on, _, kinds = CASES[case]
        energy = list(before.players[1].active.energy)
        basics = [u for u in energy if before.card_def(u).is_basic_energy]
        holders = [p.pokemon_id for p in before.players[1].bench[:holders_count]]
        exp = [a for a in answered if a[0] in EXP_KINDS]
        self.assertEqual([a[0] for a in exp], kinds)
        self.assertTrue(all(a[4] == () for a in answered))  # 不変条件の問題がない
        moved_so_far = []
        for a in exp:
            if a[0] == EXP_ALL_ORDER:
                self.assertEqual((a[1], a[2]), (1, tuple(holders)))
                continue
            self.assertEqual(a[2], tuple(u for u in basics if u not in moved_so_far))
            self.assertIsNone(a[5])  # 選ぶと止めるカードはない（LB1 の判定はない）
            moved_so_far += list(a[3])
        moved = new_events(before, after, "tool_move_energy")
        self.assertEqual([e["energy"] for e in moved], moved_so_far)
        self.assertEqual(len(new_events(before, after, "exp_all_declined")), sum(1 for a in exp if a[0] == EXP_ALL_ENERGY and not a[3]))
        receivers = {e["pokemon_id"]: e["energy"] for e in moved}
        for pid in [p.pokemon_id for p in before.players[1].bench]:
            found = after.find_pokemon(pid)
            self.assertIsNotNone(found)
            tools = [after.card_def(t.card).id for t in found[1].trainers]
            if pid in receivers:
                self.assertEqual((list(found[1].energy), tools), ([receivers[pid]], []))
            else:  # 学習装置はついたまま
                self.assertEqual((list(found[1].energy), tools), ([], [EXP_ALL] if pid in holders else []))
        discard = list(after.players[1].discard)
        self.assertEqual(sorted(u for u in energy if u in discard), sorted(u for u in energy if u not in moved_so_far))
        if power_on:
            self.assertEqual(moved_so_far, [])
        self.assertEqual([e["player"] for e in new_events(before, after, "knock_out")], [1])
        audited(self, after)

    def test_decisions_moves_knockout_and_prizes(self):
        for case in CASES:
            with self.subTest(case=case):
                state, command = board(case)
                after, answered = play(state, command, case)
                self.check(state, after, answered, case)
                self.assertIsNone(after.result)
                self.assertEqual((after.phase, after.current_player), (Phase.MAIN, 1))
                self.assertEqual([len(p.prizes) for p in after.players], [5, 6])

    def test_last_prize_ends_the_game(self):
        for case in ("on_two_basic", "off_two_move_move"):
            with self.subTest(case=case):
                state, command = board(case, prizes=1)
                after, answered = play(state, command, case)
                self.check(state, after, answered, case)
                self.assertEqual((after.result.outcome, after.result.winner, after.phase), ("win", 0, Phase.GAME_OVER))

    def test_save_and_restore_between_answers(self):
        """力がはたらかない学習装置 2 枚の盤面で、順番の決定・1 つ目と 2 つ目の学習装置の決定で保存して再開しても、同じ最後の状態・乱数・ログになる。"""
        case = "off_two_move_move"
        direct = fingerprint(play(*board(case), case)[0])
        for restore_at in ((0,), (1,), (2,), (0, 1, 2)):
            with self.subTest(restore_at=restore_at):
                self.assertEqual(fingerprint(play(*board(case), case, restore_at=restore_at)[0]), direct)

    def test_decision_without_the_lb1_marker_is_an_invariant_problem(self):
        """力がはたらかない盤面の学習装置の決定（止める印なし）で、ベトベトンをはずして力がはたらくようにすると、不変条件の問題になる（移す答えを通さない）。"""
        for case, before in (("off_one_move", 0), ("off_two_move_move", 1)):
            with self.subTest(case=case):
                state, command = board(case)
                declared = apply_command_with(state, command)
                for _ in range(before):  # 順番の決定に答えて、学習装置の決定まで進める
                    d = declared.decision
                    declared = apply_command_with(declared, ResolveDecision(d.player, d.id, (d.options[0],)))
                self.assertEqual(declared.decision.kind, EXP_ALL_ENERGY)
                self.assertEqual(check_invariants(declared), [])
                remove_muk(declared)
                self.assertTrue(any("でんせつのからだ" in p for p in check_invariants(declared)), check_invariants(declared))


def remove_muk(state):
    """プレイヤー 0 のベンチのベトベトンをトラッシュする（ライコウの［でんせつのからだ］がはたらくようになる）。"""
    side = state.players[0]
    muk = side.bench[1]
    side.bench.remove(muk)
    side.discard.extend(muk.cards())


def legacy_order_wait():
    """v0.249 までの写しと同じ形の、学習装置の順番の決定を待つ状態（力がはたらく）。力がはたらかない学習装置 2 枚の盤面で順番の決定まで進め、ベトベトンをはずして pickle で写す
    （v0.249 は力がはたらいていても、この形の順番の決定を出した。実際の 0.249.0 の写しの確かめは docs/exp-all-legend-body-v0.250.md 3 章）。"""
    state, command = board("off_two_move_move")
    declared = apply_command_with(state, command)
    remove_muk(declared)
    return state, pickle.loads(pickle.dumps(declared))


class LegacySaveTest(unittest.TestCase):
    def refuse_move_then_decline(self, state):
        """学習装置の決定（止める印つき）: 移すは LB1 で断られ、状態・乱数・ログは変わらない。見送るを答えた状態を返す。"""
        d = state.decision
        self.assertEqual(d.kind, EXP_ALL_ENERGY)
        self.assertEqual((tuple(d.context_value("unresolved_choices")), d.context_value("unresolved_code")), (tuple(d.options), LEGEND_BODY_TARGET_CODE))
        self.assertEqual(check_invariants(state), [])
        before = fingerprint(state)
        for option in d.options:
            with self.assertRaises(UnsupportedError) as raised:
                apply_command_with(state, ResolveDecision(d.player, d.id, (option,)))
            self.assertEqual(raised.exception.code, LEGEND_BODY_TARGET_CODE)
            self.assertEqual(fingerprint(state), before)
        return apply_command_with(state, ResolveDecision(d.player, d.id, ()))

    def finish(self, state):
        while state.decision is not None and state.result is None:
            d = state.decision
            self.assertNotIn(d.kind, EXP_KINDS)
            state = apply_command_with(state, ResolveDecision(d.player, d.id, (d.options[0],)))
        return state

    def test_order_wait_continues_to_decline(self):
        """順番の決定を待つ写し: 読み込んで順番を選ぶと、止める印つきの学習装置の決定が 2 つ続き、どちらも見送ってきぜつの処理に進む（学習装置はついたまま）。"""
        for first in (0, 1):
            with self.subTest(first=first):
                start, saved = legacy_order_wait()
                self.assertEqual(saved.decision.kind, EXP_ALL_ORDER)
                self.assertEqual(check_invariants(saved), [])
                holders = tuple(p.pokemon_id for p in saved.players[1].bench)
                d = saved.decision
                state = apply_command_with(saved, ResolveDecision(d.player, d.id, (holders[first],)))
                self.assertEqual((state.decision.context_value("holder"), tuple(state.decision.context_value("exp_all_remaining"))), (holders[first], (holders[1 - first],)))
                state = self.refuse_move_then_decline(state)
                self.assertEqual((state.decision.context_value("holder"), state.decision.context_value("exp_all_remaining")), (holders[1 - first], None))
                after = self.finish(self.refuse_move_then_decline(state))
                self.assertEqual(new_events(saved, after, "tool_move_energy"), [])
                self.assertEqual(len(new_events(saved, after, "exp_all_declined")), 2)
                self.assertEqual([[after.card_def(t.card).id for t in after.find_pokemon(pid)[1].trainers] for pid in holders], [[EXP_ALL], [EXP_ALL]])
                self.assertEqual([e["player"] for e in new_events(saved, after, "knock_out")], [1])
                self.assertEqual(([len(p.prizes) for p in after.players], after.phase, after.current_player), ([5, 6], Phase.MAIN, 1))
                audited(self, after)

    def test_energy_wait_copies_continue(self):
        """学習装置の決定を待つ写し（順番のあとの 1 つ目・残りのない 2 つ目）も、pickle で写して読み込み、見送るで続けられる。写さずに続けた状態と同じになる。"""
        _, saved = legacy_order_wait()
        d = saved.decision
        first = apply_command_with(saved, ResolveDecision(d.player, d.id, (d.options[0],)))
        second = apply_command_with(first, ResolveDecision(first.decision.player, first.decision.id, ()))
        direct = self.finish(apply_command_with(second, ResolveDecision(second.decision.player, second.decision.id, ())))
        for label, state, declines in (("first", first, 2), ("second", second, 1)):
            with self.subTest(wait=label):
                copied = pickle.loads(pickle.dumps(state))
                for _ in range(declines):
                    copied = self.refuse_move_then_decline(copied)
                self.assertEqual(fingerprint(self.finish(copied)), fingerprint(direct))

    def test_candidate_api_on_a_legacy_copy(self):
        """候補 API: 写しの学習装置の決定では、移す選択肢は確かめで通らず、送っても断られる（状態は変わらない）。見送るは受け付ける。"""
        _, saved = legacy_order_wait()
        d = saved.decision
        state = apply_command_with(saved, ResolveDecision(d.player, d.id, (d.options[0],)))
        host = L.ActionHost.from_state(state)
        for _ in range(2):
            d = host.game.state.decision
            self.assertEqual(d.kind, EXP_ALL_ENERGY)
            s = host.session(d.player)
            r = s.candidates()
            c = next(x for x in r["candidates"] if x["kind"] == L.KIND_ANSWER_DECISION)
            options = s.inputs(r["game"], r["revision"], c["id"])["stages"][0]["options"]
            self.assertEqual(tuple(option_value(o) for o in options), tuple(d.options))
            before = fingerprint(host.game.state)
            move = [options[0]["id"]]
            self.assertFalse(s.check(r["game"], r["revision"], c["id"], move)["valid"])
            self.assertNotEqual(s.submit(r["game"], r["revision"], c["id"], move).outcome, "accepted")
            self.assertEqual(fingerprint(host.game.state), before)
            r = s.candidates()
            c = next(x for x in r["candidates"] if x["kind"] == L.KIND_ANSWER_DECISION)
            self.assertEqual(s.submit(r["game"], r["revision"], c["id"], []).outcome, "accepted")
        self.assertNotIn(host.game.state.decision.kind if host.game.state.decision else None, EXP_KINDS)


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree_with_direct_command(self):
        for case in CASES:
            with self.subTest(case=case):
                direct = fingerprint(play(*board(case), case)[0])
                for mode in PREFLIGHT_MODES:
                    self.assertEqual(fingerprint(play(*board(case), case, mode=mode)[0]), direct, mode)

    def test_candidate_api(self):
        """候補 API: 力がはたらけば学習装置の決定の候補は出ない。はたらかなければ選択肢は基本エネルギーカード（決定の選べるものと同じ）。直接のコマンドと同じ状態・乱数・ログになる。"""
        for case in CASES:
            with self.subTest(case=case):
                policy = list(CASES[case][3])
                state, command = board(case)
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
                    ids = [next(o["id"] for o in options if option_value(o) == v) for v in answer] if d.kind in EXP_KINDS else [options[0]["id"]]
                    self.assertTrue(sd.check(r3["game"], r3["revision"], c3["id"], ids)["valid"])
                    self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], ids).outcome, "accepted")
                self.assertEqual(seen, CASES[case][4])
                self.assertEqual(fingerprint(host.game.state), fingerprint(play(*board(case), case)[0]))


if __name__ == "__main__":
    unittest.main()
