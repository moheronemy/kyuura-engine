"""v0.462（docs/play-convention-tr139-v0.462.md）: こんらんのコインで「にげる」が失敗しても、「ふうせんのみ」をトラッシュする（BB1）プレイ用の続行規約
PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT@1（開発用の集合 CS-KYUURA-PLAY-TR139@1）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.460.md の S2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, PlayTrainer, Retreat, UnsupportedError, UseAttack, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

BB1, SH1, CP2 = "UNRESOLVED_BALLOON_BERRY_FAILED_RETREAT", "UNRESOLVED_SINKHOLE_TIMING", "UNRESOLVED_RETREAT_COST_FLOOR"
HD, TL, W, F = H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIGHTING
BALLOON, BUMPY_GYM, SHELLDER = "neo3-055", "neo4-110", "PMCG3-012"


def board(key, *sides, confused=True, balloon=True, opponent=None, hand=()):
    active = {"card": H.HITMONCHAN, "energy": [F] * 3, **({"confusion": True} if confused else {}), **({"trainers": [(BALLOON, None)]} if balloon else {})}
    state = H.build_test_state([{"active": active, "bench": [H.CHANSEY], "hand": list(hand), "deck": [W] * 9}, {"active": opponent or H.CHANSEY, "bench": [H.CHANSEY], "deck": [W] * 9}], current_player=0, turn_number=7)
    return under(H.with_coin_results(state, *sides) if sides else state, key)


def flee(state, cards=()):
    return Retreat(0, tuple(cards), state.players[0].bench[0].card)


class BalloonBerryFailedRetreatTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 139, "0.462.0", "PC-BALLOON-BERRY-DISCARDED-ON-FAILED-RETREAT", (BB1,)
    DOC, SHEET, CARDS = "play-convention-tr139-v0.462", "play-stop-decision-sheet-v0.460.md", (BALLOON,)

    def stops(self):
        return [("retreat", lambda key: board(key, TL), flee(board(tr(139))), BB1)]

    def test_heads_and_tails(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                state = board(tr(139), side)
                active, bench = state.players[0].active, state.players[0].bench[0]
                berry = E.attached_tools(state, active)[0].card
                done = apply_command(state, flee(state))
                me = done.players[0]
                moved = me.bench[0] if side is HD else me.active
                self.assertEqual((me.active.pokemon_id, moved.pokemon_id), (bench.pokemon_id if side is HD else active.pokemon_id, active.pokemon_id))
                self.assertEqual((E.attached_tools(done, moved), me.discard, len(moved.energy), moved.conditions.confused), ((), [berry], 3, side is TL))
                self.assertEqual([[r[k] for k in ("player", "pokemon_id", "card")] for r in records(done, self.CONV)], [[0, active.pokemon_id, berry]])
                self.audited(done)

    def test_after_the_failure(self):
        """失敗した番は、もう宣言できない（公式ルール p.311）。次の自分の番は宣言できるが、ふうせんのみはないのでエネルギーが要る。"""
        state = board(tr(139), TL)
        state = apply_command(state, flee(state))
        with self.assertRaises(IllegalActionError) as raised:
            apply_command(state, flee(state, state.players[0].active.energy[:2]))
        self.assertEqual(raised.exception.code, "RETREAT_ALREADY_FAILED")
        state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
        with self.assertRaises(IllegalActionError) as raised:
            apply_command(state, flee(state))
        self.assertEqual(raised.exception.code, "WRONG_RETREAT_COST")
        state = H.with_coin_results(state, HD)
        done = apply_command(state, flee(state, state.players[0].active.energy[:2]))
        self.assertEqual((done.players[0].active.card, len(records(done, self.CONV))), (state.players[0].bench[0].card, 1))
        self.audited(done)

    def test_other_retreats_are_unchanged(self):
        for name, options, cards in (("not_confused", {"confused": False}, 0), ("no_balloon", {"balloon": False}, 2)):
            for side in (HD, TL):
                with self.subTest(name=name, side=side):
                    states = [board(tr(n), side, **options) for n in (138, 139)]
                    logs = [[dict(e) for e in apply_command(s, flee(s, s.players[0].active.energy[:cards])).log] for s in states]
                    self.assertEqual(*logs)

    def test_other_questions_still_stop(self):
        """こんらん状態の［おとしあな］（SH1）と、必要な数の読み方（CP2）は、今までどおり止まる。"""
        dugtrio = {"card": H.DARK_DUGTRIO, "evolved_from": H.ROCKET_DIGLETT}
        state = board(tr(139), TL, opponent=dugtrio)
        gym = board(tr(139), TL, hand=(BUMPY_GYM,))
        gym = apply_command(gym, PlayTrainer(0, H.uids(gym, 0, "hand", BUMPY_GYM)[0]))
        for made, code in ((state, SH1), (gym, CP2)):
            with self.subTest(code=code), self.assertRaises(UnsupportedError) as raised:
                apply_command(made, flee(made))
            self.assertEqual(raised.exception.code, code)

    def game(self, side):
        """正式な対戦開始からの局: 「ちょうおんぱ」でこんらんになったポケモンに「ふうせんのみ」をつけて、にげる。"""
        g = Game((deck({H.CHANSEY: 4, H.RATTATA: 4, BALLOON: 4}), deck({SHELLDER: 4})), ((H.CHANSEY, H.RATTATA, BALLOON), (SHELLDER, W)), conventions="CS-KYUURA-PLAY-TR139@1")
        g.place(0, H.CHANSEY, (H.RATTATA,)).place(1, SHELLDER).start().end().attach(1)
        g.state = H.with_coin_results(g.state, HD, HD)
        g.do(UseAttack(1, 0)).do(PlayTrainer(0, g.uid(0, BALLOON)))
        while g.state.decision is not None:
            g.answer((g.active(0).pokemon_id,))
        g.state = H.with_coin_results(g.state, side)
        return g.do(flee(g.state)).end().state

    def test_log_audit_from_the_start(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                done = self.game(side)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        for side in (HD, TL):
            state = board(tr(139), side)
            done = apply_command(state, flee(state))
            self.assertEqual(s2a_problems(done), [])
            edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
            changes = [("player", edit(player=1)), ("pokemon", edit(pokemon_id=99)), ("card", edit(card=state.players[0].bench[0].card)), ("coin", lambda log: log.pop(position(log, kind="coin_flip"))),
                       ("side", lambda log: log[position(log, kind="coin_flip")].update(result="tails" if side is HD else "heads")), ("kept", lambda log: log.pop(position(log, kind="discard_attached_trainer")))]
            changes += [] if side is HD else [("no_record", lambda log: log.pop(position(log, convention=self.CONV)))]
            for label, change in changes:
                with self.subTest(side=side, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
