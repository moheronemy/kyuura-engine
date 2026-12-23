"""v0.395（docs/play-convention-tr99-v0.395.md）: ［すごいへんしん］のメタモンは、もう 1 匹の［すごいへんしん］のメタモンも選べる。力は 1 つだけ持つ（SV3 の一部）プレイ用の続行規約
PC-COPIED-TRANSFORM-POWERS-NOT-USABLE@1（開発用の集合 CS-KYUURA-PLAY-TR99@1。v0.387 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, ResolveDecision, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr93_v0_387 as T93
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

SV3, SUPER, CLASSIC, HD, W = T93.SV3, T93.SUPER, T93.CLASSIC, T93.HD, T93.W


def choosing(key):
    return T93.choosing(key, bench=SUPER)


class SameDittoTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 99, "0.395.0", "PC-COPIED-TRANSFORM-POWERS-NOT-USABLE", (SV3,), T93.CopiedTransformTest.CONV
    PATHS, DOC, SHEET = ("copied_transform", "copied_super_transform"), "play-convention-tr99-v0.395", "play-stop-decision-sheet-v0.389.md"
    CARDS = (SUPER, CLASSIC)

    def stops(self):
        sample = choosing(tr(98))
        return [("bench", choosing, ResolveDecision(0, sample.decision.id, (sample.players[0].bench[0].pokemon_id,)), SV3)]

    def test_the_same_card_with_one_power(self):
        done = T93.choose(choosing(tr(99)))
        ditto, source = done.players[0].active, done.players[0].bench[0]
        self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto), E.current_form(done, ditto).kind), (SUPER, 40, E.FORM_SUPER_TRANSFORM))
        self.assertEqual([slot.card for slot in E.powers_of(done, ditto)], [ditto.card])
        self.assertEqual([(e["player"], e["pokemon_id"], e["target"]) for e in records(done, self.CONV)], [(0, ditto.pokemon_id, source.pokemon_id)])
        self.audited(done)
        for card in (ditto.card, source.card):
            with self.assertRaises(IllegalActionError):  # 同じ番には、もう使えない
                apply_command(done, UsePokemonPower(0, ditto.pokemon_id, 0, card=card))

    def test_the_next_turn(self):
        """次の自分の番に、また使える。ほかのポケモンを選び直せる。"""
        done = T93.choose(choosing(tr(99)))
        later = apply_command(apply_command(done, EndTurn(0)), EndTurn(1))
        self.assertEqual(len(records(later, self.CONV)), 1)
        ditto = later.players[0].active
        again = apply_command(H.with_coin_results(later, HD), UsePokemonPower(0, ditto.pokemon_id, 0))
        self.audited(again)
        changed = T93.choose(again, 1)
        self.assertEqual(E.form_def(changed, changed.players[0].active).id, H.RATTATA)
        self.audited(changed)

    def test_earlier_path_is_the_same(self):
        done = [T93.choose(T93.choosing(tr(n))) for n in (98, 99)]
        self.assertEqual(*[[{k: v for k, v in e.items() if k != "convention"} for e in state.log] for state in done])
        self.assertEqual(len(records(done[1], self.CONV)), 1)
        self.audited(done[1])
        other = [T93.choose(choosing(tr(n)), 1) for n in (98, 99)]
        self.assertEqual(*[[dict(e) for e in state.log] for state in other])

    def test_log_audit_from_the_start(self):
        g = Game((deck({SUPER: 4, W: 12}), deck({H.CHANSEY: 4, H.RATTATA: 4})), ((SUPER, SUPER, W), (H.CHANSEY, H.RATTATA)), conventions="CS-KYUURA-PLAY-TR99@1")
        g.place(0, SUPER, (SUPER,)).place(1, H.CHANSEY, (H.RATTATA,)).start().attach(0, W)
        g.state = H.with_coin_results(g.state, HD)
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((g.state.players[0].bench[0].pokemon_id,)).end(3)
        self.assertEqual(len(records(g.state, self.CONV)), 1)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = T93.choose(choosing(tr(99)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("other_source", lambda log: log[at(log)].update(target=99)), ("no_record", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
