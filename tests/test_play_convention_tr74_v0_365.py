"""v0.365（docs/play-convention-tr74-v0.365.md）: ［へんしん］のメタモンは、タケシのキュウコンの姿になっても、写した［ばける］を使えない（TF1）プレイ用の続行規約
PC-COPIED-SHAPESHIFT-NOT-USABLE@1（開発用の集合 CS-KYUURA-PLAY-TR74@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J12 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, IllegalActionError, Retreat, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TF1, DITTO, NINETALES, VULPIX, F = "UNRESOLVED_TRANSFORM_COPIED_POWER", "PMCG3-042", "PMCG5-019", "PMCG5-018", H.FIRE


def board(key, energy=(F, F), hand=(), ditto_hand=(H.WARTORTLE,), powerful=NINETALES):
    """プレイヤー 0 が、バトル場のコラッタを、控えのタケシのキュウコンと入れ替えられる番。相手のバトル場はメタモン。"""
    lower = {"evolved_from": VULPIX, "played_turn": 1, "evolved_turn": 3} if powerful == NINETALES else {}
    return under(H.build_test_state([{"active": H.RATTATA, "bench": [{"card": powerful, **lower}, H.CHANSEY], "hand": list(hand)},
                                     {"active": {"card": DITTO, "energy": list(energy)}, "bench": [H.CHANSEY], "hand": list(ditto_hand)}], turn_number=5), key)


def flee(state, to=0):
    return Retreat(0, (), state.players[0].bench[to].card)


class CopiedShapeshiftTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 74, "0.365.0", "PC-COPIED-SHAPESHIFT-NOT-USABLE", (TF1,)
    PATHS, DOC, SHEET, CARDS = ("copied_shapeshift",), "play-convention-tr74-v0.365", "play-stop-decision-sheet-v0.349.md", (DITTO, NINETALES)

    def stops(self):
        return [("retreat", board, flee(board(tr(74))), TF1)]

    def test_takes_the_form_but_cannot_use_the_power(self):
        state = board(tr(74))
        done = apply_command(state, flee(state))
        ditto, source = done.players[1].active, done.players[0].active
        self.assertEqual((E.form_def(done, ditto).id, E.max_hp(done, ditto)), (NINETALES, 70))
        (record,) = records(done, self.CONV)
        self.assertEqual([record[k] for k in ("player", "pokemon_id", "target")], [1, ditto.pokemon_id, source.pokemon_id])
        self.audited(done)
        turn = apply_command(done, EndTurn(0))
        with self.assertRaises(IllegalActionError) as caught:
            apply_command(turn, UsePokemonPower(1, ditto.pokemon_id, 0, card=source.card))
        self.assertEqual(caught.exception.code, "EVOLUTION_PREVENTED")
        hit = apply_command(turn, UseAttack(1, 0))  # 写した「おにび」（炎炎）30
        self.assertEqual([dict(e["steps"])["1 基本となる計算"] for e in hit.log if e["kind"] == "damage"], [30])
        self.assertEqual(len(records(hit, self.CONV)), 1)  # 同じ組が続くあいだは、記録は 1 つ
        self.audited(hit)

    def test_the_owner_can_still_use_the_power(self):
        """本物のタケシのキュウコンが［ばける］で進化カードをのせると、メタモンの姿は今までどおり決まらない（TF2）。"""
        state = board(tr(74), hand=(H.WARTORTLE,))
        done = apply_command(state, flee(state))
        with self.assertRaises(UnsupportedError) as caught:
            after = apply_command(done, UsePokemonPower(0, done.players[0].active.pokemon_id, 0))
            from kyuura_engine import ResolveDecision

            apply_command(after, ResolveDecision(0, after.decision.id, after.decision.options[:1]))
        self.assertEqual(caught.exception.code, "UNRESOLVED_TRANSFORM_MODIFIED_DEFENDER")

    def test_other_powers_are_unchanged(self):
        """ほかのポケモンを出すときは、1 つ前の集合と同じログ。特殊能力を消す力（かがくへんかガス）を写す場面は、この集合でも止まる。"""
        logs = []
        for n in (73, 74):
            state = board(tr(n))
            logs.append([dict(e) for e in apply_command(state, flee(state, 1)).log])
        self.assertEqual(*logs)
        muk = under(H.build_test_state([{"active": H.RATTATA, "bench": [{"card": H.MUK, "evolved_from": H.GRIMER, "played_turn": 1, "evolved_turn": 3}]}, {"active": DITTO, "bench": [H.CHANSEY]}],
                                       turn_number=5), tr(74))
        errors = []
        try:
            apply_command(muk, flee(muk))
        except UnsupportedError as error:
            errors.append(error.code)
        self.assertIn(errors, ([], [TF1]))  # かがくへんかガスで［へんしん］が消えるなら、姿は変わらない

    def test_log_audit_from_the_start(self):
        g = Game((deck({VULPIX: 4, NINETALES: 4}), deck({DITTO: 4, F: 8})), ((VULPIX, NINETALES), (DITTO, F)), conventions="CS-KYUURA-PLAY-TR74@1")
        g.place(0, VULPIX).place(1, DITTO).start().end().attach(1, F).end().evolve(0, NINETALES)
        done = g.end(3).state
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        state = board(tr(74))
        done = apply_command(state, flee(state))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: log[position(log, convention=self.CONV)]
        pid = done.players[1].active.pokemon_id
        for label, change in (("other_player", lambda log: at(log).update(player=0)), ("own_source", lambda log: at(log).update(target=pid)), ("other_pokemon", lambda log: at(log).update(pokemon_id=done.players[0].active.pokemon_id)),
                              ("used", lambda log: log.append({"kind": "pokemon_power", "turn": 6, "player": 1, "pokemon_id": pid, "power": "ばける"}))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
