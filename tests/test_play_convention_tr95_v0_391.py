"""v0.391（docs/play-convention-tr95-v0.391.md）: ピクシーの「ゆびをふる」は、相手のどのワザも必要な条件がたりなければ使えない（HC9）プレイ用の続行規約
PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS@1（開発用の集合 CS-KYUURA-PLAY-TR95@1。v0.385 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import IllegalActionError, UnsupportedError, UseAttack, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import diagnostics as D
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr69_v0_360 as T69
from tests import test_play_convention_tr82_v0_376 as T82
from tests import test_play_convention_tr91_v0_385 as T91
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.helpers import apply_kernel
from tests.log_audit import log_problems, observation_problems, s2a_problems
from tests.test_legal_actions_u7_4 import attack_stages

HC9, CLEFAIRY, CLEFABLE, LUGIA = T69.HC9, T69.CLEFAIRY, T69.CLEFABLE, "neo1-072"
W, P, R, L = H.WATER, H.PSYCHIC, H.FIRE, H.LIGHTNING
LACKING = "COPIED_ATTACK_CONDITIONS"


def board(key, energy=(W, P, W), opponent=LUGIA, card=CLEFABLE):
    active = {"card": card, "energy": list(energy), **({"evolved_from": CLEFAIRY} if card == CLEFABLE else {})}
    return under(H.build_test_state([{"active": active, "bench": [H.RATTATA]}, {"active": opponent, "bench": [H.CHANSEY]}], turn_number=7), key)


def use(state):
    index = 0 if state.cards[state.players[0].active.card].card_id == CLEFABLE else 1
    return T69.finish(apply_command(state, UseAttack(0, index)))


class RequirementsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 95, "0.391.0", "PC-COPIED-ATTACK-FOLLOWS-BOTH-TEXTS", (HC9,), "PC-COPIED-ATTACK-FOLLOWS-ITS-TEXT"
    PATHS = ("return_to_hand_without_card", "bench_full", "sketch_mirror_move", "requirements_lacking")
    DOC, SHEET, CARDS = "play-convention-tr95-v0.391", "play-stop-decision-sheet-v0.389.md", (CLEFABLE, LUGIA)

    def test_strict_and_previous_sets_still_stop(self):
        """規約がなければ HC9。規約があれば、どの先読みの方法でも、使えない（状態は変わらない）。"""
        for key, kind, code in (((("CS-KYUURA-CURRENT", 1)), UnsupportedError, HC9), (tr(94), UnsupportedError, HC9), (tr(95), IllegalActionError, LACKING)):
            for mode in (None, *PREFLIGHT_MODES):
                with self.subTest(key=key, mode=mode):
                    state = board(key)
                    before = snap(state)
                    with self.assertRaises(kind) as caught:
                        apply_command(state, UseAttack(0, 0)) if mode is None else apply_kernel(state, UseAttack(0, 0), preflight=mode)
                    self.assertEqual((caught.exception.code, snap(state)), (code, before))

    def test_hosted_game_accepts_only_in_the_new_set(self):
        """対戦の入口: 停止コードではなく、使えないワザとして断る。番は続き、ほかのワザを使える。"""
        for n, code in ((94, HC9), (95, LACKING)):
            game = A.HostedGame(board(tr(n)))
            result = game.submit(UseAttack(0, 0), submitter=0)
            self.assertEqual((result.outcome, result.diagnosis.diagnostic_id), (D.REJECTED, code))
            self.assertEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)

    def test_cards_attached_is_unchanged(self):
        logs = [[dict(e) for e in use(board(tr(n), (R, W, L))).log] for n in (94, 95)]
        self.assertEqual(*logs)
        self.assertIn("copy_attack", [e["kind"] for e in logs[1]])

    def test_the_same_form_of_discard(self):
        """「はがしてすてる」ワザ（リザードの「かえんほうしゃ」）も、カードがなければ選べない。条件のない「きりさく」だけを選べる。"""
        charmeleon = {"card": "PMCG1-017", "evolved_from": H.CHARMANDER}
        found = []
        for n in (94, 95):
            decision = apply_command(board(tr(n), opponent=charmeleon), UseAttack(0, 0)).decision
            found.append((decision.options, decision.context_value("unresolved_choices", ())))
        self.assertEqual(found, [((0, 1), (1,)), ((0,), ())])
        logs = [[dict(e) for e in use(board(tr(n), (R, W, W), charmeleon)).log] for n in (94, 95)]
        self.assertEqual(*logs)
        done = use(board(tr(95), opponent=charmeleon))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "source", "copied", "pokemon_id")], [0, f"{CLEFABLE}#0", "PMCG1-017#1", done.players[0].active.pokemon_id])
        self.audited(done)
        at = position(done.log, convention=self.CONV)
        for change in (lambda log: log[at].update(player=1), lambda log: log[at].update(source=f"{CLEFAIRY}#1"), lambda log: log[at].update(pokemon_id=99),
                       lambda log: log[position(log, kind="copy_attack")].update(copied="PMCG1-017#1")):
            self.assertTrue(s2a_problems(rewritten(done, change)))

    def test_the_text_without_requirements_is_unchanged(self):
        """条件を書かないピッピの「ゆびをふる」は使える（トラッシュできないので、ダメージはない）。"""
        logs = [[dict(e) for e in use(board(tr(n), card=CLEFAIRY)).log] for n in (94, 95)]
        self.assertEqual(*logs)
        self.assertNotIn("damage", [e["kind"] for e in logs[1]])

    def test_from_the_start(self):
        """はじめからの局: ピクシーが「かえんほうしゃ」を選べず、「きりさく」を写す。"""
        g = Game((deck({CLEFAIRY: 4, CLEFABLE: 4}), deck({H.CHARMANDER: 4, "PMCG1-017": 4})), ((CLEFAIRY, CLEFABLE, W), (H.CHARMANDER, "PMCG1-017")), conventions="CS-KYUURA-PLAY-TR95@1")
        g.place(0, CLEFAIRY).place(1, H.CHARMANDER).start().attach(0).end(2).evolve(0, CLEFABLE).attach(0).end().evolve(1, "PMCG1-017").end().attach(0)
        g.do(UseAttack(0, 0)).answer_all().end()
        self.assertEqual(len(records(g.state, self.CONV)), 1)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_the_legal_actions_do_not_list_the_attack(self):
        names = {}
        for n in (94, 95):
            _, stages = attack_stages(board(tr(n)))
            names[n] = [(o["name_ja"], o["processability"]) for o in stages[0]["options"]]
        self.assertEqual([name for name, _ in names[95]], ["ちいさくなる"])
        self.assertIn("ゆびをふる", [name for name, _ in names[94]])

    def test_earlier_paths_are_the_same(self):
        name = lambda log: [{k: v for k, v in e.items() if k != "convention"} for e in log]
        for make in (lambda n: T82.use(T82.board(tr(n))), lambda n: T69.finish(apply_command(T69.board(tr(n)), UseAttack(0, 1))),
                     lambda n: T91.finish(apply_command(T91.board(tr(n)), UseAttack(0, 0)))):
            done = [make(n) for n in (94, 95)]
            self.assertEqual(name(done[0].log), name(done[1].log))
            self.assertEqual(len(records(done[1], self.CONV)), 1)
            self.audited(done[1])


if __name__ == "__main__":
    unittest.main()
