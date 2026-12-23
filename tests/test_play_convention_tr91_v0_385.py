"""v0.385（docs/play-convention-tr91-v0.385.md）: 「スケッチ」で写した「オウムがえし」を、使ったポケモンのワザとして説明どおり使う（HC9 の一部）プレイ用の続行規約
PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT@1（開発用の集合 CS-KYUURA-PLAY-TR91@1。v0.376 の PC-COPIED-ATTACK-FAILS-BY-ITS-TEXT@1 と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K11 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr82_v0_376 as T82
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC9, G, W, DCE = "UNRESOLVED_COPIED_ATTACK", H.GRASS, H.WATER, H.DOUBLE_COLORLESS_ENERGY
SMEARGLE = "neo2-052"  # ドーブル（1: スケッチ）
SOURCE, MIRROR = f"{SMEARGLE}#0", f"{H.PIDGEOTTO}#1"


def board(key):
    """6 番にプレイヤー 1 のピジョンが「オウムがえし」（受けたワザがないので、何も起こらない）を使ったあとの、プレイヤー 0 のドーブルの 7 番。"""
    state = H.build_test_state([{"active": {"card": SMEARGLE, "energy": [DCE]}, "bench": [H.RATTATA]},
                                {"active": {"card": H.PIDGEOTTO, "evolved_from": H.PIDGEY, "energy": [G, G, G]}, "bench": [H.CHANSEY]}], current_player=1, turn_number=6)
    return finish(apply_command(under(state, key), UseAttack(1, 1)))


def finish(state):
    while state.decision is not None:
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
    return state


class SketchMirrorMoveTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 91, "0.385.0", "PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT", (HC9,), T82.PlayTogetherTest.CONV
    PATHS, DOC, SHEET = ("return_to_hand_without_card", "bench_full", "sketch_mirror_move"), "play-convention-tr91-v0.385", "play-stop-decision-sheet-v0.370.md"
    CARDS = (SMEARGLE, H.PIDGEOTTO)

    def stops(self):
        return [("sketch", board, UseAttack(0, 0), HC9)]

    def test_nothing_happens_without_a_received_attack(self):
        state = board(tr(91))
        done = apply_command(state, UseAttack(0, 0))
        pid = state.players[0].active.pokemon_id
        self.assertEqual([(e["player"], e["source"], e["copied"], e["pokemon_id"]) for e in records(done, self.CONV)], [(0, SOURCE, MIRROR, pid)])
        at = position(done.log, convention=self.CONV)
        self.assertEqual([e["kind"] for e in done.log[at:at + 3]], ["convention_applied", "copy_attack", "mirror_move_none"])
        self.assertEqual((done.log[at + 2]["pokemon_id"], done.log[at + 2]["reason"]), (pid, "no_attack"))
        self.assertEqual(([p.active.damage for p in done.players], done.current_player), ([0, 0], 1))
        self.audited(done)

    def test_ordinary_attack_and_earlier_scenes_are_unchanged(self):
        """ふつうのワザ（コラッタの「かみつく」）は 1 つ前の集合と同じログ。v0.376 の場面は、規約の名前のほかは同じログ。"""
        ordinary = []
        for number in (90, 91):
            state = H.build_test_state([{"active": {"card": SMEARGLE, "energy": [DCE]}, "bench": [H.RATTATA]}, {"active": {"card": H.RATTATA, "energy": [G]}, "bench": [H.CHANSEY]}], current_player=1, turn_number=6)
            ordinary.append(apply_command(apply_command(under(state, tr(number)), UseAttack(1, 0)), UseAttack(0, 0)))
        self.assertEqual(*[[dict(e) for e in done.log] for done in ordinary])
        self.assertEqual(records(ordinary[1], self.CONV), [])
        logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T82.use(T82.board(tr(n))).log] for n in (90, 91)]
        self.assertEqual(*logs)
        self.assertEqual(s2a_problems(T82.use(T82.board(tr(91)))), [])

    def test_metronome_still_stops(self):
        state = under(H.build_test_state([{"active": {"card": H.CLEFAIRY, "energy": [W, W, W]}, "bench": [H.RATTATA]},
                                          {"active": {"card": H.PIDGEOTTO, "evolved_from": H.PIDGEY, "energy": [G]}, "bench": [H.CHANSEY]}], turn_number=7), tr(91))
        waiting = apply_command(state, UseAttack(0, 1))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(waiting, ResolveDecision(0, waiting.decision.id, (1,)))
        self.assertEqual(caught.exception.code, HC9)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局。"""
        g = Game((deck({SMEARGLE: 4, H.CHANSEY: 4, DCE: 4}), deck({H.PIDGEY: 4, H.PIDGEOTTO: 4, G: 12})), ((SMEARGLE, H.CHANSEY, DCE), (H.PIDGEY, H.PIDGEOTTO, G, G, G)),
                 conventions="CS-KYUURA-PLAY-TR91@1")
        g.place(0, SMEARGLE, (H.CHANSEY,)).place(1, H.PIDGEY).start().attach(0, DCE).end().attach(1, G).end(2).evolve(1, H.PIDGEOTTO).attach(1, G).end(2).attach(1, G)
        g.do(UseAttack(1, 1)).do(UseAttack(0, 0))
        self.assertEqual(len(records(g.state, self.CONV)), 1)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(91)), UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("no_copy", lambda log: log.pop(at(log) + 1)), ("no_record", lambda log: log.pop(at(log))), ("other_attack", lambda log: log[at(log)].update(copied=f"{H.PIDGEOTTO}#0"))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
