"""v0.387（docs/play-convention-tr93-v0.387.md）: ［すごいへんしん］のメタモンは、［へんしん］のメタモンの姿になっても、写した［へんしん］を使えない（SV3 の一部）プレイ用の続行規約
PC-COPIED-TRANSFORM-NOT-USABLE@1（開発用の集合 CS-KYUURA-PLAY-TR93@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K13 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UnsupportedError, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

SV3, HD, TL, W = "UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER
SUPER, CLASSIC = "ES2-032", "PMCG3-042"  # メタモン（すごいへんしん。HP 40）・メタモン（へんしん。HP 50）


def choosing(key, bench=CLASSIC, side=HD):
    """［すごいへんしん］のコインが「おもて」で、変身のもとを選ぶ決定を待つ状態。"""
    state = H.build_test_state([{"active": {"card": SUPER, "energy": [W]}, "bench": [bench, H.RATTATA]}, {"active": H.CHANSEY, "bench": [H.RATTATA]}], current_player=0, turn_number=7)
    state = under(state, key)
    return apply_command(H.with_coin_results(state, side), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))


def choose(state, index=0):
    pid = state.players[0].bench[index].pokemon_id
    return apply_command(state, ResolveDecision(0, state.decision.id, (pid,)))


class CopiedTransformTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, PATHS = 93, "0.387.0", "PC-COPIED-TRANSFORM-NOT-USABLE", (SV3,), ("copied_transform",)
    DOC, SHEET, CARDS = "play-convention-tr93-v0.387", "play-stop-decision-sheet-v0.370.md", (SUPER, CLASSIC)

    def stops(self):
        sample = choosing(tr(92))
        return [("bench", choosing, ResolveDecision(0, sample.decision.id, (sample.players[0].bench[0].pokemon_id,)), SV3)]

    def test_takes_the_form_of_the_ditto_only(self):
        done = choose(choosing(tr(93)))
        ditto, source = done.players[0].active, done.players[0].bench[0]
        self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto), E.current_form(done, ditto).kind), (CLASSIC, 50, E.FORM_SUPER_TRANSFORM))
        self.assertEqual([(e["player"], e["pokemon_id"], e["target"]) for e in records(done, self.CONV)], [(0, ditto.pokemon_id, source.pokemon_id)])
        self.audited(done)
        later = apply_command(apply_command(done, EndTurn(0)), EndTurn(1))
        self.assertEqual((E.form_def(later, later.players[0].active).id, len(records(later, self.CONV))), (CLASSIC, 1))
        self.audited(later)
        back = apply_command(H.with_coin_results(later, TL), UsePokemonPower(0, ditto.pokemon_id, 0, card=ditto.card))  # 次の自分の番に、また使える。「うら」ならもどる
        self.assertEqual(E.form_def(back, back.players[0].active).id, SUPER)
        self.audited(back)

    def test_other_choices_are_unchanged(self):
        results = [choose(choosing(tr(n)), 1) for n in (92, 93)]
        self.assertEqual(*[[dict(e) for e in done.log] for done in results])
        self.assertEqual(records(results[1], self.CONV), [])
        state = choosing(tr(93), bench=SUPER)
        with self.assertRaises(UnsupportedError) as caught:
            choose(state)
        self.assertEqual(caught.exception.code, SV3)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局。"""
        # 同じ名前のカードは合わせて 4 枚まで
        g = Game((deck({SUPER: 2, CLASSIC: 2, W: 12}), deck({H.CHANSEY: 4, H.RATTATA: 4})), ((SUPER, CLASSIC, W), (H.CHANSEY, H.RATTATA)), conventions="CS-KYUURA-PLAY-TR93@1")
        g.place(0, SUPER, (CLASSIC,)).place(1, H.CHANSEY, (H.RATTATA,)).start().attach(0, W)
        g.state = H.with_coin_results(g.state, HD)
        g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((g.state.players[0].bench[0].pokemon_id,)).end(3)
        self.assertEqual(len(records(g.state, self.CONV)), 1)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = choose(choosing(tr(93)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("other_source", lambda log: log[at(log)].update(target=99)), ("no_record", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
