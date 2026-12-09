"""v0.247（docs/exp-all-both-ko-v0.247.md）: 同じきぜつの判定のほかの効果が学習装置の候補 1 件だけなら、C18・W24・S37 で止めない。

ワザによるきぜつと、そのワザがはたらかせたダメージ（「はんげき」・［ほのおのかべ］・［こうらがえし］）によるきぜつで、きぜつする相手の対戦ポケモンの持ち主のベンチに学習装置が
1 枚だけある盤面。学習装置はエネルギーを移すだけで、きぜつするポケモンと勝ちの条件を変えないので、既存の学習装置の決定（基本エネルギーカードを 1 枚移すか、移さない）を出し、
答えのあとのきぜつの処理が 2 匹を同時のきぜつ（v0.243〜v0.246 の読み S）として扱う: サイドの順番・双方のサイド・``judge.decide`` の勝ち負けか、双方がバトル場に出す。プレイ用
エンジンの実装解釈で、当時の公式の裁定ではない。学習装置が 2 枚以上・きぜつしない効果や加える効果（こんじょう・［ファイナルビーム］・きあいのハチマキ・「みちづれ」）・答えていない
選択がある段階は止めるまま。学習装置で選ぶと止めるカード（レインボーエネルギー。RB3）も今までどおり。
v0.248（docs/multi-exp-all-v0.248.md）: 学習装置が 2 枚以上でも、同じ持ち主の同じ対戦ポケモンの学習装置だけなら止めない（tests/test_multi_exp_all_v0_248.py）。止めるままの
確かめは、学習装置ときあいのハチマキの盤面にした。
"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, ResolveDecision, StartSuddenDeath, UseAttack, apply_command, state_to_dict
from kyuura_engine import effects as E
from kyuura_engine import legal_actions as L
from kyuura_engine.decisions import EXP_ALL_ENERGY, PRIZE_FIRST
from kyuura_engine.engine import apply_command_with
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.resolution import kernel
from kyuura_engine.resolution.flow import check_use_attack
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import (
    DARK_WARTORTLE, FIGHTING, FIRE, H, MACHAMP, MACHOKE, MACHOP, PONYTA, RAINBOW_ENERGY, RATTATA, ROCKET_SQUIRTLE, ROCKETS_MOLTRES, WATER, build_test_state,
    with_coin_results, with_exp_all, with_focus_band_on_active, with_two_exp_all,
)
from tests.test_neo_trainer_components_v0_80 import audited, new_events, rejects
from tests.test_sudden_death_v0_134 import with_decklists

C18, W24 = "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT", "UNRESOLVED_RETALIATION_DOUBLE_KNOCKOUT"
HITMONCHAN, EXP_ALL, FOCUS_BAND = "PMCG1-058", "neo4-109", "neo1-088"
TURN = 7  # プレイヤー 0 の番
P = "ALL_PRIZES_TAKEN"
SUDDEN = ("sudden_death", None)
CONTINUE = (None, None)


def counterattack(*, prizes=6, opponent_prizes=6, energy=(FIGHTING,), band=False):
    """C18（v0.245 の確かめの盤面）: プレイヤー 0 のエビワラー（ダメージ 60）のワザで、プレイヤー 1 のカイリキー（ダメージ 80）がきぜつし、「はんげき」10 でエビワラーもきぜつする。
    カイリキーの持ち主のベンチのワンリキーに学習装置。``band`` ならカイリキーにきあいのハチマキ。"""
    machamp = {"card": MACHAMP, "evolved_from": [MACHOP, MACHOKE], "damage": 80, "energy": list(energy)}
    if band:
        machamp["trainers"] = [(FOCUS_BAND, None)]
    state = build_test_state([
        {"active": {"card": HITMONCHAN, "energy": [FIGHTING] * 3, "damage": 60}, "bench": [RATTATA], "deck": [WATER] * 10, "prizes": prizes},
        {"active": machamp, "bench": [{"card": MACHOP, "trainers": [(EXP_ALL, None)]}], "deck": [WATER] * 10, "prizes": opponent_prizes},
    ], current_player=0, turn_number=TURN)
    return with_coin_results(state, *([H] * 6)), UseAttack(0, 0)


def retaliation(kind, *, prizes=6, opponent_prizes=6):
    """W24・S37（v0.246 の確かめの盤面に ``with_exp_all``）: プレイヤー 0 のポニータの［ほのおのしっぽ］30 で、前の番に効果を受けたプレイヤー 1 のポケモンがきぜつし、返す
    ダメージでポニータもきぜつする。きぜつするポケモンに闘エネルギー、プレイヤー 1 のベンチのコラッタに学習装置。"""
    ponyta = {"card": PONYTA, "energy": [FIRE, FIRE]}
    if kind == "fire_wall":
        attacker, holder = {**ponyta, "damage": 30}, {"card": ROCKETS_MOLTRES, "damage": 30, "retaliation": TURN - 1}
    else:
        attacker, holder = ponyta, {"card": DARK_WARTORTLE, "evolved_from": ROCKET_SQUIRTLE, "damage": 30, "retaliation_received": TURN - 1}
    state = build_test_state([{"active": attacker, "bench": [RATTATA], "prizes": prizes}, {"active": holder, "bench": [RATTATA], "prizes": opponent_prizes}],
                             turn_number=TURN)
    return with_exp_all(state), UseAttack(0, 1)


MAKERS = {"counterattack": (counterattack, C18), "fire_wall": (lambda **kw: retaliation("fire_wall", **kw), W24),
          "shell": (lambda **kw: retaliation("shell", **kw), W24)}
SHAPES = {"continue": ({}, CONTINUE, []), "attacker_wins": ({"prizes": 1}, ("win", 0), [(0, P)]), "holder_wins": ({"opponent_prizes": 1}, ("win", 1), [(1, P)]),
          "both_last_prize": ({"prizes": 1, "opponent_prizes": 1}, SUDDEN, [(0, P), (1, P)])}


def play(state, command, *, move=True, mode=None):
    """宣言と決定に答える（学習装置は ``move`` なら最初の選択肢を移し、偽なら移さない。ほかは最初の選択肢）。答えた決定の (種類, プレイヤー) を返す。"""
    options = {} if mode is None else {"preflight": mode}
    state = apply_command_with(state, command, **options)
    answered = []
    while state.decision is not None and state.result is None:
        d = state.decision
        answered.append((d.kind, d.player))
        answer = () if d.kind == EXP_ALL_ENERGY and not move else (d.options[0],)
        state = apply_command_with(state, ResolveDecision(d.player, d.id, answer), **options)
    return state, answered


def fingerprint(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), state.rng.getstate(), state.log


class ExpAllBothKnockOutTest(unittest.TestCase):
    def test_move_and_decline(self):
        """どの盤面も、学習装置の決定（持ち主 = プレイヤー 1）のあと、サイドの順番（番のプレイヤー）・双方のサイド（同時のきぜつ）に進み、勝ち負けの表どおりに終わるか、決まらなければ
        双方がバトル場に出して相手の番になる。移すなら闘エネルギーが学習装置をつけたポケモンにつき学習装置はトラッシュ、移さないなら学習装置はついたままで闘エネルギーはトラッシュ。"""
        for name, (make, _) in MAKERS.items():
            for shape, (kw, outcome, conditions) in SHAPES.items():
                results = []
                for move in (True, False):
                    with self.subTest(board=name, shape=shape, move=move):
                        state, command = make(**kw)
                        receiver = next(p for p in state.players[1].bench if any(state.card_def(t.card).id == EXP_ALL for t in p.trainers))
                        after, answered = play(state, command, move=move)
                        self.assertEqual(answered[:2], [(EXP_ALL_ENERGY, 1), (PRIZE_FIRST, 0)])
                        moved = new_events(state, after, "tool_move_energy")
                        declined = new_events(state, after, "exp_all_declined")
                        self.assertEqual((len(moved), len(declined)), (1, 0) if move else (0, 1))
                        knocked = new_events(state, after, "knock_out")
                        self.assertEqual(([e["player"] for e in knocked], all(e.get("simultaneous") for e in knocked)), ([1, 0], True))
                        self.assertEqual(sorted(e["player"] for e in new_events(state, after, "take_prize")), [0, 1])
                        found = after.find_pokemon(receiver.pokemon_id)
                        self.assertIsNotNone(found)
                        tools = [after.card_def(t.card).id for t in found[1].trainers]
                        energy = [after.card_def(u).id for u in found[1].energy]
                        discard = [after.card_def(u).id for u in after.players[1].discard]
                        if move:
                            self.assertEqual((energy, tools, EXP_ALL in discard, FIGHTING in discard), ([FIGHTING], [], True, False))
                        else:
                            self.assertEqual((energy, tools, EXP_ALL in discard, FIGHTING in discard), ([], [EXP_ALL], False, True))
                        if outcome == CONTINUE:
                            self.assertIsNone(after.result)
                            self.assertEqual((after.phase, after.current_player, [len(p.prizes) for p in after.players]), (Phase.MAIN, 1, [5, 5]))
                            self.assertEqual(after.players[1].active.pokemon_id, receiver.pokemon_id)  # ベンチは学習装置をつけたポケモンだけ
                            results.append(None)
                        else:
                            self.assertEqual((after.result.outcome, after.result.winner), outcome)
                            self.assertEqual(sorted(after.result.conditions), sorted(conditions))
                            self.assertEqual(after.phase, Phase.SUDDEN_DEATH if outcome == SUDDEN else Phase.GAME_OVER)
                            results.append(after.result)
                        audited(self, after)
                self.assertEqual(results[0], results[1], (name, shape))

    def test_sudden_death_starts_one_prize_extension(self):
        """同数（サドン・デス）の盤面は、既存の ``StartSuddenDeath`` でサイド 1 枚の延長戦を始められる（たねポケモンだけの［ほのおのかべ］の盤面。移す・移さないの両方）。"""
        for move in (True, False):
            with self.subTest(move=move):
                state, command = retaliation("fire_wall", prizes=1, opponent_prizes=1)
                after, _ = play(with_decklists(state), command, move=move)
                new = apply_command(after, StartSuddenDeath())
                self.assertEqual((new.segment_index, new.initial_prize_count), (1, 1))
                self.assertEqual((new.log[0]["kind"], new.log[0]["prize_count"]), ("sudden_death_started", 1))


class KeptStopsTest(unittest.TestCase):
    def test_exp_all_with_focus_band(self):
        """学習装置ときぜつしない効果（きあいのハチマキ。きぜつする対戦ポケモンに）が同じきぜつの判定の候補なら、勝ちの条件によらず C18・W24・S37 のまま（どの先読みの方法でも）。
        v0.247 は学習装置 2 件の盤面で確かめた（v0.248 からは止めない）。"""
        for name, (make, code) in MAKERS.items():
            for kw in ({}, {"prizes": 1, "opponent_prizes": 1}):
                with self.subTest(board=name, **kw):
                    state, command = make(**kw)
                    rejects(self, with_focus_band_on_active(state), command, code)

    def test_focus_band_with_exp_all(self):
        """きぜつしない効果（きあいのハチマキ）が学習装置といっしょに候補になれば C18 のまま。"""
        state, command = counterattack(band=True)
        rejects(self, state, command, C18)

    def test_unanswered_choice(self):
        """答えていない選択がある段階（決定の前の確かめ ``check_simultaneous(res)``）は、学習装置 1 件でも W24 で止める（枠が分かれた解決を直接作る）。ワザのあとの判定の形
        ``after_attack`` は、学習装置 1 件なら止めない。v0.247 は 2 件なら止めた。v0.248 からは同じ持ち主の同じ対戦ポケモンの学習装置なので 2 件でも止めない。"""
        from kyuura_engine.resolution.events import FrameKind
        from kyuura_engine.resolution.questions import OpenQuestion

        for two in (False, True):
            with self.subTest(two=two):
                state, command = retaliation("fire_wall")
                if two:
                    state = with_two_exp_all(state)
                ponyta, moltres = state.players[0].active, state.players[1].active
                key = check_use_attack(state, command)[0].key
                res = kernel.Resolution(state)
                attack = res.open_frame(FrameKind.ATTACK, parent=None, player=0, source_pid=ponyta.pokemon_id, attack_key=key)
                wall = res.open_frame(FrameKind.RETALIATION, parent=attack.frame.id, player=1, source_pid=moltres.pokemon_id, attack_key=key)
                moltres.damage, ponyta.damage = 60, 40
                res.knocked_by.update({moltres.pokemon_id: attack.frame.id, ponyta.pokemon_id: wall.frame.id})
                res.damage_ko[moltres.pokemon_id] = (0, ponyta.pokemon_id)
                self.assertEqual(len(kernel.exp_all_offers(res, record=False)), 2 if two else 1)
                with self.assertRaises(OpenQuestion) as caught:
                    kernel.check_simultaneous(res)
                self.assertEqual(caught.exception.key, "retaliation_double_knockout")
                self.assertIsNone(kernel.check_simultaneous(res, after_attack=True))

    def test_rainbow_energy_option(self):
        """きぜつするカイリキーのエネルギーがレインボーエネルギーだけなら、学習装置の決定でそれを選ぶと今までどおり止め（RB3）、移さない答えなら同時のきぜつに進む。"""
        state, command = counterattack(energy=(RAINBOW_ENERGY,))
        declared = apply_command(state, command)
        d = declared.decision
        self.assertEqual(d.kind, EXP_ALL_ENERGY)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(declared, ResolveDecision(d.player, d.id, (d.options[0],)))
        self.assertEqual(caught.exception.code, E.RAINBOW_BASIC_CODE)
        after, _ = play(state, command, move=False)
        self.assertEqual(len(new_events(state, after, "exp_all_declined")), 1)
        self.assertTrue(all(e.get("simultaneous") for e in new_events(state, after, "knock_out")))


class RoutesTest(unittest.TestCase):
    def test_preflight_modes_agree_with_direct_command(self):
        for name, (make, _) in MAKERS.items():
            for shape, (kw, _, _) in SHAPES.items():
                for move in (True, False):
                    with self.subTest(board=name, shape=shape, move=move):
                        direct = fingerprint(play(*make(**kw), move=move)[0])
                        for mode in PREFLIGHT_MODES:
                            self.assertEqual(fingerprint(play(*make(**kw), move=move, mode=mode)[0]), direct, mode)

    def test_candidate_api(self):
        """候補 API: 宣言と決定（学習装置・サイドの順番・サイド・バトル場に出す）の check が受理し、直接のコマンドと同じ状態・乱数・ログになる（移す・移さない）。"""
        for name, (make, _) in MAKERS.items():
            for move in (True, False):
                with self.subTest(board=name, move=move):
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
                        ids = [] if d.kind == EXP_ALL_ENERGY and not move else [o3["id"]]
                        self.assertTrue(sd.check(r3["game"], r3["revision"], c3["id"], ids)["valid"])
                        self.assertEqual(sd.submit(r3["game"], r3["revision"], c3["id"], ids).outcome, "accepted")
                    self.assertEqual(fingerprint(host.game.state), fingerprint(play(*make(), move=move)[0]))


if __name__ == "__main__":
    unittest.main()
