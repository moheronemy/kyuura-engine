"""v0.431（docs/play-convention-tr122-v0.431.md）: ワザの途中で決定を待つときも、［ショックボム］などで両方がきぜつするなら、同時のきぜつとして処理する（C18 の残り）プレイ用の続行規約
PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT@1（開発用の集合 CS-KYUURA-PLAY-TR122@1。v0.382 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import Phase, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests import test_c18_one_side_win_v0_243 as T243
from tests import test_play_convention_tr88_v0_382 as T88
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

C18, HD, TL, L, W = T88.C18, T88.HD, T88.TL, H.LIGHTNING, H.WATER
AMPHAROS, ELECTRODE, VOLTORB = "neo3-028", T243.ELECTRODE, T243.VOLTORB  # デンリュウ（0: ゆうでん）・マチスのマルマイン［ショックボム］
POOL = load_card_pool().definitions
MAREEP = next(i for i, d in sorted(POOL.items()) if d.name_ja == "メリープ" and d.supported)
BAND = next(i for i, d in sorted(POOL.items()) if d.name_ja == "きあいのハチマキ")


def board(key, *sides, damage=80, prizes=(6, 6), tools=(), bench=(H.PIKACHU,), theirs=40):
    """ダメージ 80 のデンリュウ（HP90）が、ダメージ 40 のマチスのマルマイン（HP70）に「ゆうでん」を使う番。コインは［ショックボム］・「ゆうでん」の 3 枚の順。"""
    electrode = {"card": ELECTRODE, "evolved_from": VOLTORB, "damage": theirs, "trainers": [(card, None) for card in tools]}
    state = H.build_test_state([{"active": {"card": AMPHAROS, "evolved_from": [MAREEP, "neo1-041"], "energy": [L], "damage": damage}, "bench": list(bench), "deck": [L] * 10, "prizes": prizes[0]},
                                {"active": electrode, "bench": [H.RATTATA], "deck": [W] * 10, "prizes": prizes[1]}], turn_number=9)
    return under(H.with_coin_results(state, *(sides or (TL, HD, HD, HD))), key)


USE = UseAttack(0, 0)


def finish(state):
    while state.decision is not None and state.phase is not Phase.GAME_OVER:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


def fallen(state):
    return sorted(e["player"] for e in state.log if e["kind"] == "knock_out")


class ShockBombTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 122, "0.431.0", "PC-POWER-DAMAGE-SIMULTANEOUS-KNOCKOUT", (C18,), T88.CounterClawKnockOutTest.CONV
    PATHS, DOC, SHEET = ("decision_after_power_damage",), "play-convention-tr122-v0.431", "play-stop-decision-sheet-v0.426.md"
    CARDS = (AMPHAROS, ELECTRODE)

    def stops(self):
        return [("attract", board, USE, C18), ("last_prize", lambda key: board(key, prizes=(1, 3)), USE, C18)]

    def test_both_are_knocked_out_after_the_decision(self):
        state = apply_command(board(tr(122)), USE)
        mine, theirs = (p.active for p in state.players)
        self.assertEqual((state.decision.player, mine.damage, theirs.damage, fallen(state)), (0, 100, 80, []))
        (record,) = records(state, self.CONV)
        self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "target_owner", "target", "element")],
                         [1, f"{AMPHAROS}#0", theirs.pokemon_id, 0, mine.pokemon_id, "decision_after_power_damage"])
        self.audited(state)
        while state.decision is not None and state.decision.kind not in ("take_prize", "prize_first"):
            state = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:max(1, state.decision.min_choices)]))
            self.audited(state)
        self.assertEqual((fallen(state), len(records(state, self.CONV))), ([0, 1], 1))
        done = finish(state)
        self.assertEqual(([len(p.prizes) for p in done.players], done.current_player, done.phase), ([5, 5], 1, Phase.MAIN))
        self.audited(done)

    def test_the_result_follows_the_table(self):
        for prizes, phase, winner in (((1, 3), Phase.GAME_OVER, 0), ((3, 1), Phase.GAME_OVER, 1), ((1, 1), Phase.SUDDEN_DEATH, None)):
            with self.subTest(prizes=prizes):
                done = finish(apply_command(board(tr(122), prizes=prizes), USE))
                self.assertEqual((done.phase, done.result.winner), (phase, winner))
                self.audited(done)

    def test_heads_and_no_decision_have_no_record(self):
        for sides, gone in (((HD, HD, HD, HD), []), ((TL, TL, TL, TL), [0, 1])):
            with self.subTest(sides=sides):
                done = finish(apply_command(board(tr(122), *sides), USE))
                self.assertEqual((records(done, self.CONV), fallen(done)), ([], gone))
                self.audited(done)

    def test_another_effect_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(122), tools=(BAND,), theirs=50), USE)  # ワザのダメージで残りHPがなくなり、ハチマキがはたらく
        self.assertEqual(caught.exception.code, C18)

    def test_other_cases_are_unchanged(self):
        logs = [[dict(e) for e in finish(apply_command(board(tr(n), damage=0), USE)).log] for n in (121, 122)]
        self.assertEqual(*logs)
        done = [T88.use(T88.board(tr(n))) for n in (121, 122)]
        self.assertEqual(*[[{k: v for k, v in e.items() if k != "convention"} for e in d.log] for d in done])
        self.assertEqual(len(records(done[1], self.CONV)), 1)
        self.audited(done[1])

    def test_log_audit_of_the_claw_from_the_start(self):
        CLAW = T88.CLAW
        g = Game((deck({H.RATTATA: 4, W: 12}), deck({H.RATTATA: 4, H.CHANSEY: 4, CLAW: 4, W: 8})), ((H.RATTATA, W), (H.RATTATA, H.CHANSEY, CLAW, W)), conventions="CS-KYUURA-PLAY-TR122@1")
        g.place(0, H.RATTATA).place(1, H.RATTATA, (H.CHANSEY,)).start().attach(0).do(UseAttack(0, 0)).trainer(1, CLAW).answer((g.active(1).pokemon_id,)).attach(1).do(UseAttack(1, 0))
        g.state = H.with_coin_results(g.state, HD)
        done = g.do(UseAttack(0, 0)).answer_all().state
        self.assertEqual((len(records(done, self.CONV)), log_problems(done), s2a_problems(done), observation_problems(done)), (1, [], [], []))

    def test_audit_detects_tampering(self):
        done = finish(apply_command(board(tr(122)), USE))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("source", lambda log: log[at(log)].update(source=f"{AMPHAROS}#1")), ("same", lambda log: log[at(log)].update(target=log[at(log)]["pokemon_id"])),
                              ("element", lambda log: log[at(log)].update(element="other")), ("no_element", lambda log: log[at(log)].pop("element")), ("one_knock_out", lambda log: log.pop(position(log, kind="knock_out"))),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))), ("holder", lambda log: log[at(log)].update(pokemon_id=99))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
