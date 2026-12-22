"""v0.323（docs/play-convention-tr46-v0.323.md）: 写したワザで相手をきぜつさせて変身がもどったポケモンのきぜつを相手のきぜつと同時に、きぜつのあとの交代で出して変身したポケモンの
きぜつを出したすぐあとに判定する（TK1）プレイ用の続行規約 PC-TRANSFORM-CHANGE-KNOCKOUT@1（開発用の集合 CS-KYUURA-PLAY-TR46@1。v0.273 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command
from kyuura_engine.coins import CoinSide
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_play_convention_tr26_v0_273 as T26
from tests import test_super_transform_dark_pulse_v0_124 as S124
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

TK1 = T26.TK1
CONV = "PC-TRANSFORM-CHANGE-KNOCKOUT"
DITTO, EKANS = S124.CLASSIC_DITTO, "PMCG3-001"  # メタモン（HP50）・アーボ（HP40。「どくえき」は「おもて」なら「どく」）


def source_board(key, damage=60, *, bench=(H.RATTATA,), opponent_bench=(H.RATTATA,), opponent_damage=60):
    """エビワラー（HP70）の姿のメタモン（ダメージ ``damage``）が、写した「ジャブ」（20）を、同じエビワラーに使う。"""
    return under(S124.board(S124.mon(DITTO, (S124.W,) * 3, damage=damage), S124.mon(H.HITMONCHAN, (H.FIGHTING,), damage=opponent_damage), bench=bench,
                            opponent_bench=opponent_bench), key)


def promote_board(key, damage=40, hidden=H.HITMONCHAN):
    """相手（プレイヤー 1）のコラッタがポケモンチェックの「どく」できぜつし、ダメージ ``damage`` のメタモンを、アーボの前に出せるところ。"""
    state = under(S124.board(S124.mon(EKANS, (H.GRASS,)), S124.mon(H.RATTATA, damage=20), opponent_bench=(S124.mon(DITTO, damage=damage), hidden)), key)
    state = apply_command(H.with_coin_results(state, CoinSide.HEADS), UseAttack(0, 0))
    return apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))  # サイド


def finish(state, turn=None):
    while state.decision is not None and (turn is None or state.turn_number == turn):
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


def knocked(state):
    return [(e["player"], state.cards[e["pokemon"]].card_id, e.get("timing"), bool(e.get("simultaneous"))) for e in state.log if e["kind"] == "knock_out"]


class SourceKnockedOutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 46, "0.323.0", CONV, (TK1,), T26.CONV_ID
    PATHS = ("source_knocked_out", "promoted")
    DOC = "play-convention-tr46-v0.323"
    CARDS = (DITTO, H.HITMONCHAN, EKANS)

    def stops(self):
        def promote(key):
            return promote_board(key)
        sample = promote_board(tr(46)).decision
        return [("source", source_board, UseAttack(0, 0), TK1), ("promoted", promote, ResolveDecision(1, sample.id, sample.options[:1]), TK1)]

    def test_together_with_the_opponent(self):
        state = source_board(tr(46))
        asked = apply_command(state, UseAttack(0, 0))
        self.assertEqual(knocked(asked), [(1, H.HITMONCHAN, None, True), (0, DITTO, None, True)])
        (record,) = records(asked, CONV)
        self.assertEqual((record["player"], record["target_owner"], record["element"]), (0, 0, "source_knocked_out"))
        self.assertEqual(asked.decision.kind, "prize_first")  # 今までの同時のきぜつの処理
        self.audited(asked)
        done = finish(asked, state.turn_number)
        self.assertEqual([len(p.prizes) for p in done.players], [5, 5])
        self.audited(done)

    def test_both_without_bench_is_sudden_death(self):
        done = apply_command(source_board(tr(46), bench=(), opponent_bench=()), UseAttack(0, 0))
        while done.phase is not Phase.SUDDEN_DEATH:
            d = done.decision
            done = apply_command(done, ResolveDecision(d.player, d.id, d.options[:1]))
        self.assertEqual(len(records(done, CONV)), 1)

    def test_only_when_the_damage_reaches_the_printed_hp(self):
        """もどっても HP50 より小さいダメージ（40）・相手がきぜつしないなら、1 つ前の集合と同じログ。"""
        for kw in ({"damage": 40}, {"opponent_damage": 0}):
            with self.subTest(kw=kw):
                logs = [[dict(e) for e in apply_command(source_board(tr(n), **kw), UseAttack(0, 0)).log] for n in (45, 46)]
                self.assertEqual(*logs)

    def test_attack_end_release_is_the_same_as_before(self):
        """v0.273 の箇所（ワザの処理の終わり）は、規約の名前のほかは同じログ。"""
        logs = []
        for n in (45, 46):
            log = [dict(e) for e in T26.finish(T26.switched(T26.whirlwind(tr(n), 30))).log]
            logs.append([{k: v for k, v in e.items() if k != "convention"} for e in log])
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in log), 1)
        self.assertEqual(*logs)
        self.audited(T26.finish(T26.switched(T26.whirlwind(tr(46), 30))))

    def test_promoted_pokemon_is_knocked_out_alone(self):
        state = promote_board(tr(46))
        asked = apply_command(state, ResolveDecision(1, state.decision.id, state.decision.options[:1]))
        self.assertEqual(knocked(asked)[-1], (1, DITTO, "transform", False))
        self.assertEqual((records(asked, CONV)[0]["element"], asked.decision.kind, asked.decision.player), ("promoted", "take_prize", 0))
        self.audited(asked)
        done = finish(asked)
        self.assertEqual((len(done.players[0].prizes), done.cards[done.players[1].active.card].card_id, done.current_player), (4, H.HITMONCHAN, 1))
        self.audited(done)

    def test_promoting_another_or_with_less_damage_is_unchanged(self):
        for damage, pick in ((40, 1), (30, 0)):
            with self.subTest(damage=damage, pick=pick):
                logs = []
                for n in (45, 46):
                    state = promote_board(tr(n), damage)
                    done = apply_command(state, ResolveDecision(1, state.decision.id, state.decision.options[pick:pick + 1]))
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(*logs)

    def test_audit_detects_tampering(self):
        source = finish(apply_command(source_board(tr(46)), UseAttack(0, 0)), 5)
        state = promote_board(tr(46))
        promoted = finish(apply_command(state, ResolveDecision(1, state.decision.id, state.decision.options[:1])))
        edit = lambda **fields: lambda log: log[position(log, convention=CONV)].update(fields)
        for label, done, change in (
                ("source_other_player", source, edit(player=1)), ("source_other_owner", source, edit(target_owner=2)), ("source_element", source, edit(element="promoted")),
                ("source_not_together", source, lambda log: log[position(log, convention=CONV) + 2].pop("simultaneous")),
                ("source_twice", source, lambda log: log.insert(position(log, convention=CONV), dict(log[position(log, convention=CONV)]))),
                ("promoted_dropped", promoted, lambda log: log.pop(position(log, convention=CONV))), ("promoted_owner", promoted, edit(target_owner=0)),
                ("promoted_timing", promoted, lambda log: log[position(log, convention=CONV) + 1].pop("timing")),
                ("promoted_element", promoted, edit(element="source_knocked_out"))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
