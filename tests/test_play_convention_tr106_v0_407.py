"""v0.407（docs/play-convention-tr106-v0.407.md）: スタジアムが入れかわって最大HP がのっているダメージ以下に下がったポケモンを、スタジアムを出したすぐあとに「きぜつ」させる（MH1）プレイ用の続行規約
PC-STADIUM-REPLACED-KNOCKOUT@1（開発用の集合 CS-KYUURA-PLAY-TR106@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.401.md の M2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.state import Phase
from tests import helpers as H
from tests import test_play_convention_tr61_v0_352 as T61
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

MH1, HIDEOUT, ROUGH, NARROW = "UNRESOLVED_MAX_HP_DROP", "neo3-057", "neo4-110", "PMCG5-070"  # ロケット団のアジト・でこぼこジム・せまいジム
DARK = {"card": "PMCG4-046", "evolved_from": "PMCG4-045"}  # わるいラッタ（HP50）
knocked, finish = T61.knocked, T61.finish


def board(key, mine=60, theirs=None, bench=(H.CHANSEY,), other_bench=(H.CHANSEY,), hand=(ROUGH,)):
    """アジトのある場で、プレイヤー 0 が別のスタジアムを出せる番。ダメージ ``mine`` のわるいラッタと、``theirs`` があれば相手のわるいラッタ。"""
    state = H.build_test_state([{"active": {**DARK, "damage": mine}, "bench": list(bench), "hand": [HIDEOUT, *hand]},
                                {"active": H.CHANSEY if theirs is None else {**DARK, "damage": theirs}, "bench": list(other_bench)}], turn_number=7)
    return state, key


def ready(key, **kw):
    """先にダメージを 0 にしてアジトを出し、そのあとダメージをのせた状態。"""
    state, key = board(key, **kw)
    damages = [p.active.damage for p in state.players]
    for p in state.players:
        p.active.damage = 0
    state = apply_command(under(state, key), PlayTrainer(0, H.uids(state, 0, "hand", HIDEOUT)[0]))
    for p, damage in zip(state.players, damages):
        p.active.damage = damage
    return state


def play(state, card=ROUGH):
    return PlayTrainer(0, H.uids(state, 0, "hand", card)[0])


class StadiumReplacedTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 106, "0.407.0", "PC-STADIUM-REPLACED-KNOCKOUT", (MH1,)
    PATHS, DOC, SHEET, CARDS = ("stadium_replaced",), "play-convention-tr106-v0.407", "play-stop-decision-sheet-v0.401.md", (HIDEOUT, ROUGH)

    def stops(self):
        return [("own", ready, play(ready(tr(106))), MH1), ("both", lambda k: ready(k, theirs=50), play(ready(tr(106), theirs=50)), MH1)]

    def test_own_pokemon(self):
        state = ready(tr(106))
        done = apply_command(state, play(state))
        self.assertEqual(knocked(done), [(0, DARK["card"], "trainer", False)])
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["target_owner"], done.cards[record["card"]].card_id), (0, 0, HIDEOUT))
        self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 1))
        self.audited(done)
        after = finish(done)
        self.assertEqual((after.phase, after.current_player, after.turn_number, len(after.players[1].prizes), after.cards[after.players[0].active.card].card_id), (Phase.MAIN, 0, 7, 5, H.CHANSEY))
        self.audited(after)

    def test_the_opponents_pokemon_and_both(self):
        state = ready(tr(106), mine=0, theirs=50)
        done = finish(apply_command(state, play(state)))
        self.assertEqual((knocked(done), done.current_player, len(done.players[0].prizes)), ([(1, DARK["card"], "trainer", False)], 0, 5))
        self.audited(done)
        state = ready(tr(106), theirs=50)
        done = apply_command(state, play(state))
        self.assertEqual(sorted(k[0] for k in knocked(done)), [0, 1])
        self.audited(done)
        after = done
        while after.decision.kind != "promote_active":
            after = apply_command(after, ResolveDecision(after.decision.player, after.decision.id, after.decision.options[:1]))
            self.audited(after)
        self.assertEqual(after.decision.player, 1)  # 番でないプレイヤーから出す
        after = finish(after)
        self.assertEqual(([len(p.prizes) for p in after.players], after.phase, after.current_player), ([5, 5], Phase.MAIN, 0))
        self.audited(after)
        state = ready(tr(106), mine=0, theirs=50, other_bench=())
        won = finish(apply_command(state, play(state)))
        self.assertEqual((won.phase, won.result.winner), (Phase.GAME_OVER, 0))

    def test_other_cases_are_unchanged(self):
        for name, kw, card in (("low", {"mine": 40}, ROUGH), ("same", {"hand": (HIDEOUT,)}, HIDEOUT)):
            with self.subTest(name=name):
                logs = []
                for n in (105, 106):
                    state = ready(tr(n), **kw)
                    logs.append([dict(e) for e in apply_command(state, play(state, card)).log])
                self.assertEqual(*logs)

    def test_a_decision_on_placing_still_stops(self):
        state = ready(tr(106), bench=(H.RATTATA,) * 5, hand=(NARROW,))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, play(state, NARROW))
        self.assertEqual(caught.exception.code, MH1)

    def game(self):
        """正式な対戦開始からの局: 60 ダメージを受けたわるいラッタの前に、相手が「でこぼこジム」を出して、アジトがなくなる。"""
        g = Game((deck({"PMCG4-045": 4, "PMCG4-046": 4, HIDEOUT: 4, H.CHANSEY: 4}), deck({H.RATTATA: 4, ROUGH: 4})),
                 (("PMCG4-045", "PMCG4-046", HIDEOUT, H.CHANSEY), (H.RATTATA, ROUGH)), conventions="CS-KYUURA-PLAY-TR106@1")
        g.place(0, "PMCG4-045", (H.CHANSEY,)).place(1, H.RATTATA).start().trainer(0, HIDEOUT).end().attach(1).end().evolve(0, "PMCG4-046").end()
        for _ in range(3):
            g.do(UseAttack(1, 0)).end()
        self.assertEqual((g.active(0).damage, g.state.current_player), (60, 1))
        return g.trainer(1, ROUGH).answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual((knocked(done), len(records(done, self.CONV))), ([(0, DARK["card"], "trainer", False)], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        state = ready(tr(106), theirs=50)
        both, one = apply_command(state, play(state)), self.game()
        at = lambda log: position(log, convention=self.CONV)
        for label, done, change in (("player", one, lambda log: log[at(log)].update(player=0)), ("owner", one, lambda log: log[at(log)].update(target_owner=1)), ("card", one, lambda log: log[at(log)].update(card=0)),
                                    ("not_knocked", one, lambda log: log.pop(position(log, kind="knock_out"))), ("no_stadium", one, lambda log: log.pop(position(log, kind="stadium_discarded"))),
                                    ("one_record", both, lambda log: log.pop(at(log))), ("same_pokemon", both, lambda log: log[at(log)].update(pokemon_id=log[at(log) - 1]["pokemon_id"]))):
            with self.subTest(label=label):
                self.assertEqual(s2a_problems(done), [])
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
