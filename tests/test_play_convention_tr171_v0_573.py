"""v0.573（docs/play-convention-tr171-v0.573.md）: ポリゴンの「オールクリア」は、ポケモンにかかっている効果（［へんしょく］で変えた色をふくむ）を消し、プレイヤーや場の全体に続く効果は残す（ZC1）
プレイ用の続行規約 PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY@1（開発用の集合 CS-KYUURA-PLAY-TR171@1）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE9 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine.effects import COLORS, type_readings
from kyuura_engine.state import AttackBarrier
from kyuura_engine.cards import EnergyType
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

ZC1, ZC3 = "UNRESOLVED_ALL_CLEAR_OTHER_EFFECTS", "UNRESOLVED_ALL_CLEAR_FOSSIL_IN_PLAY"
POLYGON, VENOMOTH, VENONAT, GAS, WALL, FOSSIL, W = H.POLYGON_PRN, H.VENOMOTH, H.VENONAT, H.GOOP_GAS_ATTACK, H.INVISIBLE_WALL, "PMCG3-046", H.WATER
CLEAR = UseAttack(0, 0)  # ポリゴンの「オールクリア」
SIDE = {"deck": [W] * 8, "prizes": [W] * 3}
MOTH = {"card": VENOMOTH, "evolved_from": [VENONAT]}


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))


def board(key, *cards, moth=None, extra=()):
    """プレイヤー 0 のポリゴンが「オールクリア」を使える 5 番。``cards`` は、先に使うトレーナー。``moth`` は、［へんしょく］で水の色にしたモルフォンの持ち主（1 なら前の番に使った）。"""
    bench = [H.CHANSEY, *extra]
    sides = [{**SIDE, "active": {"card": POLYGON, "energy": [W]}, "bench": bench + [MOTH] * (moth == 0), "hand": list(cards)},
             {**SIDE, "active": MOTH if moth == 1 else H.SQUIRTLE, "bench": [H.CHANSEY, H.SQUIRTLE]}]
    state = under(H.build_test_state(sides, turn_number=4 if moth == 1 else 5, current_player=int(moth == 1)), key)
    if moth is not None:
        user = state.players[1].active if moth else state.players[0].bench[-1]
        state = apply_command(state, UsePokemonPower(moth, user.pokemon_id, 0))
        state = answer(state, COLORS.index(EnergyType.WATER))
    if moth == 1:
        state = apply_command(state, EndTurn(1))
    for card in cards:
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", card)[0]))
    return state


def moth_of(state, player):
    return next(p for p in state.players[player].in_play() if state.cards[p.card].card_id == VENOMOTH)


class AllClearTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 171, "0.573.0", "PC-ALL-CLEAR-POKEMON-EFFECTS-ONLY", (ZC1,), None
    PATHS, DOC, SHEET = (), "play-convention-tr171-v0.573", "play-stop-decision-sheet-v0.562.md"
    CARDS = (POLYGON, VENOMOTH, GAS, WALL)

    def stops(self):
        yield "own_color", lambda key: board(key, moth=0), CLEAR, ZC1
        yield "opponent_color", lambda key: board(key, moth=1), CLEAR, ZC1
        yield "gas", lambda key: board(key, GAS), CLEAR, ZC1
        yield "wall", lambda key: board(key, WALL), CLEAR, ZC1

    def test_changed_color_is_removed(self):
        for owner in (0, 1):
            with self.subTest(owner=owner):
                state = board(tr(171), moth=owner)
                pid = moth_of(state, owner).pokemon_id
                self.assertEqual(moth_of(state, owner).type_shift.color.value, "water")
                done = apply_command(state, CLEAR)
                self.audited(done)
                moth = done.find_pokemon(pid)[1]
                self.assertEqual((moth.type_shift, [c.value for c in type_readings(done, moth)]), (None, ["grass"]))
                self.assertEqual([(e["player"], e["pokemon_id"], e["color"], e["reason"]) for e in done.log if e["kind"] == "type_shift_removed"], [(owner, pid, "water", "cured")])
                self.assertEqual([(r["player"], tuple(r["pokemon_ids"])) for r in records(done, self.CONV)], [(0, (pid,))])

    def test_lasting_field_effects_stay(self):
        for card, kind in ((GAS, "power_suppression"), (WALL, "bench_attack_damage_prevention")):
            with self.subTest(card=card):
                state = board(tr(171), card)
                before = [r for r in state.trainer_effects]
                self.assertEqual([r.kind for r in before], [kind])
                done = apply_command(state, CLEAR)
                self.audited(done)
                self.assertEqual(list(done.trainer_effects), before)
                self.assertEqual([tuple(r["pokemon_ids"]) for r in records(done, self.CONV)], [()])

    def test_protected_pokemon_keeps_its_color(self):
        """「ワザをうけない」状態（バリアー）のポケモンからは、色も消さない。"""
        state = board(tr(171), moth=1)
        target = moth_of(state, 1)
        target.persistent_effects = (AttackBarrier(target.card, 1, 4, 5),)
        saved, state.turn_number = state.turn_number, 4
        state.add_event("persistent_effect_added", player=1, pokemon=target.card, pokemon_id=target.pokemon_id, persistent_effect="attack_barrier", source_card=target.card, source_player=1,
                        active_turn=5, effect="test")
        state.turn_number = saved
        done = apply_command(state, CLEAR)
        self.assertEqual(done.find_pokemon(target.pokemon_id)[1].type_shift.color.value, "water")
        self.assertEqual(len(records(done, self.CONV)), 1)

    def test_fossil_still_stops(self):
        state = under(H.build_test_state([{**SIDE, "active": {"card": POLYGON, "energy": [W]}, "bench": [H.CHANSEY], "hand": [GAS]}, {**SIDE, "active": H.SQUIRTLE, "bench": [FOSSIL]}], turn_number=5), tr(171))
        state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", GAS)[0]))
        size = len(state.log)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, CLEAR)
        self.assertEqual((caught.exception.code, len(state.log)), (ZC3, size))

    def test_no_effect_is_the_same(self):
        self.assertEqual(*[[dict(e) for e in apply_command(board(tr(n)), CLEAR).log] for n in (170, 171)])

    def test_audit_finds_tampering(self):
        done = apply_command(board(tr(171), moth=0), CLEAR)
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("record", lambda log: log.pop(at(log))), ("ids", lambda log: log[at(log)].update(pokemon_ids=()))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
