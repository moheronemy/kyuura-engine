"""v0.380（docs/play-convention-tr86-v0.380.md）: 「やみのはどう」を受けない相手のポケモンの特殊能力は止まらない（DW2）プレイ用の続行規約 PC-FIELD-SUPPRESSION-SPARES-PROTECTED@1
（開発用の集合 CS-KYUURA-PLAY-TR86@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K7 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, UsePokemonPower, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.continuous import power_suppressed
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

DW2, P, W = "UNRESOLVED_DARK_WAVE_PROTECTED_POKEMON", H.PSYCHIC, H.WATER
GENGAR, HAUNTER, GASTLY, MAGBY, SUICUNE = "GD6-008", H.SABRINAS_HAUNTER_GD6, "GD6-006", "neo1-022", "neo3-021"
BLASTOISE = {"card": H.BLASTOISE, "energy": [W], "evolved_from": [H.SQUIRTLE, H.WARTORTLE]}


def board(key, foe=SUICUNE, foe_bench=(BLASTOISE,), attacker=GENGAR, hand=()):
    """プレイヤー 0 が「やみのはどう」（``attacker`` が MAGBY なら「モクモク」）を使う番。"""
    active = {"card": GENGAR, "energy": [P, P], "evolved_from": [GASTLY, HAUNTER]} if attacker == GENGAR else {"card": MAGBY, "energy": [P]}
    return under(H.build_test_state([{"active": active, "bench": [H.MR_MIME]}, {"active": foe if isinstance(foe, dict) else {"card": foe, "energy": [W, W, W]}, "bench": list(foe_bench), "hand": list(hand)}],
                                    current_player=0, turn_number=7), key)


def wave(key, **options):
    return apply_command(board(key, **options), UseAttack(0, 0))


def stopped(state):
    """場のポケモンのカードの名前 → 特殊能力が止まっているか。"""
    return {state.card_def(p.card).name_ja: power_suppressed(state, slot.power, p) for side in state.players for p in side.in_play() for slot in E.powers_of(state, p)}


class ProtectedPowerTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 86, "0.380.0", "PC-FIELD-SUPPRESSION-SPARES-PROTECTED", (DW2,)
    DOC, SHEET, CARDS = "play-convention-tr86-v0.380", "play-stop-decision-sheet-v0.370.md", (GENGAR, SUICUNE)

    def stops(self):
        return [("crystal_body", board, UseAttack(0, 0), DW2), ("aurora_veil", lambda key: board(key, foe=H.ARTICUNO_ES2), UseAttack(0, 0), DW2),
                ("smoke", lambda key: board(key, attacker=MAGBY), UseAttack(0, 0), DW2)]

    def test_only_the_protected_power_keeps_working(self):
        for foe, attacker, expected in ((SUICUNE, GENGAR, {"スイクン": False, "カメックス": True, "バリヤード": True}), (SUICUNE, MAGBY, {"スイクン": False, "カメックス": True, "バリヤード": True}),
                                        (H.ARTICUNO_ES2, GENGAR, {"フリーザー": True, "カメックス": False, "バリヤード": True})):
            with self.subTest(foe=foe, attacker=attacker):
                state = board(tr(86), foe=foe, attacker=attacker)
                done = wave(tr(86), foe=foe, attacker=attacker)
                self.assertEqual(stopped(done), expected)
                kept = state.players[1].active if foe == SUICUNE else state.players[1].bench[0]
                found = records(done, self.CONV)
                self.assertEqual([(e["player"], e["target_owner"], tuple(e["pokemon_ids"]), tuple(e["cards"])) for e in found], [(0, 1, (kept.pokemon_id,), (kept.card,))])
                self.audited(done)

    def test_the_effect_ends_and_the_next_use_is_separate(self):
        """次の相手の番の終わりに、ほかのポケモンの特殊能力ももどる。もう一度使えば、もう一度記録する。"""
        done = apply_command(wave(tr(86)), EndTurn(1))
        self.assertEqual(set(stopped(done).values()), {False})
        again = apply_command(done, UseAttack(0, 0))
        self.assertEqual(len(records(again, self.CONV)), 2)
        self.assertEqual(stopped(again), {"スイクン": False, "カメックス": True, "バリヤード": True})
        self.audited(again)

    def test_the_kept_power_can_be_used(self):
        """［オーロラヴェール］に守られたカメックスは、次の番に［あまごい］を使える（力の消えたフリーザーにつける）。"""
        done = wave(tr(86), foe=H.ARTICUNO_ES2, hand=(W,))
        blastoise, energy = done.players[1].bench[0], done.players[1].hand[0]
        rained = apply_command(done, UsePokemonPower(1, blastoise.pokemon_id, 0, energy=energy, target=done.players[1].active.pokemon_id))
        self.assertIn(energy, rained.players[1].active.energy)
        self.audited(rained)

    def test_other_boards_are_unchanged(self):
        for options in ({"foe": H.ARTICUNO_ES2, "foe_bench": (H.RATTATA,)}, {"foe": H.CHANSEY}, {"foe": {"card": SUICUNE, "energy": [W], "sleep": True}}):
            with self.subTest(options=options):
                results = [wave(tr(n), **options) for n in (85, 86)]
                self.assertEqual(*[[dict(e) for e in done.log] for done in results])
                self.assertEqual(records(results[1], self.CONV), [])

    def test_audit_detects_tampering(self):
        done = wave(tr(86))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        own = done.players[0].active.card
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("own_card", lambda log: log[at(log)].update(cards=(own,))),
                              ("no_pokemon", lambda log: log[at(log)].update(pokemon_ids=(), cards=())), ("no_effect", lambda log: log.pop(at(log) + 1)),
                              ("other_attack", lambda log: log[at(log)].update(source="x#0"))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
