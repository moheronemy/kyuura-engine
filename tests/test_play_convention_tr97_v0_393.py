"""v0.393（docs/play-convention-tr97-v0.393.md）: ［へんしん］のメタモンは、「炎」「雷」などのエネルギーカードをトラッシュするワザで、どの色のカードでも選べる（TE1）プレイ用の続行規約
PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS@1（開発用の集合 CS-KYUURA-PLAY-TR97@1。v0.330 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import IllegalActionError, ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr28_v0_275 as T28
from tests import test_play_convention_tr51_v0_330 as T51
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TE1, P, R, L, HD, TL = T28.TE1, H.PSYCHIC, H.FIRE, H.LIGHTNING, H.CoinSide.HEADS, H.CoinSide.TAILS
CHARIZARD, RAPIDASH, PONYTA = "neo4-025", "QSG-011", "PMCG4-013"  # ひかるリザードン（しゃくねつのほのお）・ギャロップ（かえんじごく）
OPPONENTS = {"scorching": {"card": CHARIZARD}, "inferno": {"card": RAPIDASH, "evolved_from": "ES3-011"}}


def board(name, key, energy=(P,) * 6, *sides):
    state = H.build_test_state([{"active": {"card": H.DITTO, "energy": list(energy)}, "bench": [H.RATTATA]}, {"active": dict(OPPONENTS[name]), "bench": [H.CHANSEY]}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD,))), key)


def answer(state, *choices):
    return apply_command(state, ResolveDecision(0, state.decision.id, choices))


def dealt(state):
    return [e["amount"] for e in state.log if e["kind"] == "damage" and e["player"] == 1]


class DiscardsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 97, "0.393.0", "PC-TRANSFORM-ENERGY-ANY-COLOR-DISCARDS", (TE1,), T51.MixedCostTest.CONV
    PATHS = ("extra_energy_damage_mixed", "discard_each_type", "optional_discard_bonus")
    DOC, SHEET, CARDS = "play-convention-tr97-v0.393", "play-stop-decision-sheet-v0.389.md", (CHARIZARD, RAPIDASH, H.DITTO)

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), UseAttack(0, 0), TE1) for name in OPPONENTS]

    def test_one_card_for_each_color(self):
        state = apply_command(board("scorching", tr(97)), UseAttack(0, 0))
        energy = tuple(state.players[0].active.energy)
        self.assertEqual((state.decision.options, state.decision.min_choices, state.decision.max_choices), (energy, 1, 1))
        first = answer(state, energy[2])
        self.assertEqual(first.decision.options, tuple(uid for uid in energy if uid != energy[2]))
        with self.assertRaises(IllegalActionError):
            answer(first, energy[2])
        self.audited(first)
        done = answer(first, energy[0])
        self.assertEqual([e["energy"] for e in done.log if e["kind"] == "discard_energy"], [energy[0], energy[2]])
        self.assertEqual((dealt(done), len(done.players[0].active.energy)), ([100], 4))
        self.assertEqual([(r["element"], r["energy_type"]) for r in records(done, self.CONV)], [("discard_each_type", "fire"), ("discard_each_type", "lightning")])
        self.audited(done)

    def test_up_to_two_cards(self):
        for count in (0, 1, 2):
            with self.subTest(count=count):
                state = apply_command(board("inferno", tr(97)), UseAttack(0, 0))
                self.assertEqual((len(state.decision.options), state.decision.min_choices, state.decision.max_choices), (6, 0, 2))
                self.audited(state)
                done = answer(state, *state.decision.options[:count])
                self.assertEqual((dealt(done), len(done.players[0].active.energy)), ([10 + 20 * count], 6 - count))
                (record,) = records(done, self.CONV)
                self.assertEqual((record["source"], record["element"], record["energy_type"]), (f"{RAPIDASH}#0", "optional_discard_bonus", "fire"))
                self.audited(done)

    def test_mixed_cards(self):
        """「炎」と「超」がまじるとき: どのカードも、どちらの色としても選べる。"""
        state = apply_command(board("scorching", tr(97), (R, L, P, P, P)), UseAttack(0, 0))
        self.assertEqual(len(state.decision.options), 5)
        self.assertEqual(len(answer(state, state.players[0].active.energy[1]).decision.options), 4)

    def test_only_the_color_is_unchanged(self):
        logs = []
        for n in (96, 97):
            state = apply_command(board("inferno", tr(n), (R,) * 3), UseAttack(0, 0))
            logs.append([dict(e) for e in answer(state, *state.decision.options[:2]).log])
        self.assertEqual(*logs)
        self.assertNotIn("convention_applied", [e["kind"] for e in logs[1]])

    def test_special_energy_still_stops(self):
        for name in OPPONENTS:
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(board(name, tr(97), (P,) * 5 + (H.DOUBLE_COLORLESS_ENERGY,)), UseAttack(0, 0))
            self.assertEqual(caught.exception.code, TE1)

    def test_earlier_sites_are_the_same(self):
        name = lambda log: [{k: v for k, v in e.items() if k != "convention"} for e in log]
        for make in (*(lambda n, scene=scene: T28.played(scene, tr(n))[1] for scene in T28.SCENES), lambda n: apply_command(T51.board(tr(n)), UseAttack(0, 0))):
            done = [make(n) for n in (96, 97)]
            self.assertEqual(name(done[0].log), name(done[1].log))
            self.assertEqual(len(records(done[1], self.CONV)), 1)

    def test_from_the_start(self):
        g = Game((deck({H.DITTO: 4, P: 40}), deck({CHARIZARD: 1, H.CHANSEY: 4})), ((H.DITTO, P), (CHARIZARD,)), conventions="CS-KYUURA-PLAY-TR97@1")
        g.place(0, H.DITTO).place(1, CHARIZARD).start()
        for _ in range(5):
            g.attach(0, P).end(2)
        g.state = H.with_coin_results(g.state, TL)
        g.do(UseAttack(0, 0)).answer_all()
        self.assertEqual((len([e for e in g.state.log if e["kind"] == "discard_energy"]), dealt(g.state)), (2, [100]))
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        self.assertTrue(log_problems(rewritten(g.state, lambda log: [log.pop(position(log, convention=self.CONV)) for _ in range(2)])))

    def test_audit_detects_tampering(self):
        state = apply_command(board("inferno", tr(97)), UseAttack(0, 0))
        done = answer(state, *state.decision.options[:2])
        at = lambda log: position(log, convention=self.CONV)
        self.assertEqual(s2a_problems(done), [])
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{RAPIDASH}#1")),
                              ("other_color", lambda log: log[at(log)].update(energy_type="metal")), ("other_element", lambda log: log[at(log)].update(element="coins")),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)])))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
