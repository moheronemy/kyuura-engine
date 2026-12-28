"""v0.548（docs/play-convention-tr158-v0.548.md）: うらのカード（マチスの秘策）についた悪エネルギーを、ポケモンチェックでおもてにしてから処理するプレイ用の続行規約 PC-FACE-DOWN-DARKNESS-REVEALED@1
（開発用の集合 CS-KYUURA-PLAY-TR158@1）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, Phase, PlayTrainer, ResolveDecision, Retreat, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

FD1, PLAN, DK = "UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY", "PMCG5-093", H.DARKNESS_ENERGY_NEO1
SNEASEL = "neo1-056"  # 「悪」のたねポケモン
LIGHT = {"card": "neo4-094", "evolved_from": ["PMCG1-065", "neo4-093"]}  # やさしいカイリュー［きせきのかぜ］
SIDE = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}


def board(key, placed=H.RATTATA, *, dark=True, player=0, other=H.CHANSEY, retreat=False, bench=H.CHANSEY):
    """番のプレイヤー ``player`` が ``placed`` をうらにしてベンチに出し（``retreat`` なら、対戦ポケモンをにがしてバトル場に出し）、悪エネルギーをつけた盤面と、そのポケモンの場の番号。"""
    mine = {**SIDE, "active": {"card": H.CHANSEY, "energy": [H.WATER]} if retreat else H.CHANSEY, "bench": [bench], "hand": [PLAN, placed, DK]}
    theirs = {**SIDE, "active": other, "bench": [H.CHANSEY]}
    state = under(H.build_test_state([mine, theirs] if player == 0 else [theirs, mine], turn_number=7 + player, current_player=player, seed=1), key)
    card = H.uids(state, player, "hand", placed)[0]
    state = apply_command(state, PlayTrainer(player, H.uids(state, player, "hand", PLAN)[0]))
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, (card,) if card in d.options else d.options[:1]))
    assert state.face_down_cards == (card,)
    if retreat:
        state = apply_command(state, Retreat(player, tuple(state.players[player].active.energy), card))
    if dark:
        state = apply_command(state, AttachEnergy(player, H.uids(state, player, "hand", DK)[0], card))
    return state, next(p for p in state.players[player].in_play() if p.card == card).pokemon_id


def kinds(state):
    log = [e["kind"] for e in state.log]
    return log[log.index("pokemon_check") + 1:]


class FaceDownDarknessTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 158, "0.548.0", "PC-FACE-DOWN-DARKNESS-REVEALED", (FD1,)
    PATHS, DOC, SHEET = ("darkness_energy_check",), "play-convention-tr158-v0.548", "play-stop-decision-sheet-v0.541.md"
    CARDS = (PLAN, DK)

    def stops(self):
        return []

    def test_strict_and_previous_sets_still_halt(self):
        for placed in (H.RATTATA, SNEASEL, H.WATER):
            for key in (C.DEFAULT_SET, tr(157)):
                with self.subTest(placed=placed, key=key[0]):
                    done = apply_command(board(key, placed)[0], EndTurn(0))
                    self.assertEqual((done.phase, done.halt.code, len(done.face_down_cards)), (Phase.HALTED, FD1, 1))
                    self.assertNotIn("darkness_energy_damage", kinds(done))

    def test_revealed_first(self):
        for placed, expected, damage in ((H.RATTATA, ["convention_applied", "secret_plan_revealed", "darkness_energy_damage"], 10), (SNEASEL, ["convention_applied", "secret_plan_revealed"], 0),
                                         (H.WATER, ["convention_applied", "secret_plan_revealed", "secret_plan_discarded"], None)):
            for player in (0, 1):
                with self.subTest(placed=placed, player=player):
                    state, pid = board(tr(158), placed, player=player)
                    results = [H.apply_kernel(state, EndTurn(player), preflight=mode) for mode in PREFLIGHT_MODES]
                    self.assertEqual(len({repr(snap(s)) for s in results}), 1)
                    done = results[0]
                    self.assertEqual((kinds(done), done.phase, done.current_player, done.face_down_cards), ([*expected, "turn_start", "draw"], Phase.MAIN, 1 - player, ()))
                    found = done.find_pokemon(pid)
                    self.assertEqual(found and found[1].damage, damage)
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["pokemon_id"]), (player, pid))
                    self.assertEqual([len(p.prizes) for p in done.players], [3, 3])
                    self.audited(done)

    def test_active_discarded_then_replaced_after_the_check(self):
        """うらの対戦ポケモンが「たねポケモン」でない: トラッシュし、ポケモンチェックの 1・2 のあとに控えを出す（サイドは取られない）。途中の決定（きのみの順番）を待つあいだも、バトル場は空のまま
        （全カードの調べの盤面 3155159 と同じ形）。"""
        berry = {"card": H.CHANSEY, "damage": 10, "energy": [DK], "trainers": [("neo1-073", None)]}
        poisoned = {"card": H.CHANSEY, "damage": 110, "poison": 10}
        for player in (0, 1):
            for name, extra, order, taken in (("plain", {}, False, 0), ("question", {"bench": berry}, True, 0), ("both_empty", {"other": poisoned}, False, 1),
                                              ("question_both_empty", {"bench": berry, "other": poisoned}, True, 1)):
                with self.subTest(player=player, name=name):
                    state, pid = board(tr(158), H.WATER, player=player, retreat=True, **extra)
                    done = apply_command(state, EndTurn(player))
                    self.audited(done)
                    if order:
                        self.assertEqual((done.decision.kind, done.decision.player, done.players[player].active), ("reaction_order", player, None))
                    seen = []
                    while done.decision is not None:
                        seen.append((done.decision.kind, done.decision.player))
                        done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, done.decision.options[:1]))
                        self.audited(done)
                    promotes = [("promote_active", 1 - player)] * taken + [("promote_active", player)]
                    self.assertEqual(seen, [("reaction_order", player)] * order + [("take_prize", player)] * taken + promotes)
                    self.assertEqual((done.phase, done.current_player, done.find_pokemon(pid), kinds(done).count("turn_start")), (Phase.MAIN, 1 - player, None, 1))
                    self.assertEqual((len(done.players[player].prizes), len(done.players[1 - player].prizes)), (3 - taken, 3))

    def test_without_the_effect_it_stays_face_down(self):
        for extra in ({"dark": False}, {"other": LIGHT}):
            with self.subTest(extra=tuple(extra)):
                done = [apply_command(board(tr(n), **extra)[0], EndTurn(0)) for n in (157, 158)]
                self.assertEqual(*[[dict(e) for e in s.log] for s in done])
                self.assertEqual((done[1].phase, len(done[1].face_down_cards)), (Phase.MAIN, 1))

    def test_same_until_revealed_for_any_hidden_card(self):
        """番を終える操作はいつも受け付け、おもてにする前のログは、うらのカードの中身によらない。"""
        seen = []
        for placed in (H.RATTATA, SNEASEL, H.WATER, H.SWITCH, H.DITTO):
            done = apply_command(board(tr(158), placed)[0], EndTurn(0))
            at = next(i for i, e in enumerate(done.log) if e["kind"] == "secret_plan_revealed")
            seen.append([{k: v for k, v in e.items() if k not in ("card", "cards")} for e in done.log[:at]])
        self.assertTrue(all(log == seen[0] for log in seen))

    def test_hosted_game(self):
        self.assertEqual(A.HostedGame(board(tr(158))[0]).submit(EndTurn(0), submitter=0).outcome, D.ACCEPTED)

    def test_audit_from_the_start_and_tampering(self):
        """正式な対戦開始からの局: ポニータをうらにして出し、悪エネルギーをつけて番を終える。"""
        g = Game((deck({H.CHANSEY: 4, H.PONYTA: 4, PLAN: 4, DK: 4}), deck({H.CHANSEY: 4})),
                 ((H.CHANSEY, H.PONYTA, PLAN, DK), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR158@1")
        g.place(0, H.CHANSEY).place(1, H.CHANSEY).start()
        target = g.uid(0, H.PONYTA)
        g.do(PlayTrainer(0, g.uid(0, PLAN)))
        while g.state.decision is not None:
            g.answer((target,) if target in g.state.decision.options else None)
        self.assertEqual(g.state.face_down_cards, (target,))
        done = g.do(AttachEnergy(0, g.uid(0, DK), target)).end().state
        self.assertEqual((len(records(done, self.CONV)), done.face_down_cards), (1, ()))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("other", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("not_revealed", lambda log: log.pop(at(log) + 1)), ("late", lambda log: log.append(log.pop(at(log))))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
