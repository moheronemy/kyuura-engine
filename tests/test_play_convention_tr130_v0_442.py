"""v0.442（docs/play-convention-tr130-v0.442.md）: 「ぱっときえる」を使ったポケモンについているトレーナーカードは、トラッシュする（VH1）プレイ用の続行規約
PC-VANISH-OTHER-ATTACHED-DISCARDED@1（開発用の集合 CS-KYUURA-PLAY-TR130@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.test_field_energy_card_counts_v0_111 import with_role
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

VH1, P, GASTLY, ESP, DEFENDER, LAPRAS, F = "UNRESOLVED_VANISH_OTHER_ATTACHED", H.PSYCHIC, "GD6-005", "PMCG6-087", "PMCG1-079", "SI-018", "PMCG1-102"
VANISH, TURN = UseAttack(0, 1), 7


def board(key, trainers=(ESP,), defender=H.CHANSEY):
    state = H.build_test_state([{"active": {"card": GASTLY, "energy": [P, P], "trainers": [(card, TURN) for card in trainers]}, "bench": [H.RATTATA]}, {"active": defender, "bench": [H.RATTATA]}], turn_number=TURN)
    return under(state, key)


class VanishAttachedTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 130, "0.442.0", "PC-VANISH-OTHER-ATTACHED-DISCARDED", (VH1,)
    DOC, SHEET, CARDS = "play-convention-tr130-v0.442", "play-stop-decision-sheet-v0.437.md", (GASTLY, ESP)

    def stops(self):
        return [("esp", board, VANISH, VH1), ("pluspower", lambda key: board(key, (H.PLUSPOWER,)), VANISH, VH1), ("two", lambda key: board(key, (H.PLUSPOWER, DEFENDER)), VANISH, VH1)]

    def test_trainers_are_discarded_and_the_rest_returns(self):
        for trainers, damage in (((ESP,), 30), ((H.PLUSPOWER,), 40), ((DEFENDER,), 30), ((H.PLUSPOWER, DEFENDER), 40)):
            with self.subTest(trainers=trainers):
                state = board(tr(130), trainers, LAPRAS)
                gastly = state.players[0].active
                attached = [t.card for t in gastly.trainers]
                done = apply_command(state, VANISH)
                self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], [damage])
                self.assertTrue({gastly.card, *gastly.energy} <= set(done.players[0].hand))
                self.assertEqual([uid for uid in done.players[0].discard if uid in attached], attached)
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["processed"]), (0, f"{GASTLY}#1", gastly.pokemon_id, len(trainers)))
                self.assertEqual(done.decision.kind, "promote_active")
                self.audited(done)

    def test_knocked_out_pokemon_does_not_return(self):
        """R団のエビワラーの「クロスカウンター」の「おもて」で残りHPがなくなったら、手札にもどさない（トラッシュの規約も当てない）。"""
        done = apply_command(H.with_coin_results(self.countered(), H.CoinSide.HEADS), VANISH)
        self.assertEqual(records(done, self.CONV), [])
        self.assertNotIn("return_in_play_to_hand", [e["kind"] for e in done.log])
        self.assertIn("knock_out", [e["kind"] for e in done.log])
        self.audited(done)

    def countered(self):
        state = H.build_test_state([{"active": {"card": GASTLY, "energy": [P, P]}, "bench": [H.RATTATA], "hand": [H.PLUSPOWER], "deck": [P] * 5},
                                    {"active": {"card": H.ROCKETS_HITMONCHAN, "energy": [F]}, "bench": [H.RATTATA], "deck": [P] * 5}], turn_number=TURN + 1, current_player=1)
        state = apply_command(under(state, tr(130)), UseAttack(1, 0))
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.PLUSPOWER)[0]))
        return state if state.decision is None else apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))

    def test_a_pokemon_attached_as_energy_is_unchanged(self):
        """［エネエネ］のマルマインのカードは、場ではエネルギーカードとしてあつかうので、今までどおり手札にもどる。"""
        state = with_role(H.build_test_state([{"active": {"card": GASTLY, "energy": [H.BUZZAP_ELECTRODE, P, P]}, "bench": [H.RATTATA]}, {"active": LAPRAS, "bench": [H.RATTATA]}], turn_number=TURN), 0, "active", H.BUZZAP_ELECTRODE)
        done = [apply_command(under(state, tr(n)), VANISH) for n in (129, 130)]
        self.assertEqual(*[[dict(e) for e in d.log] for d in done])
        self.assertIn(state.players[0].active.energy[0], done[1].players[0].hand)

    def test_energy_only_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(board(tr(n), ()), VANISH).log] for n in (129, 130)]
        self.assertEqual(*logs)

    def game(self):
        """正式な対戦開始からの局: 「ナツメのESP」をつけた番に「ぱっときえる」を使う。"""
        g = Game((deck({GASTLY: 4, ESP: 4, P: 30}), deck({H.CHANSEY: 4})), ((GASTLY, GASTLY, ESP, P, P), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR130@1")
        g.place(0, GASTLY, (GASTLY,)).place(1, H.CHANSEY).start().attach(0, P).end(2)
        while g.active(0) is not None and len(g.active(0).energy) < len(g.state.card_def(g.active(0).card).attacks[1].cost):
            g.attach(0, P).end(2)
        g.do(PlayTrainer(0, g.uid(0, ESP))).answer((g.active(0).pokemon_id,))
        return g.do(UseAttack(0, 1)).answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(130)), VANISH)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("count", lambda log: log[at(log)].update(processed=2)), ("dropped", lambda log: log.pop(at(log))),
                              ("not_discarded", lambda log: log.pop(at(log) + 1)), ("reason", lambda log: log[at(log) + 1].update(reason="attack")), ("not_returned", lambda log: log.pop(at(log) + 2))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
