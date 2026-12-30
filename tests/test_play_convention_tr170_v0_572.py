"""v0.572（docs/play-convention-tr170-v0.572.md）: 「まきちらせ!ベトベトガス」で力が消えたら、［すごいへんしん］で変身しているメタモンはもどり、効果が終わっても自動では変身しない（SV4 の一部）プレイ用の
続行規約 PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM@1（開発用の集合 CS-KYUURA-PLAY-TR170@1）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE10 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UnsupportedError, UsePokemonPower, apply_command, check_invariants
from kyuura_engine import effects as E
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

SV4 = "UNRESOLVED_SUPER_TRANSFORM_SUPPRESSED_FORM"
SUPER, GAS, W = "ES2-032", H.GOOP_GAS_ATTACK, H.WATER
SIDE = {"deck": [W] * 8, "prizes": [W] * 3, "bench": [H.MACHOP]}


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))


def board(key, player=0, damage=0, transformed=True, target=H.CHANSEY):
    """プレイヤー 0 のメタモンが、相手の ``target`` に変身した番。``player`` が 1 なら、次の相手の番。ベトベトガスは ``player`` の手札にある。"""
    sides = [{**SIDE, "active": {"card": SUPER, "energy": [W], "damage": damage}}, {**SIDE, "active": target}]
    sides[player] = {**sides[player], "hand": [GAS]}
    state = under(H.build_test_state(sides, turn_number=5), key)
    if transformed:
        ditto = state.players[0].active
        state = apply_command(H.with_coin_results(state, H.CoinSide.HEADS), UsePokemonPower(0, ditto.pokemon_id, 0, card=ditto.card))
        state = answer(state, state.players[1].active.pokemon_id)
    return apply_command(state, EndTurn(0)) if player else state


def gas(state, player=0):
    return PlayTrainer(player, H.uids(state, player, "hand", GAS)[0])


class GoopGasRevertsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 170, "0.572.0", "PC-GOOP-GAS-REVERTS-SUPER-TRANSFORM", (SV4,), None
    PATHS, DOC, SHEET = ("goop_gas",), "play-convention-tr170-v0.572", "play-stop-decision-sheet-v0.562.md"
    CARDS = (SUPER, GAS)

    def stops(self):
        for player in (0, 1):
            state = board(tr(170), player)
            yield player, (lambda key, player=player: board(key, player)), gas(state, player), SV4

    def test_reverts_and_stays(self):
        for player in (0, 1):
            with self.subTest(player=player):
                state = board(tr(170), player)
                ditto = state.players[0].active
                self.assertEqual(state.card_def(E.current_form(state, ditto).card).id, H.CHANSEY)
                after = apply_command(state, gas(state, player))
                self.audited(after)
                me = after.players[0].active
                self.assertEqual((me.super_transform, E.current_form(after, me).card), (None, me.card))
                self.assertEqual([(r["player"], r["pokemon_id"]) for r in records(after, self.CONV)], [(0, ditto.pokemon_id)])
                self.assertEqual([e["reason"] for e in after.log if e["kind"] == "super_transform_reverted"], ["power_suppressed"])
                # 効果が終わっても、自動では変身しない。［すごいへんしん］は、また使える
                for _ in range(2):
                    after = apply_command(after, EndTurn(after.current_player))
                if after.current_player != 0:
                    after = apply_command(after, EndTurn(1))
                self.assertFalse([r for r in after.trainer_effects])
                me = after.players[0].active
                self.assertEqual((me.super_transform, E.current_form(after, me).card), (None, me.card))
                again = apply_command(H.with_coin_results(after, H.CoinSide.HEADS), UsePokemonPower(0, me.pokemon_id, 0, card=me.card))
                again = answer(again, again.players[1].active.pokemon_id)
                self.assertIsNotNone(again.players[0].active.super_transform)
                self.audited(again)

    def test_reverting_can_knock_out(self):
        """メタモンの HP 以上のダメージがのっていれば、もどってきぜつする。"""
        state = board(tr(170))
        ditto = state.players[0].active
        ditto.damage = state.card_def(ditto.card).hp
        self.assertEqual(check_invariants(state), [])
        after = apply_command(state, gas(state))
        self.assertIn("knock_out", [e["kind"] for e in after.log[len(state.log):]])
        self.assertIsNone(after.find_pokemon(ditto.pokemon_id))

    def test_not_transformed_is_the_same(self):
        logs = [[dict(e) for e in apply_command(state, gas(state)).log] for state in (board(tr(n), transformed=False) for n in (169, 170))]
        self.assertEqual(*logs)

    def test_copied_gas_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            board(tr(170), target={"card": H.MUK, "evolved_from": [H.GRIMER], "sleep": True})  # 「ねむり」のあいだは、相手のガスは消えている
        self.assertEqual(caught.exception.code, SV4)

    def test_audit_finds_tampering(self):
        state = board(tr(170))
        done = apply_command(state, gas(state))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("record", lambda log: log.pop(at(log))), ("no_revert", lambda log: log.pop(at(log) + 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
