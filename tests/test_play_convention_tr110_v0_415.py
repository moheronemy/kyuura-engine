"""v0.415（docs/play-convention-tr110-v0.415.md）: ［すごいへんしん］で、タケシのキュウコンを選べる。写した［ばける］は使えない（SV3 の一部）プレイ用の続行規約
PC-COPIED-CHANGING-POWERS-NOT-USABLE@1（開発用の集合 CS-KYUURA-PLAY-TR110@1。v0.395 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.410.md の N2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr93_v0_387 as T93
from tests import test_play_convention_tr99_v0_395 as T99
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

SV3, HD, F, SUPER = "UNRESOLVED_SUPER_TRANSFORM_COPIED_POWER", H.CoinSide.HEADS, H.FIRE, "ES2-032"
NINETALES, VULPIX = "PMCG5-019", "PMCG5-018"  # タケシのキュウコン（ばける。HP 70）・タケシのロコン


def choosing(key, hand=(H.WARTORTLE,), foe_hand=(H.WARTORTLE,)):
    """［すごいへんしん］のコインが「おもて」で、変身のもとを選ぶ決定を待つ状態。タケシのキュウコンは、相手のベンチ。"""
    fox = {"card": NINETALES, "evolved_from": VULPIX, "played_turn": 2, "evolved_turn": 4}
    state = H.build_test_state([{"active": {"card": SUPER, "energy": [F, F]}, "bench": [H.RATTATA], "hand": list(hand)}, {"active": H.CHANSEY, "bench": [fox], "hand": list(foe_hand)}],
                               current_player=0, turn_number=7)
    state = under(state, key)
    return apply_command(H.with_coin_results(state, HD), UsePokemonPower(0, state.players[0].active.pokemon_id, 0))


def choose(state):
    return apply_command(state, ResolveDecision(0, state.decision.id, (state.players[1].bench[0].pokemon_id,)))


class CopiedShapeshiftTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 110, "0.415.0", "PC-COPIED-CHANGING-POWERS-NOT-USABLE", (SV3,), T99.SameDittoTest.CONV
    PATHS = (*T99.SameDittoTest.PATHS, "copied_super_shapeshift")
    DOC, SHEET, CARDS = "play-convention-tr110-v0.415", "play-stop-decision-sheet-v0.410.md", (SUPER, NINETALES)

    def stops(self):
        sample = choosing(tr(109))
        return [("bench", choosing, ResolveDecision(0, sample.decision.id, (sample.players[1].bench[0].pokemon_id,)), SV3)]

    def test_takes_the_form_but_cannot_use_the_power(self):
        done = choose(choosing(tr(110)))
        ditto, source = done.players[0].active, done.players[1].bench[0]
        self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto), E.current_form(done, ditto).kind), (NINETALES, 70, E.FORM_SUPER_TRANSFORM))
        self.assertEqual([(e["player"], e["pokemon_id"], e["target"]) for e in records(done, self.CONV)], [(0, ditto.pokemon_id, source.pokemon_id)])
        self.audited(done)
        with self.assertRaises(IllegalActionError) as caught:
            apply_command(done, UsePokemonPower(0, ditto.pokemon_id, 0, card=source.card))
        self.assertEqual(caught.exception.code, "EVOLUTION_PREVENTED")
        hit = apply_command(done, UseAttack(0, 0))  # 写した「おにび」（炎炎）30
        self.assertEqual([dict(e["steps"])["1 基本となる計算"] for e in hit.log if e["kind"] == "damage"], [30])
        self.assertEqual(len(records(hit, self.CONV)), 1)
        self.audited(hit)

    def test_the_source_using_the_power_still_stops(self):
        """もとのタケシのキュウコンが［ばける］で進化カードをのせる場面（SV2）は、止まったまま。"""
        state = apply_command(choose(choosing(tr(110))), EndTurn(0))
        with self.assertRaises(UnsupportedError) as caught:
            after = apply_command(state, UsePokemonPower(1, state.players[1].bench[0].pokemon_id, 0))
            apply_command(after, ResolveDecision(1, after.decision.id, after.decision.options[:1]))
        self.assertEqual(caught.exception.code, "UNRESOLVED_SUPER_TRANSFORM_SOURCE_CHANGE")

    def test_earlier_scenes_are_the_same(self):
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        for make in (lambda n: T93.choose(T93.choosing(tr(n))), lambda n: T93.choose(T99.choosing(tr(n)))):
            done = [make(n) for n in (109, 110)]
            self.assertEqual(name(done[0]), name(done[1]))
            self.assertEqual(len(records(done[1], self.CONV)), 1)
            self.audited(done[1])
        other = [T93.choose(T99.choosing(tr(n)), 1) for n in (109, 110)]
        self.assertEqual(*[[dict(e) for e in state.log] for state in other])

    def test_from_the_start(self):
        g = Game((deck({SUPER: 4, F: 12}), deck({VULPIX: 4, NINETALES: 4})), ((SUPER, F), (VULPIX, NINETALES)), conventions="CS-KYUURA-PLAY-TR110@1")
        g.place(0, SUPER).place(1, VULPIX).start().end(3).evolve(1, NINETALES).end()
        g.state = H.with_coin_results(g.state, HD)
        done = g.do(UsePokemonPower(0, g.active(0).pokemon_id, 0)).answer((g.active(1).pokemon_id,)).end(2).state
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = choose(choosing(tr(110)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        pid = done.players[0].active.pokemon_id
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("other_source", lambda log: log[at(log)].update(target=99)), ("no_record", lambda log: log.pop(at(log))),
                              ("used", lambda log: log.append({"kind": "pokemon_power", "turn": 7, "player": 0, "pokemon_id": pid, "power": "ばける"}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
