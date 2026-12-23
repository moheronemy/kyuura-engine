"""v0.382（docs/play-convention-tr88-v0.382.md）: はんげきのツメのダメージカウンターによるきぜつを、ワザによるきぜつと同時のきぜつとして処理する（C18 の残り）プレイ用の続行規約
PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT@1（開発用の集合 CS-KYUURA-PLAY-TR88@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import snapshot as S
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

C18, HD, TL, F, W = "UNRESOLVED_COUNTERATTACK_DOUBLE_KNOCKOUT", H.CoinSide.HEADS, H.CoinSide.TAILS, H.FIGHTING, H.WATER
CLAW = "neo4-103"  # はんげきのツメ


def board(key, *, bench=(), prizes=(6, 6), damage=60):
    """プレイヤー 0 のエビワラー（のこり 10）が、プレイヤー 1 のはんげきのツメをつけたエビワラー（のこり 20）に、2 番目のワザを使う番。"""
    return under(H.build_test_state([{"active": {"card": H.HITMONCHAN, "energy": [F, F, F], "damage": damage}, "bench": list(bench), "deck": [W] * 10, "prizes": prizes[0]},
                                     {"active": {"card": H.HITMONCHAN, "energy": [F], "damage": 50, "trainers": [(CLAW, 1)]}, "bench": [H.RATTATA], "deck": [W] * 10, "prizes": prizes[1]}],
                                    current_player=0, turn_number=7), key)


def use(state, side=HD):
    state = apply_command(H.with_coin_results(state, side), UseAttack(0, 1))
    while state.decision is not None:
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:max(1, state.decision.min_choices)]))
    return state


class CounterClawKnockOutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 88, "0.382.0", "PC-COUNTER-CLAW-SIMULTANEOUS-KNOCKOUT", (C18,)
    DOC, SHEET, CARDS = "play-convention-tr88-v0.382", "play-stop-decision-sheet-v0.370.md", (CLAW,)

    def stops(self):
        return [("no_bench", board, UseAttack(0, 1), C18), ("last_prizes", lambda key: board(key, bench=(H.RATTATA,), prizes=(1, 1)), UseAttack(0, 1), C18)]

    def test_one_side_wins(self):
        """ワザを使った側に控えがない: 2 匹がきぜつし、両方がサイドを取り、プレイヤー 1 の勝ち。"""
        state = board(tr(88))
        done = use(state)
        at = position(done.log, convention=self.CONV)
        mine, theirs = (side.active.pokemon_id for side in state.players)
        self.assertEqual([done.log[at][k] for k in ("player", "source", "pokemon_id", "target_owner", "target")], [1, f"{H.HITMONCHAN}#1", theirs, 0, mine])
        self.assertEqual([done.log[at - 1]["kind"], done.log[at + 1]["kind"]], ["counter_claw", "tool_damage_counters"])
        self.assertEqual(sorted(e["player"] for e in done.log if e["kind"] == "knock_out"), [0, 1])
        self.assertEqual((done.phase, done.result.winner), (Phase.GAME_OVER, 1))
        self.audited(done)

    def test_both_take_the_last_prize(self):
        done = use(board(tr(88), bench=(H.RATTATA,), prizes=(1, 1)))
        self.assertEqual((done.phase, done.result.winner), (Phase.SUDDEN_DEATH, None))  # サドン・デス
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.audited(done)

    def test_tails_has_no_record(self):
        done = use(board(tr(88)), TL)
        self.assertEqual((records(done, self.CONV), [e["player"] for e in done.log if e["kind"] == "knock_out"]), ([], [1]))
        self.audited(done)

    def test_other_boards_are_unchanged(self):
        """勝ち負けが変わらない・ワザを使ったポケモンがきぜつしないなら、記録はなく、1 つ前の集合と同じログ。"""
        for options in ({"bench": (H.RATTATA,)}, {"damage": 0}):
            with self.subTest(options=options):
                results = [use(board(tr(n), **options)) for n in (87, 88)]
                self.assertEqual(*[[dict(e) for e in done.log] for done in results])
                self.assertEqual(records(results[1], self.CONV), [])

    def test_another_effect_in_the_same_judgement_still_stops(self):
        """つけているポケモンが［こんじょう］も持つ。"""
        guts = under(H.build_test_state([{"active": {"card": H.HITMONCHAN, "energy": [F, F, F], "damage": 60}, "bench": [], "deck": [W] * 10},
                                         {"active": {"card": H.GIOVANNIS_MACHAMP, "energy": [F], "damage": 80, "evolved_from": [H.GIOVANNIS_MACHOP, H.GIOVANNIS_MACHOKE],
                                                     "trainers": [(CLAW, 1)]}, "bench": [H.RATTATA], "deck": [W] * 10}], current_player=0, turn_number=7), tr(88))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(guts, UseAttack(0, 1))
        self.assertEqual(caught.exception.code, C18)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局（保存と復元のあとのログでも確かめる）: コラッタどうしが「かみつく」を打ち合い、はんげきのツメで同時にきぜつする。"""
        g = Game((deck({H.RATTATA: 4, W: 12}), deck({H.RATTATA: 4, H.CHANSEY: 4, CLAW: 4, W: 8})), ((H.RATTATA, W), (H.RATTATA, H.CHANSEY, CLAW, W)), conventions="CS-KYUURA-PLAY-TR88@1")
        g.place(0, H.RATTATA).place(1, H.RATTATA, (H.CHANSEY,)).start().attach(0).do(UseAttack(0, 0)).trainer(1, CLAW).answer((g.active(1).pokemon_id,)).attach(1).do(UseAttack(1, 0))
        g.state = H.with_coin_results(g.state, HD)
        g.do(UseAttack(0, 0)).answer_all()
        restored = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(g.state))).state
        for state in (g.state, restored):
            self.assertEqual((state.result.winner, len(records(state, self.CONV))), (1, 1))
            self.assertEqual((log_problems(state), s2a_problems(state), observation_problems(state)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = use(board(tr(88)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_target", lambda log: log[at(log)].update(target=99)),
                              ("other_holder", lambda log: log[at(log)].update(pokemon_id=99)), ("no_coin", lambda log: log.pop(at(log) - 1)), ("no_counters", lambda log: log.pop(at(log) + 1)),
                              ("one_knock_out", lambda log: log.pop(position(log, kind="knock_out")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
